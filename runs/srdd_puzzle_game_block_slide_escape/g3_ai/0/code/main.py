import json
import copy

LEVELS = [
    [
        "#####",
        "#P..#",
        "#...#",
        "#..E#",
        "#####"
    ],
    [
        "#####",
        "#...#",
        "#PB.#",
        "#..E#",
        "#####"
    ],
    [
        "#####",
        "#.B.#",
        "#P.B#",
        "#...#",
        "#..E#"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level cannot be empty")
        if not all(isinstance(row, str) for row in level):
            raise ValueError("Level rows must be strings")
        
        width = len(level[0])
        if width == 0:
            raise ValueError("Level rows cannot be empty")
            
        for row in level:
            if len(row) != width:
                raise ValueError("All rows must have the same length")
            for ch in row:
                if ch not in '#.PEB':
                    raise ValueError(f"Invalid character: {ch}")
            
        p_count = 0
        e_count = 0
        for row in level:
            p_count += row.count('P')
            e_count += row.count('E')
            
        if p_count != 1:
            raise ValueError("Exactly one 'P' required")
        if e_count != 1:
            raise ValueError("Exactly one 'E' required")
            
        self._initial_grid = [row for row in level]
        self._grid = [row for row in level]
        self._moves = 0
        self._won = False
        self._player_pos = None
        self._exit_pos = None
        
        for r in range(len(self._grid)):
            for c in range(len(self._grid[r])):
                if self._grid[r][c] == 'P':
                    self._player_pos = (r, c)
                elif self._grid[r][c] == 'E':
                    self._exit_pos = (r, c)

    def player_position(self) -> tuple[int, int]:
        return self._player_pos

    def grid(self) -> list[str]:
        return [row for row in self._grid]

    @property
    def moves(self) -> int:
        return self._moves

    def is_won(self) -> bool:
        return self._won

    def reset(self) -> None:
        self._grid = [row for row in self._initial_grid]
        self._moves = 0
        self._won = False
        for r in range(len(self._grid)):
            for c in range(len(self._grid[r])):
                if self._grid[r][c] == 'P':
                    self._player_pos = (r, c)
                elif self._grid[r][c] == 'E':
                    self._exit_pos = (r, c)

    def move(self, direction: str) -> bool:
        if direction not in ["up", "down", "left", "right"]:
            raise ValueError("Invalid direction")
            
        if self._won:
            return False
            
        r, c = self._player_pos
        dr, dc = 0, 0
        if direction == "up":
            dr, dc = -1, 0
        elif direction == "down":
            dr, dc = 1, 0
        elif direction == "left":
            dr, dc = 0, -1
        elif direction == "right":
            dr, dc = 0, 1
            
        nr, nc = r + dr, c + dc
        
        if nr < 0 or nr >= len(self._grid) or nc < 0 or nc >= len(self._grid[nr]):
            return False
            
        target_char = self._grid[nr][nc]
        
        if target_char == '#':
            return False
            
        if target_char == '.' or target_char == 'E':
            self._grid[r] = self._grid[r][:c] + '.' + self._grid[r][c+1:]
            self._grid[nr] = self._grid[nr][:nc] + 'P' + self._grid[nr][nc+1:]
            self._player_pos = (nr, nc)
            self._moves += 1
            if self._player_pos == self._exit_pos:
                self._won = True
            return True
            
        if target_char == 'B':
            br, bc = nr, nc
            final_br, final_bc = br, bc
            while True:
                nbr, nbc = final_br + dr, final_bc + dc
                if nbr < 0 or nbr >= len(self._grid) or nbc < 0 or nbc >= len(self._grid[nbr]):
                    break
                cell = self._grid[nbr][nbc]
                if cell == '#' or cell == 'B' or cell == 'E':
                    break
                final_br, final_bc = nbr, nbc
                
            if final_br == br and final_bc == bc:
                return False
                
            self._grid[br] = self._grid[br][:bc] + '.' + self._grid[br][bc+1:]
            self._grid[final_br] = self._grid[final_br][:final_bc] + 'B' + self._grid[final_br][final_bc+1:]
            
            self._grid[r] = self._grid[r][:c] + '.' + self._grid[r][c+1:]
            self._grid[nr] = self._grid[nr][:nc] + 'P' + self._grid[nr][nc+1:]
            self._player_pos = (nr, nc)
            self._moves += 1
            if self._player_pos == self._exit_pos:
                self._won = True
            return True
            
        return False

def save_progress(completed: int, path: str = "progress.json") -> None:
    if not (0 <= completed <= len(LEVELS)):
        raise ValueError("Completed count out of range")
    with open(path, 'w') as f:
        json.dump({"completed": completed}, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            if "completed" in data and isinstance(data["completed"], int):
                return data["completed"]
    except (FileNotFoundError, json.JSONDecodeError, TypeError, KeyError):
        pass
    return 0
