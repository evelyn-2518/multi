import sys
import math

def calculate(op: str, a: float, b=None) -> float:
    binary_ops = {"add", "sub", "mul", "div", "pow", "percent"}
    
    if op not in binary_ops and op != "sqrt":
        raise ValueError(f"Unsupported operation: {op}")
        
    if op in binary_ops:
        if b is None:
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
        return float(a ** b)
    elif op == "sqrt":
        if a < 0:
            raise ValueError("Cannot calculate square root of a negative number")
        return float(math.sqrt(a))
    elif op == "percent":
        return float((a / 100) * b)
        
    return 0.0 # Unreachable

def main():
    if len(sys.argv) < 3:
        print("Usage: python main.py <op> <a> [b]", file=sys.stderr)
        sys.exit(1)
        
    op = sys.argv[1]
    a_str = sys.argv[2]
    b_str = sys.argv[3] if len(sys.argv) > 3 else None
    
    try:
        a = float(a_str)
        b = float(b_str) if b_str is not None else None
    except ValueError:
        print("Invalid number format", file=sys.stderr)
        sys.exit(1)
        
    try:
        result = calculate(op, a, b)
        print(result)
    except (ValueError, ZeroDivisionError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
