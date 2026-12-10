import math
import sys

BINARY = {"add", "sub", "mul", "div", "pow", "percent"}


def calculate(op, a, b=None):
    a = float(a)
    if op == "sqrt":
        if a < 0:
            raise ValueError("cannot take square root of a negative number")
        return math.sqrt(a)
    if op not in BINARY:
        raise ValueError(f"unknown operation: {op}")
    if b is None:
        raise ValueError(f"operation {op} needs two numbers")
    b = float(b)
    if op == "add":
        return a + b
    if op == "sub":
        return a - b
    if op == "mul":
        return a * b
    if op == "div":
        if b == 0:
            raise ZeroDivisionError("division by zero")
        return a / b
    if op == "pow":
        return float(a ** b)
    return a * b / 100.0


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: python main.py <op> <a> [b]", file=sys.stderr)
        return 2
    try:
        nums = [float(x) for x in argv[1:]]
        result = calculate(argv[0], *nums)
    except (ValueError, ZeroDivisionError, TypeError, OverflowError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
