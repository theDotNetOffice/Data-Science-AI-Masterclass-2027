"""The file that talks to the AI model you chose in the .env file.

New in Section 7: rules for the model (system), a fixed form for the answer, the temperature, and answers word by word.
"""
import json
import os
import urllib.request


def provider():
    name = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    if name not in ("gemini", "ollama"):
        raise ValueError("AI_PROVIDER must be gemini or ollama")
    return name


def model_name():
    if provider() == "gemini":
        return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


# ---------- Ollama: a model on your own computer ----------

def open_ollama(question):
    """Send one question to Ollama and return the open connection."""
    request = urllib.request.Request(
        os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/generate",
        data=json.dumps({"model": model_name(), **question}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    # The first answer is slow, because the model is loaded into memory.
    return urllib.request.urlopen(request, timeout=600)


def ollama_question(prompt, system, form, temperature, stream):
    question = {"prompt": prompt, "stream": stream, "think": False}
    if system:
        question["system"] = system
    if form:
        question["format"] = form.model_json_schema()
    if temperature is not None:
        question["options"] = {"temperature": temperature}
    return question


# ---------- Gemini: a model on the internet ----------

def gemini_question(prompt, system, form, temperature):
    from google import genai
    from google.genai import types

    config = types.GenerateContentConfig(system_instruction=system, temperature=temperature)
    if form:
        config.response_mime_type = "application/json"
        config.response_schema = form
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY")), {"model": model_name(), "contents": prompt, "config": config}


# ---------- What the rest of our app uses ----------

def ask(prompt, system=None, form=None, temperature=None):
    """The whole answer at once."""
    if provider() == "gemini":
        client, question = gemini_question(prompt, system, form, temperature)
        return client.models.generate_content(**question).text.strip()
    with open_ollama(ollama_question(prompt, system, form, temperature, stream=False)) as response:
        return json.loads(response.read())["response"].strip()


def ask_in_pieces(prompt, system=None, temperature=None):
    """The same answer, but every piece comes as soon as the model has written it."""
    if provider() == "gemini":
        client, question = gemini_question(prompt, system, None, temperature)
        for piece in client.models.generate_content_stream(**question):
            yield piece.text or ""
        return
    with open_ollama(ollama_question(prompt, system, None, temperature, stream=True)) as response:
        for line in response:
            yield json.loads(line)["response"]
