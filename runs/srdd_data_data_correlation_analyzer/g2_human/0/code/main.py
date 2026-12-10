import csv
import sys
import math
from typing import Optional


def load_csv(path: str) -> dict[str, list[float]]:
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("No data rows in CSV")
        
        rows = list(reader)
        if not rows:
            raise ValueError("No data rows in CSV")

        num_cols = len(header)
        valid_cols = []
        for i in range(num_cols):
            is_numeric = True
            for row in rows:
                if i >= len(row) or row[i].strip() == "":
                    is_numeric = False
                    break
                try:
                    float(row[i])
                except ValueError:
                    is_numeric = False
                    break
            if is_numeric:
                valid_cols.append(i)

        if not valid_cols:
            raise ValueError("No numeric columns found")

        data = {}
        for i in valid_cols:
            col_name = header[i]
            values = []
            for row in rows:
                values.append(float(row[i]))
            data[col_name] = values

        return data


def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y):
        raise ValueError("Lists must have the same length")
    if len(x) < 2:
        raise ValueError("Lists must have at least 2 elements")
    
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    sum_xy = 0.0
    sum_x2 = 0.0
    sum_y2 = 0.0
    
    for i in range(n):
        dx = x[i] - mean_x
        dy = y[i] - mean_y
        sum_xy += dx * dy
        sum_x2 += dx * dx
        sum_y2 += dy * dy
        
    if sum_x2 == 0 or sum_y2 == 0:
        raise ValueError("Variance is zero")
        
    r = sum_xy / math.sqrt(sum_x2 * sum_y2)
    
    # Clamp to [-1, 1] to handle floating point precision errors
    if r > 1.0:
        r = 1.0
    elif r < -1.0:
        r = -1.0
        
    return r


def correlation_matrix(data: dict[str, list[float]], columns: Optional[list[str]] = None) -> dict[str, dict[str, float]]:
    if columns is None:
        cols = list(data.keys())
    else:
        for col in columns:
            if col not in data:
                raise KeyError(col)
        cols = columns
        
    matrix = {col: {} for col in cols}
    
    for i, col1 in enumerate(cols):
        for j, col2 in enumerate(cols):
            if i == j:
                matrix[col1][col2] = 1.0
            elif i < j:
                r = pearson(data[col1], data[col2])
                matrix[col1][col2] = r
                matrix[col2][col1] = r
            else:
                matrix[col1][col2] = matrix[col2][col1]
                
    return matrix


def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]:
    cols = list(data.keys())
    
    # Filter out columns with zero variance
    valid_cols = []
    for col in cols:
        values = data[col]
        if len(values) < 2:
            continue
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values)
        if variance > 0:
            valid_cols.append(col)
            
    pairs = []
    for i in range(len(valid_cols)):
        for j in range(i + 1, len(valid_cols)):
            col1 = valid_cols[i]
            col2 = valid_cols[j]
            try:
                r = pearson(data[col1], data[col2])
                pairs.append((col1, col2, r))
            except ValueError:
                continue
                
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
        print("Usage: python main.py <csv_file>", file=sys.stderr)
        sys.exit(1)
        
    path = sys.argv[1]
    
    try:
        data = load_csv(path)
    except FileNotFoundError:
        print(f"Error: File '{path}' not found", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    try:
        matrix = correlation_matrix(data)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    cols = list(data.keys())
    
    # Print header
    header = "Variable\t" + "\t".join(f"{c:>10}" for c in cols)
    print(header)
    print("-" * len(header))
    
    # Print rows
    for col in cols:
        row_values = [f"{matrix[col][c]:>10.4f}" for c in cols]
        print(f"{col}\t" + "\t".join(row_values))
        
    sys.exit(0)


if __name__ == "__main__":
    main()
