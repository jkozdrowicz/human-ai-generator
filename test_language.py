import csv
import re
import argparse
import statistics

from collections import Counter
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
    RESULTS_FOLDER / "language_smoothness.csv"
)


FORMULAIC_PHRASES = [
    "odgrywa kluczową rolę",
    "ma kluczowe znaczenie",
    "stanowi fundament",
    "co ciekawe",
    "warto zauważyć",
    "warto podkreślić",
    "warto pamiętać",
    "należy pamiętać",
    "nie ulega wątpliwości",
    "w dzisiejszych czasach",
    "współczesne badania",
    "podsumowując",
    "reasumując",
    "zrozumienie tych mechanizmów"
]


def tokenize(text):

    return re.findall(
        r"[^\W\d_]+(?:[-’'][^\W\d_]+)*",
        text.lower()
    )


def analyze_language(text):

    words = tokenize(text)

    word_count = len(words)

    word_frequencies = Counter(words)

    unique_words = len(word_frequencies)

    lexical_diversity = (
        unique_words / word_count * 100
        if word_count else 0
    )

    repeated_words = sum(
        frequency - 1
        for frequency in word_frequencies.values()
        if frequency > 1
    )

    repetition_rate = (
        repeated_words / word_count * 100
        if word_count else 0
    )

    # Różnorodność słownictwa w oknach po 50 słów

    window_size = 50

    if word_count >= window_size:

        window_scores = [
            len(set(words[i:i + window_size]))
            / window_size * 100
            for i in range(
                word_count - window_size + 1
            )
        ]

        mattr = statistics.mean(window_scores)

    else:

        mattr = ""

    # Powtarzalność początków zdań

    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+", text)
        if count_words(sentence) > 0
    ]

    sentence_starts = []

    for sentence in sentences:

        sentence_words = tokenize(sentence)

        if len(sentence_words) >= 2:

            start = " ".join(sentence_words[:2])

            sentence_starts.append(start)

    start_frequencies = Counter(sentence_starts)

    repeated_starts = sum(
        frequency - 1
        for frequency in start_frequencies.values()
        if frequency > 1
    )

    start_repetition_rate = (
        repeated_starts / len(sentence_starts) * 100
        if sentence_starts else 0
    )

    repeated_start_examples = [
        f"{start} ({frequency})"
        for start, frequency
        in start_frequencies.items()
        if frequency > 1
    ]

    # Występowanie wybranych schematycznych zwrotów

    phrase_counts = {}

    for phrase in FORMULAIC_PHRASES:

        matches = re.findall(
            r"\b" + re.escape(phrase) + r"\b",
            text.lower()
        )

        if matches:

            phrase_counts[phrase] = len(matches)

    total_formulaic_phrases = sum(
        phrase_counts.values()
    )

    formulaic_rate = (
        total_formulaic_phrases / word_count * 100
        if word_count else 0
    )

    average_word_length = (
        statistics.mean(len(word) for word in words)
        if words else 0
    )

    return {

        "lexical_word_count": word_count,

        "unique_words": unique_words,

        "lexical_diversity": round(
            lexical_diversity, 4
        ),

        "mattr_50": (
            round(mattr, 4)
            if mattr != "" else ""
        ),

        "repeated_words": repeated_words,

        "word_repetition_rate": round(
            repetition_rate, 4
        ),

        "mean_word_length": round(
            average_word_length, 4
        ),

        "repeated_sentence_starts": repeated_starts,

        "sentence_start_repetition_rate": round(
            start_repetition_rate, 4
        ),

        "repeated_start_examples": ", ".join(
            repeated_start_examples
        ),

        "formulaic_phrase_count": (
            total_formulaic_phrases
        ),

        "formulaic_phrases_per_100_words": round(
            formulaic_rate, 4
        ),

        "formulaic_phrases": ", ".join(
            f"{phrase} ({frequency})"
            for phrase, frequency
            in phrase_counts.items()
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
                    int(row["language_smoothness"]),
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

    language_metrics = analyze_language(text)

    return {

        "timestamp": timestamp,
        "model": MODEL_NAME,
        "origin": origin,
        "topic": topic,
        "repetition": repetition,
        "target_words": TEXT_LENGTH,

        "sentence_variability": 3,
        "structure_regularity": 3,
        "language_smoothness": level,
        "tone_profile": 3,

        **sentence_metrics,
        **language_metrics,

        "text": text
    }


def import_neutral_texts(completed):

    if not NEUTRAL_FILE.exists():

        raise ValueError(
            "Nie znaleziono pliku "
            "sentence_variability.csv."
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
        for repetition in range(
            1, REPETITIONS + 1
        )
    }

    if not expected.issubset(neutral_rows):

        raise ValueError(
            "Brakuje wymaganych tekstów neutralnych."
        )

    imported_count = 0

    for topic in TOPICS:

        for repetition in range(
            1, REPETITIONS + 1
        ):

            test_key = (topic, 3, repetition)

            if test_key in completed:
                continue

            row = neutral_rows[
                (topic, repetition)
            ]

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

    print("TEST WYGŁADZENIA JĘZYKA")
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

    print(f"Limit nowych tekstów: {limit}")

    for topic in TOPICS:

        for repetition in range(
            1, REPETITIONS + 1
        ):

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
                    structure_regularity=3,
                    language_smoothness=level,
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
                    f"Liczba unikalnych słów: "
                    f"{result['unique_words']}"
                )

                print(
                    f"Różnorodność słownictwa: "
                    f"{result['lexical_diversity']}%"
                )

                if result["mattr_50"] != "":

                    print(
                        f"MATTR-50: "
                        f"{result['mattr_50']}%"
                    )

                else:

                    print("MATTR-50: nie dotyczy")

                print(
                    f"Powtarzalność słów: "
                    f"{result['word_repetition_rate']}%"
                )

                print(
                    f"Średnia długość słowa: "
                    f"{result['mean_word_length']}"
                )

                print(
                    f"Powtarzające się początki zdań: "
                    f"{result['repeated_sentence_starts']}"
                )

                print(
                    f"Schematyczne zwroty: "
                    f"{result['formulaic_phrase_count']}"
                )

                print(
                    f"Wykryte zwroty: "
                    f"{result['formulaic_phrases'] or 'brak'}"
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

        parser.error(
            "Limit musi być większy od zera."
        )

    run_tests(args.limit)