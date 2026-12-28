"""Checks the box without Docker:  python check.py"""
import re
import shlex
from fnmatch import fnmatch
from pathlib import Path

HERE = Path(__file__).resolve().parent


def lines_of(name):
    return [line.strip() for line in (HERE / name).read_text(encoding="utf-8").splitlines() if line.strip() and not line.strip().startswith("#")]


def stays_outside(name):
    return any(fnmatch(name, line.rstrip("/")) for line in lines_of(".dockerignore"))


def copied():
    """Which files of the project end up in the box?"""
    inside = set()
    for line in lines_of("Dockerfile"):
        if line.upper().startswith("COPY "):
            for source in shlex.split(line)[1:-1]:
                path = (HERE / source).resolve()
                files = [path] if path.is_file() else [file for file in path.rglob("*") if file.is_file()]
                inside |= {file.relative_to(HERE).as_posix() for file in files}
    return {name for name in inside if not any(stays_outside(part) for part in (name, name.split("/")[0]))}


def setting(name):
    found = re.findall(rf"\b{name}[= ]([^\s\"]+)", "\n".join(line for line in lines_of("Dockerfile") if line.upper().startswith("ENV")))
    return found[-1] if found else None


def ports():
    """The port outside and the port inside, from compose.yaml."""
    found = re.search(r"(\d+):(\d+)", "\n".join(line for line in lines_of("compose.yaml")))
    return found.groups() if found else (None, None)


CHECKS = [
    ("All packages that app.py needs are on the list", lambda: {"fastapi", "uvicorn"} <= {re.split(r"[=<>\[ ]", line)[0].lower() for line in lines_of("requirements.txt")}),
    ("All files that app.py needs are in the box", lambda: {"app.py", "data/rules.json"} <= copied()),
    ("The app also listens to visitors from outside of the box", lambda: setting("HOST") == "0.0.0.0"),
    ("The door outside leads to the right door inside", lambda: ports()[1] == (setting("PORT") or "8000")),
    ("No secret goes into the box", lambda: stays_outside(".env") and ".env" not in copied()),
]


def main():
    results = [check() for _, check in CHECKS]
    for (text, _), good in zip(CHECKS, results):
        print("  ok     " if good else "  wrong  ", text)
    print("\nThe box is ready." if all(results) else f"\n{results.count(False)} of 5 are still wrong.")


if __name__ == "__main__":
    main()
