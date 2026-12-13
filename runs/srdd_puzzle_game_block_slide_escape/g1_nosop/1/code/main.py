import json

LEVELS = [
    [
        "#####",
        "#P.E#",
        "#####"
    ],
    [
        "######",
        "#P.BE#",
        "######"
    ],
    [
        "#######",
        "#P..B.#",
        "#.B.B.#",
        "#.B.BE#",
        "#######"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level is empty")
        if any(len(row) != len(level[0]) for row in level):
            raise ValueError("Rows are not equal length")
        for row in level:
            for c in row:
                if c not in "#.PEB":
                    raise ValueError("Invalid character in level")
        
        p_count = sum(row.count('P') for row in level)
        e_count = sum(row.count('E') for row in level)
        if p_count != 1 or e_count != 1:
            raise ValueError("Must have exactly one P and one E")
            
        self.rows = len(level)
        self.cols = len(level[0])
        self.init_grid = [list(row) for row in level]
        self.grid_data = [row[:] for row in self.init_grid]
        self.moves = 0
        self.won = False
        
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid_data[r][c] == 'P':
                    self.pr, self.pc = r, c
                if self.grid_data[r][c] == 'E':
                    self.er, self.ec = r, c

    def _in_bounds(self, r, c):
        return 0 <= r < self.rows and 0 <= c < self.cols

    def move(self, direction: str) -> bool:
        if direction not in ("up", "down", "left", "right"):
            raise ValueError("Invalid direction")
        if self.won:
            return False

        dr, dc = 0, 0
        if direction == "up": dr, dc = -1, 0
        elif direction == "down": dr, dc = 1, 0
        elif direction == "left": dr, dc = 0, -1
        elif direction == "right": dr, dc = 0, 1

        tr, tc = self.pr + dr, self.pc + dc

        if not self._in_bounds(tr, tc):
            return False

        target = self.grid_data[tr][tc]

        if target == '#':
            return False

        if target in ('.', 'E'):
            self.grid_data[self.pr][self.pc] = '.'
            self.pr, self.pc = tr, tc
            self.grid_data[tr][tc] = 'P'
            self.moves += 1
            if (tr, tc) == (self.er, self.ec):
                self.won = True
            return True

        if target == 'B':
            br, bc = tr, tc
            while True:
                nr, nc = br + dr, bc + dc
                if not self._in_bounds(nr, nc):
                    break
                cell = self.grid_data[nr][nc]
                if cell in ('#', 'B', 'E'):
                    break
                br, bc = nr, nc
            
            if br == tr and bc == tc:
                return False
            
            self.grid_data[self.pr][self.pc] = '.'
            self.grid_data[tr][tc] = 'P'
            self.pr, self.pc = tr, tc
            self.grid_data[br][bc] = 'B'
            
            self.moves += 1
            if (self.pr, self.pc) == (self.er, self.ec):
                self.won = True
            return True

        return False

    def player_position(self) -> tuple[int, int]:
        return (self.pr, self.pc)

    def grid(self) -> list[str]:
        result = []
        for r in range(self.rows):
            row_str = ""
            for c in range(self.cols):
                if (r, c) == (self.pr, self.pc):
                    row_str += "P"
                else:
                    row_str += self.grid_data[r][c]
            result.append(row_str)
        return result

    def is_won(self) -> bool:
        return self.won

    def reset(self) -> None:
        self.grid_data = [row[:] for row in self.init_grid]
        self.moves = 0
        self.won = False
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid_data[r][c] == 'P':
                    self.pr, self.pc = r, c

def save_progress(completed: int, path: str = "progress.json") -> None:
    if completed < 0 or completed > len(LEVELS):
        raise ValueError("Completed out of range")
    with open(path, 'w') as f:
        json.dump({"completed": completed}, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
        return data.get("completed", 0)
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return 0

if __name__ == "__main__":
    pass
