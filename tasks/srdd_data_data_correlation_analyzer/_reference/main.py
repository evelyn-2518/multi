import csv
import math
import sys


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if len(rows) < 2:
        raise ValueError("CSV has no data rows")
    header = [h.strip() for h in rows[0]]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    if not body:
        raise ValueError("CSV has no data rows")
    data = {}
    for i, name in enumerate(header):
        values = []
        try:
            for r in body:
                values.append(float(r[i]))
        except (ValueError, IndexError):
            continue
        data[name] = values
    if not data:
        raise ValueError("no numeric columns")
    return data


def pearson(x, y):
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("need two sequences of the same length (>= 2)")
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx == 0 or syy == 0:
        raise ValueError("zero variance")
    r = sxy / math.sqrt(sxx * syy)
    return max(-1.0, min(1.0, r))


def correlation_matrix(data, columns=None):
    cols = list(data) if columns is None else list(columns)
    for c in cols:
        if c not in data:
            raise KeyError(c)
    m = {a: {} for a in cols}
    for i, a in enumerate(cols):
        m[a][a] = 1.0
        for b in cols[i + 1:]:
            r = pearson(data[a], data[b])
            m[a][b] = m[b][a] = r
    return m


def strongest_pairs(data, n=3):
    cols = [c for c in data if len(set(data[c])) > 1]
    pairs = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            pairs.append((a, b, pearson(data[a], data[b])))
    pairs.sort(key=lambda p: -abs(p[2]))
    return pairs[:n]


def interpret(r):
    if r == 0:
        return "none"
    a = abs(r)
    strength = "strong" if a >= 0.7 else "moderate" if a >= 0.3 else "weak"
    return strength + (" positive" if r > 0 else " negative")


def main(argv):
    if len(argv) != 1:
        print("usage: python main.py <csv file>", file=sys.stderr)
        return 2
    try:
        data = load_csv(argv[0])
        cols = [c for c in data if len(set(data[c])) > 1]
        m = correlation_matrix(data, cols)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print("," + ",".join(cols))
    for a in cols:
        print(a + "," + ",".join(f"{m[a][b]:.3f}" for b in cols))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
