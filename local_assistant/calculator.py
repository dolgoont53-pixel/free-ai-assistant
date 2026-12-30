"""A small arithmetic tool. No eval, imports, attributes or arbitrary calls."""
import ast
import operator
from decimal import Decimal, DecimalException, localcontext

TOOL = {"type": "function", "function": {
    "name": "calculate",
    "description": "Check a numerical expression. Supports + - * / ** sqrt(), parentheses and decimals. For percentages divide by 100.",
    "parameters": {"type": "object", "properties": {
        "expression": {"type": "string", "description": "Arithmetic only. Example: 127 * 18 / 100"}
    }, "required": ["expression"]}
}}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow}
EXAMPLE = "Use numbers, parentheses, + - * / ^ and sqrt(). For example, /calc 165 * 12 / 100"


def calculate(expr):
    if not isinstance(expr, str) or not 0 < len(expr) <= 240:
        raise ValueError(EXAMPLE)
    expr = expr.strip().replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = Decimal(ast.get_source_segment(expr, node))
            if not value.is_finite() or abs(value.adjusted()) > 250:
                raise ValueError("Number outside the calculator range.")
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.USub, ast.UAdd):
            value = visit(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and (abs(b) > 100 or b != int(b)):
                raise ValueError("Use an integer exponent between -100 and 100.")
            return OPS[type(node.op)](a, b)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "sqrt" and len(node.args) == 1 and not node.keywords):
            return visit(node.args[0]).sqrt()
        raise ValueError(EXAMPLE)

    try:
        root = ast.parse(expr, mode="eval")
        if sum(1 for _ in ast.walk(root)) > 120:
            raise ValueError("Please shorten the expression.")
        with localcontext() as ctx:
            ctx.prec, ctx.Emax, ctx.Emin = 40, 500, -500
            value = +visit(root.body)
            out = format(value, "f")
            return out.rstrip("0").rstrip(".") if "." in out else out
    except (SyntaxError, DecimalException, OverflowError) as exc:
        raise ValueError("Invalid expression, division by zero, or result outside range.") from exc
