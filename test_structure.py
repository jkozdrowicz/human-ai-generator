import csv
import re
import argparse
import statistics

from pathlib import Path
from datetime import datetime
from google.genai.errors import APIError

from prompts import build_prompt
from generator import generate_text, count_words, MODEL_NAME

from test_style import (
    TOPICS,
    LEVELS,
    REPETITIONS,
    TEXT_LENGTH,
    analyze_text
)


RESULTS_FOLDER = Path(__file__).parent / "test_results"

NEUTRAL_FILE = (
    RESULTS_FOLDER / "sentence_variability.csv"
)

RESULTS_FILE = (
    RESULTS_FOLDER / "structure_regularity.csv"
)


def analyze_structure(text):

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if count_words(paragraph) > 0
    ]

    paragraph_lengths = [
        count_words(paragraph)
        for paragraph in paragraphs
    ]

    sentences_per_paragraph = [
        analyze_text(paragraph)["sentence_count"]
        for paragraph in paragraphs
    ]

    mean_paragraph_length = (
        statistics.mean(paragraph_lengths)
        if paragraph_lengths else 0
    )

    if len(paragraph_lengths) >= 2:

        std_paragraph_length = statistics.pstdev(
            paragraph_lengths
        )

        paragraph_cv = (
            std_paragraph_length
            / mean_paragraph_length
            * 100
        )

        std_paragraph_length = round(
            std_paragraph_length, 4
        )

        paragraph_cv = round(paragraph_cv, 4)

    else:

        std_paragraph_length = ""
        paragraph_cv = ""

    summary_phrases = [
        "podsumowując",
        "reasumując",
        "na zakończenie",
        "w podsumowaniu",
        "na koniec"
    ]

    found_phrases = [
        phrase
        for phrase in summary_phrases
        if re.search(
            r"\b" + re.escape(phrase) + r"\b",
            text.lower()
        )
    ]

    return {
        "paragraph_count": len(paragraphs),

        "mean_paragraph_length": round(
            mean_paragraph_length, 4
        ),

        "std_paragraph_length": std_paragraph_length,

        "paragraph_cv": paragraph_cv,

        "min_paragraph_length": (
            min(paragraph_lengths)
            if paragraph_lengths else 0
        ),

        "max_paragraph_length": (
            max(paragraph_lengths)
            if paragraph_lengths else 0
        ),

        "paragraph_lengths": ", ".join(
            str(length)
            for length in paragraph_lengths
        ),

        "sentences_per_paragraph": ", ".join(
            str(number)
            for number in sentences_per_paragraph
        ),

        "summary_phrase_present": bool(found_phrases),

        "summary_phrases": ", ".join(found_phrases)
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
                    int(row["structure_regularity"]),
                    int(row["repetition"])
                ))

    return completed


