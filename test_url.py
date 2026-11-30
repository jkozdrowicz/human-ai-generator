from generator import client
from google.genai.types import GenerateContentConfig

url = "https://pl.wikipedia.org/wiki/Sen"

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=f"""
    Przeczytaj stronę internetową: {url}
    Podaj trzy informacje zawarte na tej stronie.
    Odpowiedz w języku polskim.
    """,
    config=GenerateContentConfig(
        tools=[{"url_context": {}}]
    )
)

print("ODPOWIEDŹ MODELU:")
print(response.text)

print("\nSTATUS ODCZYTANIA ŹRÓDŁA:")
print(response.candidates[0].url_context_metadata)