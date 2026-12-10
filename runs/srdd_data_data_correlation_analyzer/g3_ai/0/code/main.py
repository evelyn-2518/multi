import sys
import os
from data_loader import load_csv, correlation_matrix

def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <csv_file>", file=sys.stderr)
        return 1

    csv_path = sys.argv[1]
    
    if not os.path.exists(csv_path):
        print(f"Error: File '{csv_path}' does not exist.", file=sys.stderr)
        return 1

    try:
        data = load_csv(csv_path)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1

    try:
        matrix = correlation_matrix(data)
    except Exception as e:
        print(f"Error calculating correlation matrix: {e}", file=sys.stderr)
        return 1

    columns = list(data.keys())
    
    # Print header
    header = [""] + columns
    # Calculate max width for alignment
    widths = [max(len(str(h)), 10) for h in header]
    
    print("\t".join(f"{str(h):<{w}}" for h, w in zip(header, widths)))
    
    for col in columns:
        row_values = [str(col)] + [f"{matrix[col][c]:.4f}" for c in columns]
        print("\t".join(f"{val:<{w}}" for val, w in zip(row_values, widths)))

    return 0

if __name__ == "__main__":
    sys.exit(main())
