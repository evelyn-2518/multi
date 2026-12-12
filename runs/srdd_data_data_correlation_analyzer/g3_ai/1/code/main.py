import csv
import sys
import math
from typing import Optional

def load_csv(path: str) -> dict[str, list[float]]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                raise ValueError("File is empty")
            
            rows = list(reader)
            if not rows:
                raise ValueError("No data rows")
            
            num_cols = len(header)
            cols = [[] for _ in range(num_cols)]
            valid = [True] * num_cols
            
            for row in rows:
                if len(row) != num_cols:
                    continue
                for i in range(num_cols):
                    if valid[i]:
                        try:
                            cols[i].append(float(row[i]))
                        except ValueError:
                            valid[i] = False
                            cols[i] = []
            
            data = {}
            for i in range(num_cols):
                if valid[i]:
                    data[header[i]] = cols[i]
            
            if not data:
                raise ValueError("No numeric columns")
            
            return data
    except FileNotFoundError:
        raise

def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y):
        raise ValueError("Lengths must match")
    if len(x) < 2:
        raise ValueError("At least 2 points required")
        
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    num = 0.0
    den_x = 0.0
    den_y = 0.0
    
    for i in range(n):
        dx = x[i] - mean_x
        dy = y[i] - mean_y
        num += dx * dy
        den_x += dx * dx
        den_y += dy * dy
        
    if den_x == 0 or den_y == 0:
        raise ValueError("Variance is zero")
        
    return num / math.sqrt(den_x * den_y)

def correlation_matrix(data: dict[str, list[float]], columns: Optional[list[str]] = None) -> dict[str, dict[str, float]]:
    if columns is None:
        cols = list(data.keys())
    else:
        cols = columns
        for c in cols:
            if c not in data:
                raise KeyError(c)
                
    matrix = {c: {c2: 0.0 for c2 in cols} for c in cols}
    
    for i, c1 in enumerate(cols):
        matrix[c1][c1] = 1.0
        for j, c2 in enumerate(cols):
            if j > i:
                r = pearson(data[c1], data[c2])
                matrix[c1][c2] = r
                matrix[c2][c1] = r
                
    return matrix

def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]:
    cols = list(data.keys())
    valid_cols = []
    for c in cols:
        vals = data[c]
        if len(vals) < 2:
            continue
        mean = sum(vals) / len(vals)
        var = sum((v - mean)**2 for v in vals)
        if var > 0:
            valid_cols.append(c)
            
    pairs = []
    for i in range(len(valid_cols)):
        for j in range(i + 1, len(valid_cols)):
            c1 = valid_cols[i]
            c2 = valid_cols[j]
            try:
                r = pearson(data[c1], data[c2])
                pairs.append((c1, c2, r))
            except ValueError:
                pass
                
    pairs.sort(key=lambda p: abs(p[2]), reverse=True)
    return pairs[:n]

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

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python main.py <csv_file>", file=sys.stderr)
        sys.exit(1)
        
    try:
        data = load_csv(sys.argv[1])
        matrix = correlation_matrix(data)
        cols = list(data.keys())
        
        print(",".join(cols))
        
        for c1 in cols:
            row = [c1]
            for c2 in cols:
                row.append(str(matrix[c1][c2]))
            print(",".join(row))
            
    except FileNotFoundError:
        print(f"File not found: {sys.argv[1]}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
