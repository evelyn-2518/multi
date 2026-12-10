import math

def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y):
        raise ValueError("Lengths must be equal")
    n = len(x)
    if n < 2:
        raise ValueError("At least 2 data points required")
    
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    num = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    den_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x))
    den_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y))
    
    if den_x == 0 or den_y == 0:
        raise ValueError("Variance is zero")
        
    return num / (den_x * den_y)

def interpret(r: float) -> str:
    if r == 0:
        return "none"
    
    abs_r = abs(r)
    if abs_r >= 0.7:
        strength = "strong"
    elif abs_r >= 0.3:
        strength = "moderate"
    else:
        strength = "weak"
        
    direction = "positive" if r > 0 else "negative"
    return f"{strength} {direction}"
