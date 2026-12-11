"""假 run『partial』：只實作一半功能，用來驗證可執行性 = 2 或 3 分。

能 import、基本四則運算與除以零／不合法算式的例外都對，
但**不支援括號與一元負號**，所以 dev_calc 的驗收測試會有一部分失敗。
"""
import sys

_OPS = {"+": lambda a, b: a + b, "-": lambda a, b: a - b,
        "*": lambda a, b: a * b, "/": lambda a, b: a / b}


def _tokenize(expr):
    tokens, i = [], 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch in "+-*/":
            tokens.append(ch)
            i += 1
        elif ch.isdigit() or ch == ".":
            j = i
            while j < len(expr) and (expr[j].isdigit() or expr[j] == "."):
                j += 1
            tokens.append(float(expr[i:j]))
            i = j
        else:
            raise ValueError(f"未知字元：{ch!r}")  # 括號會走到這裡
    return tokens


def evaluate(expr: str) -> float:
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError("算式不可為空")
    t = _tokenize(expr)
    if not t or not isinstance(t[0], float) or len(t) % 2 == 0:
        raise ValueError("算式不合法")
    # 先乘除
    i = 1
    while i < len(t):
        if t[i] in ("*", "/"):
            if t[i] == "/" and t[i + 1] == 0:
                raise ZeroDivisionError("除以零")
            t[i - 1:i + 2] = [_OPS[t[i]](t[i - 1], t[i + 1])]
        else:
            i += 2
    v = t[0]
    for i in range(1, len(t), 2):
        v = _OPS[t[i]](v, t[i + 1])
    return float(v)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        print(evaluate(argv[0]))
        return 0
    except (ValueError, ZeroDivisionError, IndexError) as e:
        print(f"錯誤：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
