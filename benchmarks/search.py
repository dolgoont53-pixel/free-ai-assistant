"""Measure literal project search. This benchmark never loads a chat model."""

import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from local_assistant import project


def make_project():
    # Stay below the text limit while leaving room for an exact token count.
    files = []
    for n in range(99):
        files.append({"title": f"pkg/module_{n:02}.py",
                      "text": f"# Module {n}\n" + "answer = 1\n" * 1900, "url": ""})
    files.append({"title": "pkg/checkout.py",
                  "text": "def total_due(cart):\n    return sum(cart)\n", "url": ""})
    remaining = 1_000_000 - project.measure(files)["tokens"]
    if remaining <= 0:
        raise ValueError("Unexpected token count in the fixed input")
    files.append({"title": "padding.txt", "text": " x" * remaining, "url": ""})
    return files


def main():
    if project.tokenizer() is None:
        raise SystemExit("Use the bundled Windows tokenizer or install tokenizers==0.22.2")
    files = make_project()
    info = project.measure(files)
    if info["tokens"] != 1_000_000 or info["unit"] != "Qwen tokens":
        raise RuntimeError(f"Unexpected corpus size: {info}")
    print(platform.python_version(), info)
    elapsed = []
    for i in range(22):
        start = perf_counter_ns()
        result = project.inspect("/find", "total_due", files)
        duration = (perf_counter_ns() - start) / 1_000_000
        if "pkg/checkout.py:1" not in result or result.count("def total_due") != 1:
            raise RuntimeError("The expected location was not found")
        if i >= 2:
            elapsed.append(duration)
    print("Milliseconds:", ", ".join(f"{v:.2f}" for v in elapsed))
    print(f"Median {statistics.median(elapsed):.2f} ms (range {min(elapsed):.2f}–{max(elapsed):.2f})")


if __name__ == "__main__":
    main()
