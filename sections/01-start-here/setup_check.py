"""Checks that this computer is ready for the course.

Run it from VS Code or with:  python setup_check.py
It prints a short report and saves it in outputs/setup_report.txt
"""
import os
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def check_python():
    found = f"{sys.version_info.major}.{sys.version_info.minor}"
    if sys.version_info < (3, 12):
        return "FIX", f"Python {found} is too old. Install Python 3.14 (Setup Guide, step 1)."
    if sys.prefix == sys.base_prefix:
        return "FIX", f"Python {found} works, but .venv is not selected (Setup Guide, step 4)."
    return "OK", f"Python {found}, inside a virtual environment"


def check_packages():
    problems = []
    for line in (FOLDER / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if "==" not in line or line.startswith("#"):
            continue
        name, wanted = line.strip().split("==")
        try:
            if version(name) != wanted:
                problems.append(f"{name} should be {wanted}")
        except PackageNotFoundError:
            problems.append(f"{name} is missing")
    if problems:
        return "FIX", "; ".join(problems) + ". Run: python -m pip install -r requirements.txt"
    return "OK", "All packages installed with the right versions"


def check_computer():
    import psutil

    memory = round(psutil.virtual_memory().total / 1024**3)
    free_disk = round(shutil.disk_usage(FOLDER).free / 1024**3)
    if free_disk < 10:
        return "FIX", f"Only {free_disk} GB free on this disk. Free up at least 10 GB."
    if memory < 8:
        return "OK", f"{memory} GB memory: use Gemini, not Ollama. {free_disk} GB disk free"
    return "OK", f"{memory} GB memory, {free_disk} GB disk free"


def check_data():
    import pandas as pd

    orders = pd.read_csv(FOLDER / "data" / "sample_orders.csv")
    return "OK", f"Read {len(orders)} sample orders"


def check_ai_model():
    from dotenv import load_dotenv
    from ai_model import ask

    if not (FOLDER / ".env").exists():
        return "FIX", "No .env file yet. Copy .env.example and name the copy .env (Setup Guide, step 5)"
    load_dotenv(FOLDER / ".env", override=True)
    provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    if provider == "gemini" and not os.getenv("GEMINI_API_KEY"):
        return "FIX", "GEMINI_API_KEY is empty in your .env file"
    answer = ask("Say hello to a new help desk developer in five words or fewer.")
    return "OK", f"{provider} answered: {answer}"


def explain(error):
    text = str(error)
    if "API key not valid" in text or "API_KEY_INVALID" in text:
        return "Google did not accept the key. Copy it again into .env"
    if "RESOURCE_EXHAUSTED" in text:
        return "The free limit is used up for now. Wait a minute and try again"
    if "Connection refused" in text or "10061" in text:
        return "Ollama is not running. Start the Ollama app and try again"
    if "404" in text:
        return "Model not found. Check the model name in .env"
    return f"{type(error).__name__}: {text[:120]}"


def main():
    checks = [
        ("Python", check_python),
        ("Packages", check_packages),
        ("Computer", check_computer),
        ("Data", check_data),
        ("AI model", check_ai_model),
    ]
    lines = []
    for name, check in checks:
        try:
            result, message = check()
        except Exception as error:
            result, message = "FIX", explain(error)
        lines.append(f"[{result:^3}] {name:<9} {message}")
        print(lines[-1])
        if result == "FIX" and name in ("Python", "Packages"):
            break  # the later checks need these two first

    ready = all(line.startswith("[OK") for line in lines)
    lines.append("You are ready for Section 2." if ready else "Fix the lines marked FIX, then run this again.")
    print("\n" + lines[-1])

    (FOLDER / "outputs").mkdir(exist_ok=True)
    (FOLDER / "outputs" / "setup_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
