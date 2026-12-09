"""參考解答：遞迴下降解析四則運算。"""
import sys


def _tokenize(expr):
    tokens, i = [], 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch in "+-*/()":
            tokens.append(ch)
            i += 1
        elif ch.isdigit() or ch == ".":
            j = i
            while j < len(expr) and (expr[j].isdigit() or expr[j] == "."):
                j += 1
            try:
                tokens.append(float(expr[i:j]))
            except ValueError:
                raise ValueError(f"不合法的數字：{expr[i:j]}")
            i = j
        else:
            raise ValueError(f"未知字元：{ch!r}")
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.t, self.i = tokens, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expr(self):
        v = self.term()
        while self.peek() in ("+", "-"):
            v = v + self.term() if self.take() == "+" else v - self.term()
        return v

    def term(self):
        v = self.unary()
        while self.peek() in ("*", "/"):
            op = self.take()
            r = self.unary()
            if op == "*":
                v *= r
            else:
                if r == 0:
                    raise ZeroDivisionError("除以零")
                v /= r
        return v

    def unary(self):
        if self.peek() == "-":
            self.take()
            return -self.unary()
        if self.peek() == "+":
            self.take()
            return self.unary()
        return self.atom()

    def atom(self):
        tok = self.take()
        if isinstance(tok, float):
            return tok
        if tok == "(":
            v = self.expr()
            if self.take() != ")":
                raise ValueError("括號不成對")
            return v
        raise ValueError("算式不合法")


def evaluate(expr: str) -> float:
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError("算式不可為空")
    p = _Parser(_tokenize(expr))
    v = p.expr()
    if p.peek() is not None:
        raise ValueError("算式不合法")
    return float(v)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print('用法：python main.py "<expr>"', file=sys.stderr)
        return 2
    try:
        print(evaluate(argv[0]))
        return 0
    except (ValueError, ZeroDivisionError) as e:
        print(f"錯誤：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
