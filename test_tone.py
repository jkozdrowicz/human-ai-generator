import csv
import re
import argparse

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
    RESULTS_FOLDER / "tone_profile.csv"
)


TONE_MARKERS = {

    "first_person_singular": [
        "ja",
        "mnie",
        "mi",
        "mną",
        "mój",
        "moja",
        "moje",
        "moim",
        "mojej",
        "uważam",
        "sądzę",
        "myślę",
        "wiem",
        "widzę",
        "przypuszczam"
    ],

    "first_person_plural": [
        "my",
        "nas",
        "nam",
        "nami",
        "nasz",
        "nasza",
        "nasze",
        "naszych",
        "naszym",
        "naszej",
        "możemy",
        "musimy",
        "potrafimy",
        "wiemy",
        "widzimy",
        "zauważamy",
        "obserwujemy",
        "czujemy",
        "odczuwamy",
        "podejmujemy",
        "jesteśmy",
        "stajemy się"
    ],

    "reader_address": [
        "ty",
        "ciebie",
        "tobie",
        "twój",
        "twoja",
        "twoje",
        "twoim",
        "twojej",
        "wyobraź sobie",
        "zastanów się",
        "pomyśl",
        "spójrz",
        "zwróć uwagę",
        "pamiętaj",
        "wyobraźmy sobie",
        "zastanówmy się",
        "spójrzmy",
        "pamiętajmy",
        "przyjrzyjmy się"
    ],

    "evaluative": [
        "moim zdaniem",
        "naszym zdaniem",
        "wydaje mi się",
        "co ciekawe",
        "co zaskakujące",
        "co istotne",
        "co ważne",
        "niestety",
        "na szczęście",
        "zaskakująco",
        "fascynujące",
        "niepokojące",
        "zdumiewające",
        "warto",
        "szczególnie ważne",
        "bez wątpienia",
        "nie ulega wątpliwości",
        "trudno nie"
    ],

    "impersonal": [
        "można",
        "należy",
        "powinno się",
        "przyjmuje się",
        "uznaje się",
        "obserwuje się",
        "wskazuje się",
        "stwierdza się",
        "szacuje się",
        "uważa się",
        "zakłada się",
        "wykazano",
        "stwierdzono",
        "zaobserwowano",
        "odnotowano",
        "ustalono",
        "udowodniono"
    ]
}


MARKER_LABELS = {
    "first_person_singular": "Pierwsza osoba liczby pojedynczej",
    "first_person_plural": "Pierwsza osoba liczby mnogiej",
    "reader_address": "Zwroty do odbiorcy",
    "evaluative": "Sformułowania oceniające",
    "impersonal": "Konstrukcje bezosobowe"
}


def find_markers(text, markers):

    normalized_text = re.sub(
        r"\s+",
        " ",
        text.lower()
    )

    marker_counts = {}

    for marker in markers:

        matches = re.findall(
            r"\b" + re.escape(marker) + r"\b",
            normalized_text
        )

        if matches:

            marker_counts[marker] = len(matches)

    total_count = sum(marker_counts.values())

    examples = ", ".join(
        f"{marker} ({frequency})"
        for marker, frequency
        in marker_counts.items()
    )

    return total_count, examples


def rate_per_100_words(count, word_count):

    if word_count == 0:
        return 0

    return round(
        count / word_count * 100,
        4
    )


def analyze_tone(text):

    word_count = count_words(text)

    results = {}

    for category, markers in TONE_MARKERS.items():

        total_count, examples = find_markers(
            text,
            markers
        )

        results[f"{category}_count"] = (
            total_count
        )

        results[f"{category}_per_100_words"] = (
            rate_per_100_words(
                total_count,
                word_count
            )
        )

        results[f"{category}_examples"] = (
            examples
        )

    question_count = len(
        re.findall(r"\?+", text)
    )

    exclamation_count = len(
        re.findall(r"!+", text)
    )

    results["question_count"] = question_count

    results["question_per_100_words"] = (
        rate_per_100_words(
            question_count,
            word_count
        )
    )

    results["exclamation_count"] = (
        exclamation_count
    )

    results["exclamation_per_100_words"] = (
        rate_per_100_words(
            exclamation_count,
            word_count
        )
    )

    return results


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
                    int(row["tone_profile"]),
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

    tone_metrics = analyze_tone(text)

    return {

        "timestamp": timestamp,
        "model": MODEL_NAME,
        "origin": origin,
        "topic": topic,
        "repetition": repetition,
        "target_words": TEXT_LENGTH,

        "sentence_variability": 3,
        "structure_regularity": 3,
        "language_smoothness": 3,
        "tone_profile": level,

        **sentence_metrics,
        **tone_metrics,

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


def print_result(result):

    print(
        f"Liczba słów: "
        f"{result['actual_words']}"
    )

    for category, label in MARKER_LABELS.items():

        count = result[f"{category}_count"]

        rate = result[
            f"{category}_per_100_words"
        ]

        examples = result[
            f"{category}_examples"
        ]

        print(f"{label}: {count}")

        print(
            f"Na 100 słów: {rate}"
        )

        print(
            f"Wykryte zwroty: "
            f"{examples or 'brak'}"
        )

    print(
        f"Liczba pytań (znaków zapytania): "
        f"{result['question_count']}"
    )

    print(
        f"Liczba wykrzyknień: "
        f"{result['exclamation_count']}"
    )

    print(
        f"Zmienność długości zdań: "
        f"{result['coefficient_of_variation']}%"
    )


def run_tests(limit):

    completed = load_completed_tests()

    total_tests = (
        len(TOPICS)
        * len(LEVELS)
        * REPETITIONS
    )

    print("TEST PROFILU TONU")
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
                    language_smoothness=3,
                    tone_profile=level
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

                print_result(result)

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