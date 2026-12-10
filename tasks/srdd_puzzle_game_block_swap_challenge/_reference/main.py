import string

VALID = set(string.ascii_uppercase + ".")


def find_matches(board):
    rows, cols = len(board), len(board[0]) if board else 0
    found = set()
    for r in range(rows):
        c = 0
        while c < cols:
            end = c
            while end + 1 < cols and board[r][end + 1] == board[r][c]:
                end += 1
            if board[r][c] != "." and end - c + 1 >= 3:
                found.update((r, k) for k in range(c, end + 1))
            c = end + 1
    for c in range(cols):
        r = 0
        while r < rows:
            end = r
            while end + 1 < rows and board[end + 1][c] == board[r][c]:
                end += 1
            if board[r][c] != "." and end - r + 1 >= 3:
                found.update((k, c) for k in range(r, end + 1))
            r = end + 1
    return found


class Game:
    def __init__(self, board, moves, target):
        if not board or not board[0] or any(len(r) != len(board[0]) for r in board):
            raise ValueError("board must be a non-empty rectangle")
        if set("".join(board)) - VALID:
            raise ValueError("invalid characters")
        if find_matches(board):
            raise ValueError("board already contains matches")
        if moves < 1 or target < 1:
            raise ValueError("moves and target must be positive")
        self._cells = [list(r) for r in board]
        self.moves_left = moves
        self.target = target
        self.score = 0
        self.cleared = 0

    def board(self):
        return ["".join(r) for r in self._cells]

    def status(self):
        if self.cleared >= self.target:
            return "won"
        if self.moves_left == 0:
            return "lost"
        return "playing"

    def swap(self, r1, c1, r2, c2):
        if self.status() != "playing":
            raise RuntimeError("game is over")
        rows, cols = len(self._cells), len(self._cells[0])
        for r, c in ((r1, c1), (r2, c2)):
            if not (0 <= r < rows and 0 <= c < cols) or self._cells[r][c] == ".":
                raise ValueError("invalid cell")
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("cells are not adjacent")
        cells = self._cells
        cells[r1][c1], cells[r2][c2] = cells[r2][c2], cells[r1][c1]
        if not find_matches(self.board()):
            cells[r1][c1], cells[r2][c2] = cells[r2][c2], cells[r1][c1]
            raise ValueError("swap does not create a match")
        removed, wave = 0, 0
        while True:
            matches = find_matches(self.board())
            if not matches:
                break
            wave += 1
            self.score += len(matches) * 10 * wave
            removed += len(matches)
            for r, c in matches:
                cells[r][c] = "."
            for c in range(cols):
                column = [cells[r][c] for r in range(rows) if cells[r][c] != "."]
                column = ["."] * (rows - len(column)) + column
                for r in range(rows):
                    cells[r][c] = column[r]
        self.cleared += removed
        self.moves_left -= 1
        return removed
