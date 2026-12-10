import json

LEVELS = [
    [
        "#######",
        "#P...E#",
        "#######",
    ],
    [
        "#######",
        "#P.B..#",
        "#.#.#.#",
        "#.#E#.#",
        "#######",
    ],
    [
        "########",
        "#P.B...#",
        "#.####.#",
        "#..B...#",
        "####.#B#",
        "#E.....#",
        "########",
    ],
]

DIRS = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}
VALID = set("#.PEB")


class Game:
    def __init__(self, level):
        if not level or any(len(r) != len(level[0]) for r in level) or len(level[0]) == 0:
            raise ValueError("level must be a non-empty rectangle")
        text = "".join(level)
        if set(text) - VALID or text.count("P") != 1 or text.count("E") != 1:
            raise ValueError("invalid level")
        self._initial = list(level)
        self.reset()

    def reset(self):
        self._cells = [list(r) for r in self._initial]
        for r, row in enumerate(self._cells):
            for c, ch in enumerate(row):
                if ch == "P":
                    self._player = (r, c)
                    self._cells[r][c] = "."
                elif ch == "E":
                    self._exit = (r, c)
        self.moves = 0

    def _inside(self, r, c):
        return 0 <= r < len(self._cells) and 0 <= c < len(self._cells[0])

    def move(self, direction):
        if direction not in DIRS:
            raise ValueError(f"invalid direction: {direction!r}")
        if self.is_won():
            return False
        dr, dc = DIRS[direction]
        r, c = self._player[0] + dr, self._player[1] + dc
        if not self._inside(r, c) or self._cells[r][c] == "#":
            return False
        if self._cells[r][c] == "B":
            br, bc = r, c
            while True:
                nr, nc = br + dr, bc + dc
                if not self._inside(nr, nc) or self._cells[nr][nc] in "#BE":
                    break
                br, bc = nr, nc
            if (br, bc) == (r, c):
                return False
            self._cells[r][c] = "."
            self._cells[br][bc] = "B"
        self._player = (r, c)
        self.moves += 1
        return True

    def player_position(self):
        return self._player

    def grid(self):
        rows = [row[:] for row in self._cells]
        pr, pc = self._player
        rows[pr][pc] = "P"
        return ["".join(r) for r in rows]

    def is_won(self):
        return self._player == self._exit


def save_progress(completed, path="progress.json"):
    if not isinstance(completed, int) or not 0 <= completed <= len(LEVELS):
        raise ValueError("completed out of range")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"completed": completed}, f)


def load_progress(path="progress.json"):
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f)["completed"]
        return value if isinstance(value, int) and 0 <= value <= len(LEVELS) else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0
