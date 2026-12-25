import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

def call_gemini(prompt: str, temperature: float = 0.1) -> dict:
    """Call Gemini via new google-genai SDK. Raises on failure — never fabricate."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt,
        config={
            "temperature": temperature,
            "response_mime_type": "application/json",
        },
    )
    text = response.text
    if not text:
        raise RuntimeError("Empty response from Gemini")
    return json.loads(text)