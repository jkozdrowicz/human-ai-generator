
import csv
import argparse

from pathlib import Path
from datetime import datetime
from statistics import mean
from unittest.mock import patch
from google.genai.errors import APIError

import generator

from prompts import build_prompt
from test_style import (
    TOPICS,
    REPETITIONS,
    TEXT_LENGTH,
    analyze_text
)


ROOT = Path(__file__).parent

BASELINE_FOLDER = (
    ROOT.parent / "test_results_baseline_ea9ecb3"
)

RESULTS_FILE = (
    ROOT / "test_results" / "length_adaptive.csv"
)


SLIDERS = (
    "sentence_variability",
    "structure_regularity",
    "language_smoothness",
    "tone_profile"
)


CONFIGURATIONS = [

    (
        "A",
        "sentence_variability.csv",
        (3, 3, 3, 3)
    ),

    (
        "B",
        "sentence_variability.csv",
        (1, 3, 3, 3)
    ),

    (
        "C",
        "structure_regularity.csv",
        (3, 5, 3, 3)
    ),

    (
        "D",
        "language_smoothness.csv",
        (3, 3, 5, 3)
    ),

    (
        "E",
        "tone_profile.csv",
        (3, 3, 3, 5)
    )
]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        return list(
            csv.DictReader(file, delimiter=";")
        )


def accepted_length(words):

    min_words, max_words = (
        generator.word_limits(TEXT_LENGTH)
    )

    return min_words <= words <= max_words


def test_key(row):

    return (
        row["configuration"],
        row["topic"],
        int(row["repetition"])
    )


def load_baseline_cases():

    cases = []

    expected = {
        (topic, repetition)
        for topic in TOPICS
        for repetition in range(
            1, REPETITIONS + 1
        )
    }

    for config, filename, values in CONFIGURATIONS:

        settings = dict(zip(SLIDERS, values))

        rows = read_csv(
            BASELINE_FOLDER / filename
        )

        selected = {}

        for row in rows:

            if not all(
                int(row[name]) == value
                for name, value in settings.items()
            ):
                continue

            if (
                row["model"] != generator.MODEL_NAME
                or int(row["target_words"]) != TEXT_LENGTH
            ):
                raise ValueError(
                    "Niezgodny model lub długość "
                    "w danych bazowych."
                )

            key = (
                row["topic"],
                int(row["repetition"])
            )

            if key in selected:
                raise ValueError(
                    f"Powtórzony rekord bazowy: {key}"
                )

            selected[key] = row

        if set(selected) != expected:

            raise ValueError(
                f"Niekompletne dane konfiguracji {config}."
            )

        for topic, repetition in expected:

            row = selected[(topic, repetition)]

            baseline_words = generator.count_words(
                row["text"]
            )

            if baseline_words != int(row["actual_words"]):
                raise ValueError(
                    "Niezgodna liczba słów "
                    "w danych bazowych."
                )

            cases.append({

                "configuration": config,
                "topic": topic,
                "repetition": repetition,

                **settings,

                "baseline_words": baseline_words,

                "baseline_sentence_cv": float(
                    row["coefficient_of_variation"]
                )
            })

    cases.sort(
        key=lambda case: (
            TOPICS.index(case["topic"]),
            case["repetition"],
            case["configuration"]
        )
    )

    return cases


def load_results():

    if not RESULTS_FILE.exists():
        return []

    return read_csv(RESULTS_FILE)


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


def print_summary(cases):

    rows = load_results()

    print("\n" + "=" * 50)
    print("PODSUMOWANIE TESTU")

    print(
        f"Ukończone testy: "
        f"{len(rows)}/{len(cases)}"
    )

    if not rows:
        return

    baseline_accepted = sum(
        accepted_length(
            int(row["baseline_words"])
        )
        for row in rows
    )

    adaptive_accepted = sum(
        accepted_length(
            int(row["actual_words"])
        )
        for row in rows
    )

    baseline_error = mean(
        abs(
            int(row["baseline_words"])
            - TEXT_LENGTH
        )
        for row in rows
    )

    adaptive_error = mean(
        abs(
            int(row["actual_words"])
            - TEXT_LENGTH
        )
        for row in rows
    )

    requests = sum(
        int(row["api_requests"])
        for row in rows
    )

    print(
        f"Wersja bazowa: "
        f"{baseline_accepted}/{len(rows)} "
        f"({baseline_accepted / len(rows) * 100:.2f}%)"
    )

    print(
        f"Wersja adaptacyjna: "
        f"{adaptive_accepted}/{len(rows)} "
        f"({adaptive_accepted / len(rows) * 100:.2f}%)"
    )

    print(
        f"Średnie bezwzględne odchylenie "
        f"od zadanej długości:"
    )

    print(
        f"Wersja bazowa: "
        f"{baseline_error:.2f} słów"
    )

    print(
        f"Wersja adaptacyjna: "
        f"{adaptive_error:.2f} słów"
    )

    print(
        f"Liczba wywołań modelu "
        f"w zakończonych nowych testach: {requests}"
    )

    print(
        f"Średnia liczba wywołań na tekst: "
        f"{requests / len(rows):.2f}"
    )

    print(f"Wyniki zapisano w: {RESULTS_FILE}")


