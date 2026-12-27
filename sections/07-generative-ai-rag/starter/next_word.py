"""Lecture 7.1: a language model does one thing. It guesses the next word. We look at its list, and we play with the temperature."""
import json
import math
from functools import lru_cache

import numpy as np
from dotenv import load_dotenv

from ai_model import open_ollama, provider
from load_data import FOLDER, load_messages

load_dotenv()

# Some answers of the model qwen3.5:4b, saved for you. So you can follow this lecture without Ollama too.
SAVED = load_messages(FOLDER / "data" / "next_words.json")


def share_out(words):
    """Most apps do the same: they keep only the best words. This is called top k, and here k is 20."""
    sum_of_all = sum(chance for _, chance in words)
    return [(word, chance / sum_of_all) for word, chance in words]


@lru_cache(maxsize=500)
def next_words(text):
    """The 20 best candidates for the next word. They share the 100% between them, all the others are out."""
    if text in SAVED:
        return share_out(SAVED[text])
    if provider() != "ollama":
        raise RuntimeError("Gemini does not show its list. Please use Ollama, or one of the saved texts.")
    question = {"prompt": text, "raw": True, "stream": False, "logprobs": True, "top_logprobs": 20,
                "options": {"num_predict": 1, "temperature": 0}}
    with open_ollama(question) as response:
        best = json.loads(response.read())["logprobs"][0]["top_logprobs"]
    return share_out([(word["token"], math.exp(word["logprob"])) for word in best])


def heat(chances, temperature):
    """Cold: the favourite gets everything. Hot: the others get a chance too."""
    chances = np.array(chances)
    if temperature == 0:
        return (chances == chances.max()).astype(float)
    # TODO 1: take every chance to the power of 1 / temperature. Then divide by the sum, so that all shares are 100% together
    return chances


def write(text, count, temperature, dice):
    """This is how every language model writes: look at the list, choose one word, put it at the end, and start again."""
    for _ in range(count):
        words, chances = zip(*next_words(text))
        text += dice.choice(words, p=heat(chances, temperature))
    return text


def count_tokens(text):
    with open_ollama({"prompt": text, "raw": True, "stream": False, "options": {"num_predict": 1}}) as response:
        return json.loads(response.read())["prompt_eval_count"]


def main():
    for text in ("Once upon a", "The cup arrived broken, and I want my"):
        print(f"\n{text} ...")
        for word, chance in next_words(text)[:5]:
            print(f"  {chance:6.1%}  {word!r}")

    print("\nThe same list with another temperature:")
    words, chances = zip(*next_words("The cup arrived broken, and I want my"))
    for temperature in (0.2, 1, 2):
        shares = heat(chances, temperature)
        print(f"  {temperature:3}  " + "  ".join(f"{word.strip()} {share:.0%}" for word, share in list(zip(words, shares))[:4]))

    print("\nWord by word, with temperature 0:")
    print(" ", write("Dear Meera, we are sorry that your cup", 9, 0, np.random.default_rng(1)))

    if provider() == "ollama":
        print("\nHow many tokens?")
        texts = ("cup", "strawberry", "10482", "My cup arrived broken. I want my money back.", "मेरा कप टूटा हुआ आया। मुझे अपने पैसे वापस चाहिए।")
        try:
            for text in texts:
                print(f"  {count_tokens(text):3}  {text}")
        except OSError:
            print("  Ollama does not answer. Please start the Ollama app.")


if __name__ == "__main__":
    main()
