import json
import sys

LEVELS = [
    [
        "####",
        "#PE#",
        "####"
    ],
    [
        "#####",
        "#PBE#",
        "#####"
    ],
    [
        "######",
        "#P.BE#",
        "#.B.#",
        "######"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level is empty")
        
        width = len(level[0])
        if any(len(row) != width for row in level):
            raise ValueError("Rows have different lengths")
            
        valid_chars = set("PEB.#")
        p_count = 0
        e_count = 0
        self._init_grid = []
        
        for row in level:
            new_row = []
            for ch in row:
                if ch not in valid_chars:
                    raise ValueError(f"Invalid character: {ch}")
                if ch == 'P':
                    p_count += 1
                elif ch == 'E':
                    e_count += 1
                new_row.append(ch)
            self._init_grid.append(new_row)
            
        if p_count != 1 or e_count != 1:
            raise ValueError("Must have exactly one P and one E")
            
        self._reset_state()

    def _reset_state(self):
        self._grid = [row[:] for row in self._init_grid]
        self._moves = 0
        self._won = False
        
        for r in range(len(self._grid)):
            for c in range(len(self._grid[0])):
                if self._grid[r][c] == 'P':
                    self._player_pos = (r, c)
                    break
            else:
                continue
            break

    def move(self, direction: str) -> bool:
        if direction not in ["up", "down", "left", "right"]:
            raise ValueError("Invalid direction")
            
        if self._won:
            return False
            
        dr, dc = {
            "up": (-1, 0),
            "down": (1, 0),
            "left": (0, -1),
            "right": (0, 1)
        }[direction]
        
        r, c = self._player_pos
        nr, nc = r + dr, c + dc
        
        if not (0 <= nr < len(self._grid) and 0 <= nc < len(self._grid[0])):
            return False
            
        target = self._grid[nr][nc]
        
        if target == '#':
            return False
        elif target == '.' or target == 'E':
            self._grid[r][c] = '.'
            self._grid[nr][nc] = 'P'
            self._player_pos = (nr, nc)
            self._moves += 1
            if target == 'E':
                self._won = True
            return True
        elif target == 'B':
            br, bc = nr, nc
            while True:
                nbr, nbc = br + dr, bc + dc
                if not (0 <= nbr < len(self._grid) and 0 <= nbc < len(self._grid[0])):
                    break
                cell = self._grid[nbr][nbc]
                if cell in ['#', 'B', 'E']:
                    break
                br, bc = nbr, nbc
                
            if br == nr and bc == nc:
                return False
            else:
                # 1. Player moves to (nr, nc)
                # 2. Block moves from (nr, nc) to (br, bc)
                # 3. Cell (r, c) becomes '.'
                # 4. Cell (br, bc) becomes 'B'
                # 5. Cell (nr, nc) becomes 'P'
                
                self._grid[r][c] = '.'
                self._grid[nr][nc] = 'P'
                self._grid[br][bc] = 'B'
                
                self._player_pos = (nr, nc)
                self._moves += 1
                return True
        else:
            return False

    def player_position(self) -> tuple[int, int]:
        return self._player_pos

    def grid(self) -> list[str]:
        return [''.join(row) for row in self._grid]

    @property
    def moves(self) -> int:
        return self._moves

    def is_won(self) -> bool:
        return self._won

    def reset(self) -> None:
        self._reset_state()

def save_progress(completed: int, path: str = "progress.json") -> None:
    if not (0 <= completed <= len(LEVELS)):
        raise ValueError("Completed count out of range")
    with open(path, 'w') as f:
        json.dump({"completed": completed}, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            return int(data.get("completed", 0))
    except (FileNotFoundError, json.JSONDecodeError, TypeError, ValueError):
        return 0

if __name__ == "__main__":
    pass
