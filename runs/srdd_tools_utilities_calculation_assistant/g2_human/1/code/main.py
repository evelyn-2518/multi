import sys
import math
from typing import Optional

VALID_OPS = {"add", "sub", "mul", "div", "pow", "sqrt", "percent"}
BINARY_OPS = {"add", "sub", "mul", "div", "pow", "percent"}

def calculate(op: str, a: float, b: Optional[float] = None) -> float:
    if op not in VALID_OPS:
        raise ValueError(f"Invalid operation: {op}")
    if op in BINARY_OPS and b is None:
        raise ValueError(f"Operation '{op}' requires two operands")
    
    if op == "add":
        return float(a + b)
    elif op == "sub":
        return float(a - b)
    elif op == "mul":
        return float(a * b)
    elif op == "div":
        if b == 0:
            raise ZeroDivisionError("Division by zero")
        return float(a / b)
    elif op == "pow":
        return float(math.pow(a, b))
    elif op == "sqrt":
        if a < 0:
            raise ValueError("Cannot compute square root of a negative number")
        return float(math.sqrt(a))
    elif op == "percent":
        return float((a / 100.0) * b)

def main():
    args = sys.argv[1:]
    if len(args) < 2 or len(args) > 3:
        print("Usage: python main.py <op> <a> [b]", file=sys.stderr)
        sys.exit(1)
    
    op = args[0]
    try:
        a = float(args[1])
        b = float(args[2]) if len(args) == 3 else None
    except ValueError:
        print("Invalid numeric argument", file=sys.stderr)
        sys.exit(1)
        
    try:
        result = calculate(op, a, b)
        print(result)
        sys.exit(0)
    except (ValueError, ZeroDivisionError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
