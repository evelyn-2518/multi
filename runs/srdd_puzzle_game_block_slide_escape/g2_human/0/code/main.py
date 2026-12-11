import json

LEVELS = [
    [
        "####",
        "#PE#",
        "####"
    ],
    [
        "#####",
        "#P..#",
        "#.B.#",
        "#..E#",
        "#####"
    ],
    [
        "######",
        "#P.B.#",
        "#.B..#",
        "#..B.#",
        "#B..E#",
        "######"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level is empty")
        
        width = len(level[0])
        for row in level:
            if len(row) != width:
                raise ValueError("Rows have different lengths")
        
        self._original_level = [row for row in level]
        self._grid = [[ch for ch in row] for row in level]
        
        self._player = None
        self._exit = None
        valid_chars = set("#.PEB")
        
        for r in range(len(level)):
            for c in range(width):
                ch = self._grid[r][c]
                if ch not in valid_chars:
                    raise ValueError(f"Invalid character: {ch}")
                if ch == 'P':
                    if self._player is not None:
                        raise ValueError("Multiple players")
                    self._player = (r, c)
                    self._grid[r][c] = '.'
                elif ch == 'E':
                    if self._exit is not None:
                        raise ValueError("Multiple exits")
                    self._exit = (r, c)
        
        if self._player is None:
            raise ValueError("No player")
        if self._exit is None:
            raise ValueError("No exit")
        
        self._moves = 0
        self._won = False

    @property
    def moves(self) -> int:
        return self._moves

    def player_position(self) -> tuple[int, int]:
        return self._player

    def is_won(self) -> bool:
        return self._won

    def grid(self) -> list[str]:
        grid_copy = [row[:] for row in self._grid]
        pr, pc = self._player
        grid_copy[pr][pc] = 'P'
        return [''.join(row) for row in grid_copy]

    def move(self, direction: str) -> bool:
        if direction not in ["up", "down", "left", "right"]:
            raise ValueError("Invalid direction")
        
        if self._won:
            return False
            
        r, c = self._player
        dr, dc = {
            "up": (-1, 0),
            "down": (1, 0),
            "left": (0, -1),
            "right": (0, 1)
        }[direction]
        
        tr, tc = r + dr, c + dc
        
        if tr < 0 or tr >= len(self._grid) or tc < 0 or tc >= len(self._grid[0]):
            return False
            
        target_char = self._grid[tr][tc]
        
        if target_char == '#':
            return False
            
        if target_char == '.' or target_char == 'E':
            self._player = (tr, tc)
            self._moves += 1
            if self._player == self._exit:
                self._won = True
            return True
            
        if target_char == 'B':
            br, bc = tr, tc
            while True:
                nbr, nbc = br + dr, bc + dc
                if nbr < 0 or nbr >= len(self._grid) or nbc < 0 or nbc >= len(self._grid[0]):
                    break
                nchar = self._grid[nbr][nbc]
                if nchar == '#' or nchar == 'B' or nchar == 'E':
                    break
                br, bc = nbr, nbc
            
            if br == tr and bc == tc:
                return False
            
            self._grid[tr][tc] = '.'
            self._grid[br][bc] = 'B'
            self._player = (tr, tc)
            self._moves += 1
            
            if self._player == self._exit:
                self._won = True
                
            return True
            
        return False

    def reset(self) -> None:
        self.__init__(self._original_level)

def save_progress(completed: int, path: str = "progress.json") -> None:
    if completed < 0 or completed > len(LEVELS):
        raise ValueError("Completed out of range")
    with open(path, 'w') as f:
        json.dump({"completed": completed}, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return 0
        if "completed" not in data:
            return 0
        val = data["completed"]
        if not isinstance(val, int) or isinstance(val, bool):
            return 0
        return val
    except (FileNotFoundError, json.JSONDecodeError, TypeError, ValueError, AttributeError):
        return 0

if __name__ == "__main__":
    pass
