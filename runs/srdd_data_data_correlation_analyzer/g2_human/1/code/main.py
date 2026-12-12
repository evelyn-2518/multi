import csv
import sys
import math
from typing import Optional, List, Dict, Tuple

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

def pearson(x: list, y: list) -> float:
    if len(x) != len(y):
        raise ValueError("Lengths must be equal")
    if len(x) < 2:
        raise ValueError("At least 2 data points required")
    
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    sum_sq_diff_x = sum((xi - mean_x) ** 2 for xi in x)
    sum_sq_diff_y = sum((yi - mean_y) ** 2 for yi in y)
    sum_cross_diff = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    
    if sum_sq_diff_x == 0 or sum_sq_diff_y == 0:
        raise ValueError("Variance is zero")
    
    std_x = math.sqrt(sum_sq_diff_x)
    std_y = math.sqrt(sum_sq_diff_y)
    
    r = sum_cross_diff / (std_x * std_y)
    return max(-1.0, min(1.0, r))

def load_csv(path: str) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        try:
            headers = next(reader)
        except StopIteration:
            raise ValueError("Empty file")
        
        rows = list(reader)
        if not rows:
            raise ValueError("No data rows")
        
        data = {}
        for i, header in enumerate(headers):
            col_values = []
            is_numeric = True
            for row in rows:
                if i >= len(row):
                    is_numeric = False
                    break
                try:
                    col_values.append(float(row[i]))
                except ValueError:
                    is_numeric = False
                    break
            if is_numeric and col_values:
                data[header] = col_values
        
        if not data:
            raise ValueError("No numeric columns found")
            
        return data

def correlation_matrix(data: dict, columns: Optional[list] = None) -> dict:
    if columns is None:
        cols = list(data.keys())
    else:
        cols = columns
        for c in cols:
            if c not in data:
                raise KeyError(f"Column {c} not found")
                
    matrix = {c: {} for c in cols}
    
    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if i == j:
                matrix[c1][c2] = 1.0
            elif j > i:
                try:
                    r = pearson(data[c1], data[c2])
                except ValueError:
                    r = 0.0 
                matrix[c1][c2] = r
                matrix[c2][c1] = r
                
    return matrix

def strongest_pairs(data: dict, n: int = 3) -> list:
    cols = list(data.keys())
    valid_cols = []
    for c in cols:
        values = data[c]
        if len(values) >= 2:
            mean = sum(values) / len(values)
            var = sum((v - mean) ** 2 for v in values)
            if var > 0:
                valid_cols.append(c)
                
    pairs = []
    for i in range(len(valid_cols)):
        for j in range(i + 1, len(valid_cols)):
            c1 = valid_cols[i]
            c2 = valid_cols[j]
            r = pearson(data[c1], data[c2])
            pairs.append((c1, c2, r))
            
    pairs.sort(key=lambda x: abs(x[2]), reverse=True)
    return pairs[:n]

def main(args: list):
    if len(args) != 1:
        print("Usage: python main.py <csv_file>", file=sys.stderr)
        sys.exit(1)
        
    path = args[0]
    try:
        data = load_csv(path)
    except FileNotFoundError:
        print(f"Error: File {path} not found", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    matrix = correlation_matrix(data)
    cols = list(data.keys())
    
    max_width = max(len(c) for c in cols)
    
    header = " " * (max_width + 2) + " ".join(f"{c:>{max_width}}" for c in cols)
    print(header)
    print("-" * len(header))
    
    for c1 in cols:
        row = f"{c1:>{max_width}}"
        for c2 in cols:
            r = matrix[c1][c2]
            row += f" {r:>{max_width}.2f}"
        print(row)
        
    sys.exit(0)

if __name__ == "__main__":
    main(sys.argv[1:])