def save_result(result):

    RESULTS_FOLDER.mkdir(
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


def create_result(
    topic,
    repetition,
    level,
    text,
    origin,
    timestamp
):

    sentence_metrics = analyze_text(text)

    structure_metrics = analyze_structure(text)

    return {
        "timestamp": timestamp,
        "model": MODEL_NAME,
        "origin": origin,
        "topic": topic,
        "repetition": repetition,
        "target_words": TEXT_LENGTH,
        "sentence_variability": 3,
        "structure_regularity": level,
        "language_smoothness": 3,
        "tone_profile": 3,
        **sentence_metrics,
        **structure_metrics,
        "text": text
    }


def import_neutral_texts(completed):

    if not NEUTRAL_FILE.exists():

        raise ValueError(
            "Nie znaleziono pliku z poprzednimi testami."
        )

    neutral_rows = {}

    with NEUTRAL_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(
            file,
            delimiter=";"
        )

        for row in reader:

            if (
                row["model"] == MODEL_NAME
                and int(row["target_words"]) == TEXT_LENGTH
                and int(row["sentence_variability"]) == 3
                and int(row["structure_regularity"]) == 3
                and int(row["language_smoothness"]) == 3
                and int(row["tone_profile"]) == 3
            ):

                key = (
                    row["topic"],
                    int(row["repetition"])
                )

                neutral_rows[key] = row

    expected = {
        (topic, repetition)
        for topic in TOPICS
        for repetition in range(1, REPETITIONS + 1)
    }

    if not expected.issubset(neutral_rows):

        raise ValueError(
            "Brakuje wymaganych tekstów neutralnych."
        )

    imported_count = 0

    for topic in TOPICS:

        for repetition in range(1, REPETITIONS + 1):

            test_key = (topic, 3, repetition)

            if test_key in completed:
                continue

            row = neutral_rows[(topic, repetition)]

            result = create_result(
                topic=topic,
                repetition=repetition,
                level=3,
                text=row["text"],
                origin="import_neutral",
                timestamp=row["timestamp"]
            )

            save_result(result)

            completed.add(test_key)

            imported_count += 1

    print(
        f"Zaimportowano teksty neutralne: "
        f"{imported_count}"
    )


def run_tests(limit):

    completed = load_completed_tests()

    total_tests = (
        len(TOPICS)
        * len(LEVELS)
        * REPETITIONS
    )

    print("TEST REGULARNOŚCI STRUKTURY")
    print(f"Model: {MODEL_NAME}")

    try:

        import_neutral_texts(completed)

    except ValueError as error:

        print(f"Błąd: {error}")
        return

    generated_count = 0

    print(
        f"Ukończone testy: "
        f"{len(completed)}/{total_tests}"
    )

    print(
        f"Limit nowych tekstów: {limit}"
    )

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

                    print(
                        "\nOsiągnięto limit bieżącej partii."
                    )

                    print(
                        f"Wyniki zapisano w: {RESULTS_FILE}"
                    )

                    return

                print("\n" + "-" * 50)
                print(f"Temat: {topic}")
                print(f"Poziom: {level}")
                print(f"Powtórzenie: {repetition}")

                prompt = build_prompt(
                    topic=topic,
                    text_length=TEXT_LENGTH,
                    sentence_variability=3,
                    structure_regularity=level,
                    language_smoothness=3,
                    tone_profile=3
                )

                try:

                    generated_text = generate_text(
                        prompt,
                        text_length=TEXT_LENGTH
                    )

                except APIError as error:

                    print(
                        f"Błąd Gemini API: {error.code}"
                    )

                    print(
                        "Przerwano testowanie. "
                        "Dotychczasowe wyniki są zapisane."
                    )

                    return

                except ValueError as error:

                    print(f"Błąd: {error}")
                    print("Przerwano testowanie.")

                    return

                result = create_result(
                    topic=topic,
                    repetition=repetition,
                    level=level,
                    text=generated_text,
                    origin="new_generation",
                    timestamp=datetime.now().isoformat()
                )

                save_result(result)

                completed.add(test_key)

                generated_count += 1

                print(
                    f"Liczba słów: "
                    f"{result['actual_words']}"
                )

                print(
                    f"Liczba zdań: "
                    f"{result['sentence_count']}"
                )

                print(
                    f"Liczba akapitów: "
                    f"{result['paragraph_count']}"
                )

                print(
                    f"Długości akapitów: "
                    f"{result['paragraph_lengths']}"
                )

                print(
                    f"Liczba zdań w akapitach: "
                    f"{result['sentences_per_paragraph']}"
                )

                if result["paragraph_cv"] == "":

                    print(
                        "Zmienność długości akapitów: "
                        "nie dotyczy"
                    )

                else:

                    print(
                        f"Zmienność długości akapitów: "
                        f"{result['paragraph_cv']}%"
                    )

                print(
                    f"Zwroty podsumowujące: "
                    f"{result['summary_phrases'] or 'brak'}"
                )

                print(
                    f"Zmienność długości zdań: "
                    f"{result['coefficient_of_variation']}%"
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