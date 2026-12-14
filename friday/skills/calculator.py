import ast
import operator
from friday.skills.base import BaseSkill


# Safe arithmetic operators only
ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

# Safe nodes for arithmetic only
ALLOWED_NODES = {
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.USub,
    ast.UAdd,
}


def safe_eval(expression: str):
    """
    Safely evaluate an arithmetic expression using AST.
    Only allows: +, -, *, /, %, **, parentheses, numbers.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        raise ValueError("Invalid expression syntax")

    # Validate all nodes are allowed
    for node in ast.walk(tree):
        if type(node) not in ALLOWED_NODES:
            raise ValueError(f"Disallowed expression: {type(node).__name__}")
        if isinstance(node, ast.BinOp) and type(node.op) not in ALLOWED_OPERATORS:
            raise ValueError(f"Disallowed operator: {type(node.op).__name__}")
        if isinstance(node, ast.UnaryOp) and type(node.op) not in ALLOWED_OPERATORS:
            raise ValueError(f"Disallowed unary operator: {type(node.op).__name__}")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Only numeric constants allowed")
        if isinstance(node, ast.BinOp):
            left = _eval(node.left)
            right = _eval(node.right)
            op_func = ALLOWED_OPERATORS[type(node.op)]
            return op_func(left, right)
        if isinstance(node, ast.UnaryOp):
            operand = _eval(node.operand)
            op_func = ALLOWED_OPERATORS[type(node.op)]
            return op_func(operand)
        raise ValueError(f"Unsupported node: {type(node).__name__}")

    return _eval(tree)


class CalculatorSkill(BaseSkill):

    @property
    def name(self):
        return "calculator"

    def execute(self, prompt):
        try:
            expression = prompt.lower()
            expression = expression.replace("multiplied by", "*")
            expression = expression.replace("multiplied", "*")
            expression = expression.replace("times", "*")
            expression = expression.replace("divided by", "/")
            expression = expression.replace("divide by", "/")
            expression = expression.replace("divide", "/")
            expression = expression.replace("plus", "+")
            expression = expression.replace("minus", "-")
            expression = expression.replace("add", "+")
            expression = expression.replace("subtract", "-")

            allowed = "0123456789+-*/(). "
            expression = "".join(
                c for c in expression
                if c in allowed
            ).strip()

            if not expression:
                return None

            result = safe_eval(expression)
            return f"Sir, the result is {result}."

        except Exception:
            return None