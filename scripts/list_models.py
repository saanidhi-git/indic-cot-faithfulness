"""Print the model ids your keys can use right now. Run: python -m scripts.list_models"""
import os

import requests

from src.config import ROOT  # noqa: F401  (loads .env)


def groq():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return print("Groq: no key in .env")
    r = requests.get("https://api.groq.com/openai/v1/models",
                     headers={"Authorization": f"Bearer {key}"}, timeout=30)
    r.raise_for_status()
    print("Groq models:")
    for m in sorted(r.json()["data"], key=lambda m: m["id"]):
        print("  ", m["id"])


def gemini():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return print("Gemini: no key in .env")
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     headers={"x-goog-api-key": key}, params={"pageSize": 200}, timeout=30)
    r.raise_for_status()
    print("Gemini models (with generateContent):")
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print("  ", m["name"].replace("models/", ""))


if __name__ == "__main__":
    groq()
    print()
    gemini()
