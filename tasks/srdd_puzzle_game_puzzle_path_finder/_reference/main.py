import json
import os

LEVELS = [
    [
        "S...G",
    ],
    [
        "S..",
        "#.#",
        "#.G",
    ],
    [
        "S..#...",
        "##.#.#.",
        "...#.#.",
        ".###.#.",
        "......G",
    ],
]

DIRS = {"^": (-1, 0), "v": (1, 0), "<": (0, -1), ">": (0, 1)}
CLOCKWISE = {"^": ">", ">": "v", "v": "<", "<": "^"}
VALID = set("#.SG")


class Puzzle:
    def __init__(self, grid):
        if not grid or not grid[0] or any(len(r) != len(grid[0]) for r in grid):
            raise ValueError("grid must be a non-empty rectangle")
        text = "".join(grid)
        if set(text) - VALID or text.count("S") != 1 or text.count("G") != 1:
            raise ValueError("invalid grid")
        self._grid = list(grid)
        self._arrows = {}
        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                if ch == "S":
                    self._start = (r, c)

    def _inside(self, r, c):
        return 0 <= r < len(self._grid) and 0 <= c < len(self._grid[0])

    def place(self, row, col, direction):
        if direction not in DIRS:
            raise ValueError(f"invalid direction {direction!r}")
        if not self._inside(row, col) or self._grid[row][col] in "#G":
            raise ValueError("cannot place an arrow there")
        self._arrows[(row, col)] = direction

    def rotate(self, row, col):
        if (row, col) not in self._arrows:
            raise KeyError((row, col))
        self._arrows[(row, col)] = CLOCKWISE[self._arrows[(row, col)]]
        return self._arrows[(row, col)]

    def remove(self, row, col):
        return self._arrows.pop((row, col), None) is not None

    def arrows(self):
        return dict(self._arrows)

    def _simulate(self, arrows):
        pos = self._start
        d = arrows.get(pos, ">")
        path, seen = [pos], {(pos, d)}
        while True:
            dr, dc = DIRS[d]
            r, c = pos[0] + dr, pos[1] + dc
            if not self._inside(r, c) or self._grid[r][c] == "#":
                return False, path
            pos = (r, c)
            path.append(pos)
            if self._grid[r][c] == "G":
                return True, path
            d = arrows.get(pos, d)
            if (pos, d) in seen:
                return False, path
            seen.add((pos, d))

    def run(self):
        ok, path = self._simulate(self._arrows)
        return {"success": ok, "path": path, "steps": len(path) - 1}

    def min_arrows(self, limit=8):
        # 失敗時，任何可行的箭頭組合都必須在目前路徑上的某格放（或改）箭頭，因此逐層加深搜尋即可得到最少箭頭數
        def search(arrows, budget):
            ok, path = self._simulate(arrows)
            if ok:
                return True
            if budget == 0:
                return False
            for cell in dict.fromkeys(path):
                if self._grid[cell[0]][cell[1]] == "G" or cell in arrows:
                    continue
                for d in DIRS:
                    arrows[cell] = d
                    if search(arrows, budget - 1):
                        del arrows[cell]
                        return True
                    del arrows[cell]
            return False

        for k in range(limit + 1):
            if search({}, k):
                return k
        return -1


def record_completion(level, arrows_used, seconds, path="progress.json"):
    if not isinstance(level, int) or not 0 <= level < len(LEVELS):
        raise ValueError("invalid level")
    if arrows_used < 0 or seconds < 0:
        raise ValueError("negative value")
    data = {str(k): v for k, v in load_progress(path).items()}
    new = {"arrows": int(arrows_used), "seconds": float(seconds)}
    old = data.get(str(level))
    if old is None or (new["arrows"], new["seconds"]) < (old["arrows"], old["seconds"]):
        data[str(level)] = new
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def load_progress(path="progress.json"):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items()}
