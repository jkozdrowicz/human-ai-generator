import csv
import re
import argparse
import statistics

from pathlib import Path
from datetime import datetime
from google.genai.errors import APIError

from prompts import build_prompt
from generator import (
    generate_text,
    count_words,
    word_limits,
    MODEL_NAME
)


TOPICS = [
    "Wpływ stresu na podejmowanie decyzji",
    "Znaczenie mikrobioty jelitowej dla zdrowia człowieka",
    "Wpływ sztucznej inteligencji na edukację"
]

LEVELS = [1, 5, 3, 2, 4]

REPETITIONS = 2

TEXT_LENGTH = 200

RESULTS_FILE = (
    Path(__file__).parent
    / "test_results"
    / "sentence_variability.csv"
)


def analyze_text(text):

    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+", text)
        if count_words(sentence) > 0
    ]

    sentence_lengths = [
        count_words(sentence)
        for sentence in sentences
    ]

    actual_words = count_words(text)

    if sentence_lengths:

        mean_length = statistics.mean(sentence_lengths)

        std_length = statistics.pstdev(sentence_lengths)

        coefficient = (
            std_length / mean_length * 100
            if mean_length > 0 else 0
        )

        min_length = min(sentence_lengths)
        max_length = max(sentence_lengths)

    else:

        mean_length = 0
        std_length = 0
        coefficient = 0
        min_length = 0
        max_length = 0

    min_words, max_words = word_limits(TEXT_LENGTH)

    return {
        "actual_words": actual_words,
        "length_accepted": (
            min_words <= actual_words <= max_words
        ),
        "sentence_count": len(sentences),
        "mean_sentence_length": round(mean_length, 4),
        "std_sentence_length": round(std_length, 4),
        "coefficient_of_variation": round(coefficient, 4),
        "min_sentence_length": min_length,
        "max_sentence_length": max_length,
        "sentence_lengths": ", ".join(
            str(length) for length in sentence_lengths
        )
    }


def load_completed_tests():

    completed = set()

    if RESULTS_FILE.exists():

        with RESULTS_FILE.open(
            "r",
            encoding="utf-8",
            newline=""
        ) as file:

            reader = csv.DictReader(
                file,
                delimiter=";"
            )

            for row in reader:

                completed.add((
                    row["topic"],
                    int(row["sentence_variability"]),
                    int(row["repetition"])
                ))

    return completed


def save_result(result):

    RESULTS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    write_header = (
        not RESULTS_FILE.exists()
        or RESULTS_FILE.stat().st_size == 0
    )

    with RESULTS_FILE.open(
        "a",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(result.keys()),
            delimiter=";"
        )

        if write_header:
            writer.writeheader()

        writer.writerow(result)


def run_tests(limit):

    completed = load_completed_tests()

    generated_count = 0

    total_tests = (
        len(TOPICS)
        * len(LEVELS)
        * REPETITIONS
    )

    print("TEST ZMIENNOŚCI DŁUGOŚCI ZDAŃ")
    print(f"Model: {MODEL_NAME}")
    print(f"Ukończone testy: {len(completed)}/{total_tests}")
    print(f"Limit tekstów w tym uruchomieniu: {limit}")

    for topic in TOPICS:

        for repetition in range(1, REPETITIONS + 1):

            for level in LEVELS:

                test_key = (
                    topic,
                    level,
                    repetition
                )

                if test_key in completed:
                    continue

                if generated_count >= limit:

                    print("\nOsiągnięto limit bieżącej partii.")
                    print(f"Wyniki zapisano w: {RESULTS_FILE}")

                    return

                print("\n" + "-" * 50)
                print(f"Temat: {topic}")
                print(f"Poziom: {level}")
                print(f"Powtórzenie: {repetition}")

                prompt = build_prompt(
                    topic=topic,
                    text_length=TEXT_LENGTH,
                    sentence_variability=level,
                    structure_regularity=3,
                    language_smoothness=3,
                    tone_profile=3
                )

                try:

                    generated_text = generate_text(
                        prompt,
                        text_length=TEXT_LENGTH
                    )

                except APIError as error:

                    print(f"Błąd Gemini API: {error.code}")
                    print("Przerwano testowanie.")
                    print("Dotychczasowe wyniki są zapisane.")

                    return

                except ValueError as error:

                    print(f"Błąd: {error}")
                    print("Przerwano testowanie.")

                    return

                metrics = analyze_text(generated_text)

                result = {
                    "timestamp": datetime.now().isoformat(),
                    "model": MODEL_NAME,
                    "topic": topic,
                    "repetition": repetition,
                    "target_words": TEXT_LENGTH,
                    "sentence_variability": level,
                    "structure_regularity": 3,
                    "language_smoothness": 3,
                    "tone_profile": 3,
                    **metrics,
                    "text": generated_text
                }

                save_result(result)

                completed.add(test_key)

                generated_count += 1

                print(
                    f"Liczba słów: "
                    f"{metrics['actual_words']}"
                )

                print(
                    f"Liczba zdań: "
                    f"{metrics['sentence_count']}"
                )

                print(
                    f"Średnia długość zdania: "
                    f"{metrics['mean_sentence_length']}"
                )

                print(
                    f"Współczynnik zmienności: "
                    f"{metrics['coefficient_of_variation']}%"
                )

                print(
                    f"Ukończone testy: "
                    f"{len(completed)}/{total_tests}"
                )

                print("Wynik zapisany.")

    print("\nWszystkie testy zostały zakończone.")
    print(f"Wyniki zapisano w: {RESULTS_FILE}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=2
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("Limit musi być większy od zera.")

    run_tests(args.limit)