def run_tests(limit):

    cases = load_baseline_cases()

    existing = load_results()

    completed = {
        test_key(row)
        for row in existing
    }

    if len(completed) != len(existing):
        raise ValueError(
            "W pliku wyników występują duplikaty."
        )

    expected_keys = {
        test_key(case)
        for case in cases
    }

    if not completed.issubset(expected_keys):
        raise ValueError(
            "Plik wyników zawiera nieoczekiwane rekordy."
        )

    baseline_accepted = sum(
        accepted_length(case["baseline_words"])
        for case in cases
    )

    print("TEST ADAPTACYJNEJ KONTROLI DŁUGOŚCI")

    print(f"Model: {generator.MODEL_NAME}")

    print(
        f"Docelowa długość: {TEXT_LENGTH} słów"
    )

    print(
        f"Wersja bazowa: "
        f"{baseline_accepted}/{len(cases)} "
        f"tekstów w wymaganym zakresie"
    )

    print(
        f"Ukończone nowe testy: "
        f"{len(completed)}/{len(cases)}"
    )

    print(f"Limit nowych tekstów: {limit}")

    generated_count = 0

    for case in cases:

        key = test_key(case)

        if key in completed:
            continue

        if generated_count >= limit:
            break

        print("\n" + "-" * 50)

        print(
            f"Konfiguracja: {case['configuration']}"
        )

        print(f"Temat: {case['topic']}")

        print(
            f"Powtórzenie: {case['repetition']}"
        )

        print(
            f"Długość tekstu bazowego: "
            f"{case['baseline_words']} słów"
        )

        settings = {
            name: case[name]
            for name in SLIDERS
        }

        prompt = build_prompt(
            topic=case["topic"],
            text_length=TEXT_LENGTH,
            **settings
        )

        try:

            with patch.object(
                generator,
                "request_text",
                wraps=generator.request_text
            ) as tracked_request:

                text = generator.generate_text(
                    prompt,
                    text_length=TEXT_LENGTH
                )

                api_requests = tracked_request.call_count

        except APIError as error:

            print(
                f"Błąd Gemini API: {error.code}"
            )

            print(
                "Przerwano testowanie. "
                "Dotychczasowe wyniki są zapisane."
            )

            break

        except ValueError as error:

            print(f"Błąd: {error}")

            break

        metrics = analyze_text(text)

        actual_words = metrics["actual_words"]

        result = {

            "timestamp": datetime.now().isoformat(),

            "model": generator.MODEL_NAME,

            "generator_version": "adaptive_length_v1",

            "target_words": TEXT_LENGTH,

            **case,

            "baseline_length_accepted": accepted_length(
                case["baseline_words"]
            ),

            "api_requests": api_requests,

            **metrics,

            "absolute_length_error": abs(
                actual_words - TEXT_LENGTH
            ),

            "text": text
        }

        save_result(result)

        completed.add(key)

        generated_count += 1

        print(
            f"Długość nowego tekstu: "
            f"{actual_words} słów"
        )

        print(
            "Wymagana długość osiągnięta: "
            + (
                "TAK"
                if accepted_length(actual_words)
                else "NIE"
            )
        )

        print(
            f"Liczba wywołań modelu: {api_requests}"
        )

        print(
            f"Zmienność długości zdań: "
            f"{metrics['coefficient_of_variation']}%"
        )

        print(
            f"Ukończone testy: "
            f"{len(completed)}/{len(cases)}"
        )

        print("Wynik zapisany.")

    print_summary(cases)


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

    try:

        run_tests(args.limit)

    except (ValueError, OSError, KeyError) as error:

        print(f"Błąd przygotowania testu: {error}")
