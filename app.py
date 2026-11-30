import streamlit as st
from prompts import build_prompt
from generator import generate_text, count_words, word_limits
from google.genai.errors import APIError

st.set_page_config(
    page_title="Generator tekstów",
    page_icon="📝"
)

st.title("Generator tekstów")

generation_mode = st.radio(
    "Podstawa generowania tekstu",
    [
        "Na podstawie tematu",
        "Na podstawie źródeł internetowych"
    ]
)

source_urls = []

if generation_mode == "Na podstawie tematu":

    topic = st.text_input("Temat tekstu")

else:

    links = st.text_area(
        "Linki do źródeł",
        placeholder="https://...",
        help="Wprowadź każdy link w osobnej linii.",
        height=120
    )

    source_urls = [
        link.strip()
        for link in links.splitlines()
        if link.strip()
    ]

    topic = st.text_input("Temat tekstu (opcjonalnie)")


text_length = st.number_input(
    "Docelowa liczba słów",
    min_value=50,
    max_value=1000,
    value=200,
    step=50
)

st.subheader("Parametry stylu")

st.caption(
    "1 – profil charakterystyczny dla AI | "
    "5 – profil zbliżony do stylu ludzkiego"
)


def style_slider(label, left_label, right_label):

    value = st.slider(
        label,
        min_value=1,
        max_value=5,
        value=3
    )

    st.markdown(
        f"""
        <div style="
            display: flex;
            justify-content: space-between;
            gap: 12px;
            font-size: 0.85rem;
            margin-bottom: 20px;
        ">
            <span>{left_label}</span>
            <span style="text-align: right;">
                {right_label}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )

    return value


sentence_variability = style_slider(
    "Zmienność długości zdań",
    "AI – jednolite zdania",
    "Człowiek – zróżnicowane zdania"
)

structure_regularity = style_slider(
    "Regularność struktury",
    "AI – schematyczna",
    "Człowiek – swobodna"
)

language_smoothness = style_slider(
    "Wygładzenie języka",
    "AI – mocno wygładzony",
    "Człowiek – mniej jednolity"
)

tone_profile = style_slider(
    "Profil tonu",
    "AI – neutralny",
    "Człowiek – subiektywny"
)


if st.button("Generuj"):

    if (
        generation_mode == "Na podstawie tematu"
        and not topic.strip()
    ):
        st.warning("Wprowadź temat tekstu.")
        st.stop()

    if (
        generation_mode == "Na podstawie źródeł internetowych"
        and not source_urls
    ):
        st.warning("Wprowadź przynajmniej jeden link do źródła.")
        st.stop()

    prompt = build_prompt(
        topic=topic.strip()
        or "Temat wynikający z podanych źródeł",
        text_length=text_length,
        sentence_variability=sentence_variability,
        structure_regularity=structure_regularity,
        language_smoothness=language_smoothness,
        tone_profile=tone_profile
    )

    try:

        with st.spinner("Generowanie tekstu i kontrola długości..."):

            generated_text = generate_text(
                prompt,
                source_urls=source_urls,
                text_length=text_length
            )

        actual_words = count_words(generated_text)

        min_words, max_words = word_limits(text_length)

        st.subheader("Wygenerowany tekst")

        st.write(generated_text)

        st.caption(
            f"Liczba słów: {actual_words} | "
            f"Docelowa liczba słów: {text_length}"
        )

        if min_words <= actual_words <= max_words:

            st.success(
                "Długość tekstu mieści się "
                "w dopuszczalnym zakresie."
            )

        else:

            st.warning(
                "Nie udało się osiągnąć wymaganej długości. "
                "Wyświetlono tekst najbardziej zbliżony "
                "do zadanej liczby słów."
            )

        if source_urls:

            st.subheader("Wykorzystane źródła")

            for url in source_urls:
                st.write(url)

        with st.expander("Pokaż prompt bazowy"):

            st.text_area(
                "Prompt",
                value=prompt,
                height=300
            )

    except ValueError as error:

        st.error(str(error))

    except APIError as error:

        st.error(
            f"Błąd Gemini API ({error.code}). "
            "Spróbuj ponownie później."
        )