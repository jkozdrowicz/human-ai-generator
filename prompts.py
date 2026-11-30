SENTENCE_VARIABILITY = {
    1: (
        "Stosuj zdania o bardzo podobnej długości, "
        "najczęściej od 11 do 17 słów. "
        "Unikaj skrajnie krótkich i długich zdań."
    ),
    2: (
        "Utrzymuj raczej podobną długość zdań, "
        "dopuszczając niewielkie różnice. "
        "Większość zdań powinna mieć od 9 do 19 słów."
    ),
    3: (
        "Stosuj umiarkowane zróżnicowanie długości zdań. "
        "Łącz zdania krótsze, średnie i dłuższe "
        "w wyważonych proporcjach."
    ),
    4: (
        "Wyraźnie różnicuj długość zdań. "
        "Przeplataj krótkie zdania z dłuższymi, "
        "bardziej rozbudowanymi konstrukcjami."
    ),
    5: (
        "Stosuj bardzo duże zróżnicowanie długości zdań. "
        "Łącz krótkie zdania, liczące około 3-7 słów, "
        "ze zdaniami rozbudowanymi, liczącymi około 20-28 słów. "
        "Stosuj również zdania średniej długości. "
        "Nie osiągaj zróżnicowania wyłącznie przez skracanie zdań."
    )
}


STRUCTURE_REGULARITY = {
    1: (
        "Stosuj bardzo regularną i przewidywalną organizację tekstu. "
        "Twórz akapity o podobnej długości i zbliżonej konstrukcji. "
        "Zachowaj wyraźne wprowadzenie, rozwinięcie i podsumowanie."
    ),
    2: (
        "Zachowaj dość regularną strukturę tekstu. "
        "Stosuj uporządkowane akapity i przewidywalny "
        "sposób przechodzenia między zagadnieniami."
    ),
    3: (
        "Zachowaj spójną i logiczną strukturę tekstu. "
        "Dopuszczaj umiarkowane różnice w długości "
        "i organizacji akapitów."
    ),
    4: (
        "Różnicuj sposób rozpoczynania i organizowania akapitów. "
        "Unikaj mechanicznego powtarzania tych samych "
        "schematów argumentacji i przejść między zagadnieniami."
    ),
    5: (
        "Stosuj swobodną, ale logiczną organizację tekstu. "
        "Różnicuj długość i konstrukcję akapitów. "
        "Unikaj sztywnego schematu wprowadzenie-rozwinięcie-podsumowanie "
        "oraz powtarzalnych zwrotów rozpoczynających "
        "i kończących kolejne fragmenty."
    )
}


LANGUAGE_SMOOTHNESS = {
    1: (
        "Pisz bardzo starannym i stylistycznie jednolitym językiem. "
        "Stosuj konsekwentny dobór słownictwa, "
        "płynne przejścia i dopracowane sformułowania."
    ),
    2: (
        "Pisz poprawnym i wyraźnie dopracowanym językiem. "
        "Zachowaj dużą spójność stylistyczną "
        "i płynność formułowania myśli."
    ),
    3: (
        "Pisz poprawnym i naturalnym językiem. "
        "Zachowaj umiarkowaną jednolitość stylistyczną, "
        "bez nadmiernego wygładzania wypowiedzi."
    ),
    4: (
        "Dopuszczaj niewielkie różnice stylistyczne "
        "w sposobie formułowania kolejnych myśli. "
        "Unikaj nadmiernie dopracowanych sformułowań "
        "i sztucznie płynnych przejść."
    ),
    5: (
        "Stosuj mniej jednolity sposób formułowania wypowiedzi. "
        "Dopuszczaj drobne nierówności stylistyczne "
        "i mniej dopracowane przejścia między myślami. "
        "Nie wprowadzaj celowo błędów ortograficznych, "
        "interpunkcyjnych ani gramatycznych. "
        "Nie zastępuj naturalności nadmierną potocznością."
    )
}


TONE_PROFILE = {
    1: (
        "Utrzymuj bardzo neutralny, zdystansowany i bezosobowy ton. "
        "Unikaj emocjonalnych określeń i subiektywnych ocen. "
        "Nie przedstawiaj niepewnych informacji jako pewnych."
    ),
    2: (
        "Utrzymuj głównie neutralny i informacyjny ton. "
        "Ogranicz ekspresyjne sformułowania oraz oceny."
    ),
    3: (
        "Zachowaj przede wszystkim neutralny ton, "
        "ale dopuszczaj pojedyncze oceny "
        "i umiarkowanie ekspresyjne sformułowania."
    ),
    4: (
        "Dopuszczaj wyraźniejsze oceny, emocjonalne określenia "
        "i bardziej zaangażowany sposób przedstawiania informacji. "
        "Zachowaj informacyjny charakter tekstu."
    ),
    5: (
        "Stosuj bardziej ekspresyjny i subiektywny ton. "
        "Dopuszczaj wyraźniejsze emocje, oceny "
        "oraz indywidualny sposób przedstawiania zagadnienia. "
        "Nie wymyślaj osobistych doświadczeń, wspomnień "
        "ani historii autobiograficznych. "
        "Nie zmieniaj tekstu w osobistą relację."
    )
}


def build_prompt(
    topic,
    text_length,
    sentence_variability,
    structure_regularity,
    language_smoothness,
    tone_profile
):

    min_words = round(text_length * 0.9)
    max_words = round(text_length * 1.1)

    prompt = f"""
Napisz tekst popularnonaukowy w języku polskim.

TEMAT:
{topic}

DŁUGOŚĆ:
Docelowa liczba słów: {text_length}.
Dopuszczalny zakres: od {min_words} do {max_words} słów.

PARAMETRY STYLISTYCZNE:

1. Zmienność długości zdań:
{SENTENCE_VARIABILITY[sentence_variability]}

2. Regularność struktury:
{STRUCTURE_REGULARITY[structure_regularity]}

3. Wygładzenie języka:
{LANGUAGE_SMOOTHNESS[language_smoothness]}

4. Ton wypowiedzi:
{TONE_PROFILE[tone_profile]}

ZASADY OGÓLNE:

- Zachowaj popularnonaukowy charakter tekstu.
- Przedstawiaj informacje w sposób merytoryczny i zrozumiały.
- Traktuj każdy parametr jako odrębne wymaganie stylistyczne.
- Nie zmieniaj jednej cechy tylko po to, aby spełnić wymagania innej.
- Zróżnicowanie długości zdań nie powinno oznaczać
  znaczącej zmiany ich średniej długości.
- Zachowuj poprawność ortograficzną, gramatyczną i interpunkcyjną
  niezależnie od ustawień.
- Nie wymyślaj badań, danych, cytatów ani doświadczeń osobistych.
- Unikaj nieuzasadnionych uogólnień i przesadnych stwierdzeń.
- Nie stosuj nagłówków ani wypunktowań.
- Przed zakończeniem sprawdź, czy tekst mieści się
  w wymaganym przedziale liczby słów.
- Jeżeli tekst jest za krótki, rozwiń omawiane zagadnienie
  bez zbędnych powtórzeń i wymyślania informacji.
- Nie komentuj zastosowanych ustawień.
- Zwróć wyłącznie gotowy tekst.
"""

    return prompt.strip()