import sys
import math
from typing import Optional

def calculate(op: str, a: float, b: Optional[float] = None) -> float:
    if op in ("add", "sub", "mul", "div", "pow"):
        if b is None:
            raise ValueError(f"Missing operand 'b' for operation '{op}'")
        if op == "add":
            return a + b
        elif op == "sub":
            return a - b
        elif op == "mul":
            return a * b
        elif op == "div":
            if b == 0:
                raise ZeroDivisionError("Division by zero")
            return a / b
        elif op == "pow":
            return a ** b
    elif op == "sqrt":
        if a < 0:
            raise ValueError("Cannot calculate square root of a negative number")
        return math.sqrt(a)
    elif op == "percent":
        if b is None:
            raise ValueError(f"Missing operand 'b' for operation '{op}'")
        return a / 100.0 * b
    else:
        raise ValueError(f"Unknown operation: '{op}'")

def main():
    if len(sys.argv) < 3:
        sys.stderr.write("Usage: python main.py <op> <a> [b]\n")
        sys.exit(1)
    
    op = sys.argv[1]
    try:
        a = float(sys.argv[2])
        b = float(sys.argv[3]) if len(sys.argv) > 3 else None
    except ValueError:
        sys.stderr.write("Error: Invalid number format\n")
        sys.exit(1)
        
    try:
        result = calculate(op, a, b)
        print(result)
    except (ValueError, ZeroDivisionError) as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
