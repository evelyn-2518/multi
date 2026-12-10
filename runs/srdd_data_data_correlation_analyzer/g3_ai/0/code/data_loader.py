import csv
from stats import pearson

def load_csv(path: str) -> dict[str, list[float]]:
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        try:
            headers = next(reader)
        except StopIteration:
            raise ValueError("File is empty")
        
        rows = list(reader)
        if not rows:
            raise ValueError("No data rows")
        
        result = {}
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
                result[header] = col_values
                
        if not result:
            raise ValueError("No numeric columns found")
            
        return result

def correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]:
    if columns is None:
        cols = list(data.keys())
    else:
        cols = columns
        for c in cols:
            if c not in data:
                raise KeyError(c)
                
    matrix = {}
    for c1 in cols:
        matrix[c1] = {}
        for c2 in cols:
            if c1 == c2:
                matrix[c1][c2] = 1.0
            else:
                matrix[c1][c2] = pearson(data[c1], data[c2])
    return matrix

def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]:
    cols = list(data.keys())
    # Filter out columns with zero variance
    valid_cols = []
    for c in cols:
        try:
            # Check variance by trying to calculate pearson with itself? No, pearson raises for zero variance.
            # Better: check if all elements are same.
            vals = data[c]
            if len(vals) < 2:
                continue
            if all(v == vals[0] for v in vals):
                continue
            valid_cols.append(c)
        except:
            continue
            
    pairs = []
    for i in range(len(valid_cols)):
        for j in range(i + 1, len(valid_cols)):
            c1 = valid_cols[i]
            c2 = valid_cols[j]
            r = pearson(data[c1], data[c2])
            pairs.append((c1, c2, r))
            
    pairs.sort(key=lambda x: abs(x[2]), reverse=True)
    return pairs[:n]
