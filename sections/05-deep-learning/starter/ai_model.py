"""One small function that talks to the AI model you chose in the .env file."""
import json
import os
import urllib.request


def ask_gemini(prompt):
    from google import genai

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    answer = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt,
    )
    return answer.text.strip()


def ask_ollama(prompt):
    address = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/generate"
    question = {
        "model": os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
        "prompt": prompt,
        "stream": False,
        "think": False,
    }
    request = urllib.request.Request(
        address,
        data=json.dumps(question).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    # The first answer is slow, because the model is loaded into memory.
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.loads(response.read())["response"].strip()


def ask(prompt):
    provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    if provider == "ollama":
        return ask_ollama(prompt)
    if provider == "gemini":
        return ask_gemini(prompt)
    raise ValueError("AI_PROVIDER must be gemini or ollama")
