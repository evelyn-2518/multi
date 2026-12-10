import sys
import math
from typing import Optional

def calculate(op: str, a: float, b: Optional[float] = None) -> float:
    if op in ("add", "sub", "mul", "div", "pow", "percent"):
        if b is None:
            raise ValueError("Missing required argument 'b'")
        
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
            return float(a ** b)
        elif op == "percent":
            return float(b * (a / 100))
    elif op == "sqrt":
        if a < 0:
            raise ValueError("Cannot calculate square root of a negative number")
        return float(math.sqrt(a))
    else:
        raise ValueError(f"Unknown operation: {op}")

def main():
    args = sys.argv[1:]
    
    if len(args) < 2 or len(args) > 3:
        print("Usage: python main.py <op> <a> [b]", file=sys.stderr)
        sys.exit(1)

    op = args[0]
    
    try:
        a = float(args[1])
    except ValueError:
        print(f"Invalid number: {args[1]}", file=sys.stderr)
        sys.exit(1)

    b = None
    if len(args) == 3:
        try:
            b = float(args[2])
        except ValueError:
            print(f"Invalid number: {args[2]}", file=sys.stderr)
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
