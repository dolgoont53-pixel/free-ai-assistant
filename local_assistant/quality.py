"""Model profiles and local checks. This module never executes generated code."""
import ast
import json
import re
import warnings
from decimal import Decimal

from .calculator import calculate

CODE = re.compile(r"\b(code|coding|debug|debugger|script|function|program|algorithm|python|javascript|typescript|html|css|sql|rust|traceback|exception|bug|refactor|compiler|pytest|unit tests?|stack trace|react|nodejs|java|golang|kotlin|swift|django|fastapi|npm|typescript|segfault|dockerfile|codebase|pull request|git diff|regex|pandas|flask|runtime error|syntaxerror|typeerror|indexerror|nameerror|nullpointerexception)\b|\bC(?:\+\+|#)|\.(?:py|tsx?|jsx?|cpp|rs|go|cs)\b|" + chr(96)*3, re.I)
MATH = re.compile(r"\b(solve|proof|ratio|math|equation|calculate|how many|how much|percent|algebra|probability|average|count|mean|total)\b|\d\s*[-+*/=]\s*\d|%", re.I)
PLAN = re.compile(r"\b(compare|plan|schedule|strategy|explain why|logic|puzzle|infer|deduce|optimize|analyse|analyze)\b", re.I)
PYTHON = re.compile(r"(?m)^ *\x60{3}(?:python3?|py) *\r?\n([\s\S]*?)^ *\x60{3} *$", re.I)
FENCED = re.compile(r"\x60{3}[\s\S]*?(?:\x60{3}|$)")
INSTRUCTIONS = {
    "code": """Act as a careful software engineer. Follow the requested language, version, interfaces and existing style.
For debugging, trace data from caller to failing line. Explain the concrete cause and propose the smallest complete fix.
Use paths and actual line numbers from the supplied excerpts. Do not invent missing definitions, packages or API flags.
For implementation, provide runnable code in language-tagged fences or an applicable patch if requested. Preserve error handling and compatibility.
Check boundary inputs, types, state changes, resource lifetime and concurrency where relevant. Give a focused regression test with expected behavior unless the user wants code only.
For reviews, prioritize actionable defects and show a reproduction. Distinguish tests proposed from checks actually performed.""",
    "math": "Translate the question into a mathematical relation. Use available tools to check arithmetic. Verify units and substitute the result back into the original conditions. Give the result and a short check.",
    "analysis": "Identify constraints, separate facts from assumptions and look for counterexamples. Base the recommendation on the stated goal. Mention uncertainty that could change the conclusion.",
    "general": "Follow the requested format exactly. Answer the user's question without inventing background."
}


def classify(question):
    if CODE.search(question):
        return "code"
    if MATH.search(question):
        return "math"
    if PLAN.search(question):
        return "analysis"
    return "general"


def options(task, thinking, model, context):
    # Separate precise work from open-ended language. Use local per-call settings,
    # without changing the user's base models or the global Ollama configuration.
    precise = task in ("code", "math", "evidence")
    settings = {"num_ctx": context, "num_predict": 3200 if thinking else 2048,
                "temperature": (0.6 if precise else 1.0) if thinking else (0.3 if precise else 0.7),
                "top_p": 0.95 if thinking else 0.8, "top_k": 20}
    if model.startswith("qwen3.5"):
        settings.update(min_p=0.0, repeat_penalty=1.0,
                        presence_penalty=0.0 if precise else (1.5 if thinking else 0.8))
    if task == 'code':
        settings.update(num_predict=min(6144 if thinking else 4608,context//2),
                        temperature=0.45 if thinking else 0.2,top_p=0.9)
    return settings


def check_answer(answer, source_count, need_reference=False):
    """Find specific, testable problems. Passing these checks does not prove correctness."""
    issues = []
    if len(re.findall(r"(?m)^ *\x60{3}", answer)) % 2:
        issues.append("A Markdown code block is unfinished.")
    for i, block in enumerate(PYTHON.findall(answer)[:8], 1):
        if not block.strip() or len(block) > 20000 or block.lstrip().startswith(">>>"):
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # Compile in memory for syntax and context errors only. Never exec.
                compile(block, "<answer>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT, dont_inherit=True)
        except SyntaxError as exc:
            issues.append(f"Python block {i}, line {exc.lineno}: {exc.msg}.")
        except (ValueError, OverflowError, RecursionError):
            issues.append(f"Python block {i} could not be parsed.")
    for i, block in enumerate(re.findall(r'(?mis)^ *\x60{3}json *\r?\n(.*?)^ *\x60{3}',answer)[:8],1):
        try:
            json.loads(block)
        except json.JSONDecodeError as exc:
            issues.append(f'JSON block {i}, line {exc.lineno} — {exc.msg}.')
        except (RecursionError,ValueError):
            issues.append(f'JSON block {i} could not be parsed.')
    plain = re.sub(r"\x60[^\x60\n]*\x60", "", FENCED.sub("", answer))
    if source_count:
        cited = [int(m) for m in re.findall(r"(?<!\w)\[(\d{1,5})\](?!\()", plain)]
        bad = sorted({n for n in cited if not 1 <= n <= source_count})
        if bad:
            issues.append(f"Invalid source numbers {bad[:5]}. Use only sources 1 through {source_count}.")
        if need_reference and not cited and not re.search(r"insufficient|not (?:enough|provided|found)|cannot determine|no evidence", plain, re.I):
            issues.append("Cite the supporting excerpts by number, or say if the evidence is missing.")
    # Only check standalone numeric equalities. Avoid prose, rounded statements and code.
    for line in plain.splitlines()[:120]:
        match = re.fullmatch(r"\s*([\d.+*/()×÷ −-]{3,120})\s*=\s*([+-]?\d+(?:\.\d+)?)\s*", line)
        if not match or not re.search(r"\d\s*[-+*/×÷−]", match[1]):
            continue
        try:
            expected = Decimal(calculate(match[1].strip()))
            seen = Decimal(match[2])
            if abs(expected - seen) > max(abs(expected), Decimal(1)) * Decimal("1e-12"):
                issues.append(f"Check {match[1].strip()}. The calculator gives {expected}. Mark a rounded result as approximate.")
        except ValueError:
            continue
    return issues[:5]
