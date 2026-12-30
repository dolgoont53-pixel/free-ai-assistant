"""Deterministic tools that only read the data supplied for the current chat."""
import ast
import csv
import io
import re
from decimal import Decimal, localcontext
from fractions import Fraction

from .calculator import TOOL, calculate


def schema(name, description, properties):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {
            k: {"type": t, "description": d} for k, (t, d) in properties.items()
        }, "required": list(properties), "additionalProperties": False}
    }}


SOLVER = schema("solve_linear", "Solve a one-variable linear equation with exact fractions.",
                {"equation": ("string", "One equation in x, for example 4*(x-3) = x/5 + 2.")})
TABLE = schema("column_stats", "Calculate count, missing, sum, mean, min and max across an ENTIRE numeric CSV or TSV column. Only unfiltered summaries.",
               {"source": ("integer", "One-based source number"), "column": ("string", "Exact column header")})


def linear_form(text):
    # Each node evaluates to a pair (a, b) representing a*x + b.
    text = text.strip().lower().replace("−", "-").replace("×", "*").replace("÷", "/")
    if not re.fullmatch(r"[\d\s.x+*/()-]+", text, flags=re.ASCII):
        raise ValueError("Use x as the unknown and use decimal numbers or fractions.")
    text = re.sub(r"(?<=[0-9)])\s*(?=x|\()", "*", text)
    text = re.sub(r"x\s*(?=\()", "x*", text)
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Check parentheses and operators in the equation.") from exc
    if sum(1 for _ in ast.walk(tree)) > 120:
        raise ValueError("Use a shorter equation.")

    def visit(node):
        if isinstance(node, ast.Name) and node.id == "x":
            return Fraction(1), Fraction(0)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(0), Fraction(ast.get_source_segment(text, node))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            a, b = visit(node.operand)
            return (-a, -b) if isinstance(node.op, ast.USub) else (a, b)
        if isinstance(node, ast.BinOp):
            a, b = visit(node.left)
            c, d = visit(node.right)
            if isinstance(node.op, ast.Add):
                return a + c, b + d
            if isinstance(node.op, ast.Sub):
                return a - c, b - d
            if isinstance(node.op, ast.Mult) and not (a and c):
                return a * d + b * c, b * d
            if isinstance(node.op, ast.Div) and not c:
                if not d:
                    raise ValueError("Cannot divide by zero.")
                return a / d, b / d
        raise ValueError("Only linear equations with constant denominators are supported.")
    return visit(tree.body)


def solve_linear(equation):
    if not isinstance(equation, str) or len(equation) > 240 or equation.count("=") != 1:
        raise ValueError("Enter one linear equation, such as /solve 2x + 3 = 11.")
    left, right = equation.split("=")
    a, b = linear_form(left)
    c, d = linear_form(right)
    if a == c:
        return "Every real x is a solution." if b == d else "No solution."
    x = (d - b) / (a - c)
    value = a * x + b
    if value != c * x + d:
        raise ValueError("Substitution failed.")
    return f"x = {x}\n\nSubstituting this value gives {value} on both sides."


def is_table(source):
    return not source.get("url") and source["title"].lower().endswith((".csv", ".tsv"))


def table_rows(source):
    if not is_table(source):
        raise ValueError("Attach a CSV or TSV text file.")
    sep = "\t" if source["title"].lower().endswith(".tsv") else ","
    return csv.reader(io.StringIO(source["text"].lstrip("\ufeff"), newline=""), delimiter=sep, strict=True)


def headers(source):
    try:
        return [h.strip() for h in next(table_rows(source), [])]
    except csv.Error as exc:
        raise ValueError("Cannot parse the table header.") from exc


def column_stats(sources, source, column):
    if type(source) is not int or not 1 <= source <= len(sources):
        raise ValueError("Choose the number of an attached table.")
    item = sources[source - 1]
    cols = headers(item)
    if not isinstance(column, str) or not column.strip():
        raise ValueError("Specify a column name.")
    matches = [i for i, h in enumerate(cols) if h.casefold() == column.strip().casefold()]
    if len(matches) != 1:
        raise ValueError("Use a unique column header. Available names include " + ", ".join(cols[:12])[:300])
    i = matches[0]
    reader = table_rows(item)
    next(reader)
    count = blanks = 0
    low = high = None
    with localcontext() as ctx:
        ctx.prec = 100
        total = Decimal(0)
        try:
            for row in reader:
                if not row:
                    continue
                if len(row) != len(cols):
                    raise ValueError(f"Inconsistent column count at line {reader.line_num}.")
                cell = row[i].strip()
                if not cell:
                    blanks += 1
                    continue
                if len(cell) > 40 or not re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)", cell):
                    raise ValueError(f"Expected a plain decimal number or an empty cell at line {reader.line_num}.")
                number = Decimal(cell)
                low = number if low is None else min(low, number)
                high = number if high is None else max(high, number)
                count += 1
                total += number
        except csv.Error as exc:
            raise ValueError(f"Malformed table near line {reader.line_num}.") from exc
        if not count:
            raise ValueError("This column contains no numbers.")
        ctx.prec = 16
        mean = total / count
    return (f"{cols[i]} [{source}] across the full column\n\n"
            f"Count = {count}\nBlank cells = {blanks}\nSum = {total:f}\n"
            f"Mean = {mean:f}\nMinimum = {low:f}\nMaximum = {high:f}")


def direct_answer(prompt, sources):
    command, *rest = prompt.split(maxsplit=1)
    if command.casefold() == "/stats":
        if not rest:
            raise ValueError("Example: /stats Revenue or /stats 2 Revenue")
        m = re.fullmatch(r"(?:(\d+)\s+)?(.+)", rest[0])
        if not m:
            raise ValueError("Specify one column header.")
        return column_stats(sources, int(m[1] or "1"), m[2])
    if command.casefold() == "/solve":
        return solve_linear(rest[0] if rest else "")
    # Do not grab code, prose, or nonlinear problems meant for the language model.
    equation = re.sub(r"^solve(?: for x)?\s*:?\s+", "", prompt.rstrip("?"), flags=re.I)
    if ("x" in equation.lower() and equation.count("=") == 1
            and re.fullmatch(r"[\dxX\s.=+*/()×÷−-]+", equation)):
        try:
            return solve_linear(equation)
        except ValueError:
            pass
    return None


def available_tools(question, sources):
    result = []
    if re.search(r"\b(calculate|arithmetic|percent(?:age)?|how much|how many|evaluate|compute|total|ratio|solve|equation|difference|multiply|divide|sum|average|mean|cost|discount|price)\b|%|\d\s*[-+*/×÷]\s*\d", question, re.I):
        result.append(TOOL)
    if re.search(r"\b(solve|equation|algebra|unknown)\b|[xX]\s*[=+*/-]", question, re.I):
        result.append(SOLVER)
    if any(is_table(item) for item in sources):
        result.append(TABLE)
    return result


def execute(name, args, sources):
    if not isinstance(args, dict):
        raise ValueError("Expected a JSON object.")
    if name == "calculate":
        expr = args.get("expression")
        return f"{expr} = {calculate(expr)}"
    if name == "solve_linear":
        return solve_linear(args.get("equation"))
    if name == "column_stats":
        return column_stats(sources, args.get("source"), args.get("column"))
    raise ValueError("Unknown tool.")
