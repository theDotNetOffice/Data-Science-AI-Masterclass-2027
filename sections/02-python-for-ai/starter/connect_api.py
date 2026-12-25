"""Lecture 2.4: connect to an API, then to Ollama, with the same small function.

Start parcel_service.py in a second terminal first. Ollama must be running for parts 3 and 4.
"""
import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv

from ai_model import ask

load_dotenv()

PARCELS = "http://127.0.0.1:9000/parcels/"
OLLAMA = "http://127.0.0.1:11434/api/generate"


def call_api(address, data=None):
    """Send a question to an address and return the answer as a dictionary."""
    request = urllib.request.Request(address)
    # TODO 2 (for Ollama): if there is data, turn it into JSON text, put it into
    #   request.data and add the header "Content-Type: application/json"

    # TODO 1: open the request with urlopen, read the text and return it as a dictionary
    return {}


def ask_the_delivery_company():
    print("1. Where is parcel 10483?")
    parcel = call_api(PARCELS + "10483")
    print(parcel)
    if not parcel:
        raise SystemExit("Finish TODO 1 in call_api first.")
    # TODO 3: print the status and the day

    print("\n2. And parcel 99999?")
    try:
        call_api(PARCELS + "99999")
    except urllib.error.HTTPError as error:
        print("The answer is", error.code)
    return parcel


def ask_ollama_directly():
    print("\n3. The same function, now with Ollama")
    question = {
        "model": os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
        "prompt": "Say hello to Leo in one short sentence.",
        "stream": False,
        "think": False,
    }
    answer = call_api(OLLAMA, question)
    print("Keys in the answer:", ", ".join(answer))
    print("Response:", answer["response"].strip())
    print("Tokens:", answer["eval_count"])


def write_to_leo(parcel):
    print("\n4. Both together")
    prompt = f"""You work at the help desk of a small online shop.
Leo asks: where is my order?
Facts: the parcel is {parcel["status"]} and arrives on {parcel["arrives"]}.
Answer Leo in one or two short sentences. Use only these facts."""
    print(ask(prompt))


if __name__ == "__main__":
    try:
        parcel = ask_the_delivery_company()
        ask_ollama_directly()
        write_to_leo(parcel)
    except urllib.error.URLError as error:
        print("Nobody answers at this address:", error.reason)
        print("Is parcel_service.py running? Is Ollama running?")
