import sys
import csv
from typing import Optional, List, Dict, Tuple

def load_csv(path: str) -> Dict[str, List[float]]:
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("Empty file")
        
        rows = list(reader)
        if not rows:
            raise ValueError("No data rows")

        data = {}
        valid_cols = []
        
        for i, h in enumerate(header):
            try:
                vals = [float(row[i]) for row in rows]
                data[h] = vals
                valid_cols.append(h)
            except (ValueError, IndexError):
                pass

        if not valid_cols:
            raise ValueError("No numeric columns")

        return {h: data[h] for h in valid_cols}

def pearson(x: List[float], y: List[float]) -> float:
    if len(x) != len(y):
        raise ValueError("Lengths must be equal")
    if len(x) < 2:
        raise ValueError("Need at least 2 points")
    
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    num = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    den_x = sum((xi - mean_x) ** 2 for xi in x)
    den_y = sum((yi - mean_y) ** 2 for yi in y)
    
    if den_x == 0 or den_y == 0:
        raise ValueError("Zero variance")
        
    den = (den_x * den_y) ** 0.5
    return num / den

def correlation_matrix(data: Dict[str, List[float]], columns: Optional[List[str]] = None) -> Dict[str, Dict[str, float]]:
    if columns is None:
        cols = list(data.keys())
    else:
        for c in columns:
            if c not in data:
                raise KeyError(c)
        cols = columns
        
    matrix = {}
    for c1 in cols:
        matrix[c1] = {}
        for c2 in cols:
            if c1 == c2:
                matrix[c1][c2] = 1.0
            else:
                matrix[c1][c2] = pearson(data[c1], data[c2])
    return matrix

def strongest_pairs(data: Dict[str, List[float]], n: int = 3) -> List[Tuple[str, str, float]]:
    cols = list(data.keys())
    valid_cols = []
    for c in cols:
        vals = data[c]
        if len(vals) < 2:
            continue
        mean = sum(vals) / len(vals)
        var = sum((v - mean) ** 2 for v in vals)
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
        
    if r > 0:
        return f"{strength} positive"
    else:
        return f"{strength} negative"

def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <csv_file>", file=sys.stderr)
        sys.exit(1)
        
    path = sys.argv[1]
    try:
        data = load_csv(path)
    except FileNotFoundError:
        print(f"Error: File not found: {path}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    cols = list(data.keys())
    matrix = correlation_matrix(data)
    
    print("\t".join([""] + cols))
    for c1 in cols:
        row = [c1]
        for c2 in cols:
            row.append(str(matrix[c1][c2]))
        print("\t".join(row))

if __name__ == "__main__":
    main()
