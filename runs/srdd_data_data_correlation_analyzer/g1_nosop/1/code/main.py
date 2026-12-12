import csv
import sys
import math

def load_csv(path: str) -> dict[str, list[float]]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if header is None:
                raise ValueError("Empty file")
            
            data = {col: [] for col in header}
            is_valid = {col: True for col in header}
            has_rows = False
            
            for row in reader:
                has_rows = True
                for i, val in enumerate(row):
                    if i < len(header):
                        col = header[i]
                        try:
                            data[col].append(float(val))
                        except ValueError:
                            is_valid[col] = False
            
            if not has_rows:
                raise ValueError("No data rows")
            
            result = {}
            for col in header:
                if is_valid[col] and data[col]:
                    result[col] = data[col]
            
            if not result:
                raise ValueError("No numeric columns")
                
            return result
    except FileNotFoundError:
        raise

def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y):
        raise ValueError("Lengths must be equal")
    if len(x) < 2:
        raise ValueError("At least 2 data points required")
    
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    var_x = sum((xi - mean_x) ** 2 for xi in x)
    var_y = sum((yi - mean_y) ** 2 for yi in y)
    
    if var_x == 0 or var_y == 0:
        raise ValueError("Variance is zero")
    
    cov_xy = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    
    r = cov_xy / math.sqrt(var_x * var_y)
    return max(-1.0, min(1.0, r))

def correlation_matrix(data: dict[str, list[float]], columns=None) -> dict[str, dict[str, float]]:
    if columns is None:
        cols = list(data.keys())
    else:
        cols = columns
        for c in cols:
            if c not in data:
                raise KeyError(c)
    
    matrix = {c: {} for c in cols}
    
    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if i == j:
                matrix[c1][c2] = 1.0
            elif i < j:
                try:
                    r = pearson(data[c1], data[c2])
                except ValueError:
                    r = 0.0
                matrix[c1][c2] = r
            else:
                matrix[c1][c2] = matrix[c2][c1]
                
    return matrix

def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]:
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
        direction = " positive"
    else:
        direction = " negative"
        
    return strength + direction

def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <csv file>", file=sys.stderr)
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
        
    try:
        matrix = correlation_matrix(data)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    cols = list(data.keys())
    
    print("\t" + "\t".join(cols))
    
    for c1 in cols:
        row_vals = [f"{matrix[c1][c2]:.4f}" for c2 in cols]
        print(f"{c1}\t" + "\t".join(row_vals))

if __name__ == "__main__":
    main()
