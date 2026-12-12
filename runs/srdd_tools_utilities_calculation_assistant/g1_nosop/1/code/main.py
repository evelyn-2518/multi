import sys
import math
from typing import Optional

def calculate(op: str, a: float, b: Optional[float] = None) -> float:
    if op == "add":
        if b is None:
            raise ValueError("Missing operand b")
        return float(a) + float(b)
    elif op == "sub":
        if b is None:
            raise ValueError("Missing operand b")
        return float(a) - float(b)
    elif op == "mul":
        if b is None:
            raise ValueError("Missing operand b")
        return float(a) * float(b)
    elif op == "div":
        if b is None:
            raise ValueError("Missing operand b")
        if float(b) == 0:
            raise ZeroDivisionError("Division by zero")
        return float(a) / float(b)
    elif op == "pow":
        if b is None:
            raise ValueError("Missing operand b")
        return float(a) ** float(b)
    elif op == "sqrt":
        if float(a) < 0:
            raise ValueError("Square root of negative number")
        return math.sqrt(float(a))
    elif op == "percent":
        if b is None:
            raise ValueError("Missing operand b")
        return (float(a) / 100.0) * float(b)
    else:
        raise ValueError(f"Unknown operation: {op}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python main.py <op> <a> [b]", file=sys.stderr)
        sys.exit(1)
    
    op = sys.argv[1]
    try:
        a = float(sys.argv[2])
        b = None
        if len(sys.argv) > 3:
            b = float(sys.argv[3])
        
        result = calculate(op, a, b)
        print(result)
    except (ValueError, ZeroDivisionError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
