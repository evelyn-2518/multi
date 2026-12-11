"""假 run『crash』：故意留下 SyntaxError，用來驗證可執行性 = 1 分。"""
import sys


def evaluate(expr: str) -> float
    # ↑ 少了冒號：SyntaxError，連 import main 都會失敗
    return float(expr)


if __name__ == "__main__":
    print(evaluate(sys.argv[1]))
