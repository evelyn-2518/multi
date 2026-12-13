import json

LEVELS = [
    [
        "###",
        "PE#",
        "###"
    ],
    [
        "#####",
        "#P.B#",
        "#..E#",
        "#####"
    ],
    [
        "######",
        "#P.BE#",
        "#.B..#",
        "######"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level cannot be empty")
        if not all(isinstance(row, str) for row in level):
            raise ValueError("Level must be a list of strings")
        
        width = len(level[0])
        for row in level:
            if len(row) != width:
                raise ValueError("Rows must have equal length")
            for ch in row:
                if ch not in '#.PEB':
                    raise ValueError(f"Invalid character: {ch}")
        
        p_count = sum(row.count('P') for row in level)
        e_count = sum(row.count('E') for row in level)
        
        if p_count != 1:
            raise ValueError("Must have exactly one player 'P'")
        if e_count != 1:
            raise ValueError("Must have exactly one exit 'E'")
        
        self._initial_grid = [row for row in level]
        self._grid = []
        self._player = None
        for r, row in enumerate(level):
            new_row = []
            for c, ch in enumerate(row):
                if ch == 'P':
                    self._player = (r, c)
                    new_row.append('.')
                else:
                    new_row.append(ch)
            self._grid.append(new_row)
            
        self._moves = 0
        self._won = False

    @property
    def moves(self):
        return self._moves

    def player_position(self) -> tuple[int, int]:
        return self._player

    def grid(self) -> list[str]:
        display_grid = []
        for r in range(len(self._grid)):
            row_chars = []
            for c in range(len(self._grid[0])):
                if (r, c) == self._player:
                    row_chars.append('P')
                else:
                    row_chars.append(self._grid[r][c])
            display_grid.append(''.join(row_chars))
        return display_grid

    def is_won(self) -> bool:
        return self._won

    def reset(self) -> None:
        init_level = self._initial_grid
        self._grid = []
        self._player = None
        for r, row in enumerate(init_level):
            new_row = []
            for c, ch in enumerate(row):
                if ch == 'P':
                    self._player = (r, c)
                    new_row.append('.')
                else:
                    new_row.append(ch)
            self._grid.append(new_row)
        self._moves = 0
        self._won = False

    def move(self, direction: str) -> bool:
        valid_dirs = {"up", "down", "left", "right"}
        if direction not in valid_dirs:
            raise ValueError(f"Invalid direction: {direction}")
        
        if self._won:
            return False
            
        dr, dc = {
            "up": (-1, 0),
            "down": (1, 0),
            "left": (0, -1),
            "right": (0, 1)
        }[direction]
        
        pr, pc = self._player
        tr, tc = pr + dr, pc + dc
        
        if tr < 0 or tr >= len(self._grid) or tc < 0 or tc >= len(self._grid[0]):
            return False
            
        target_char = self._grid[tr][tc]
        
        if target_char == '#':
            return False
        elif target_char == '.' or target_char == 'E':
            self._player = (tr, tc)
            self._moves += 1
            if target_char == 'E':
                self._won = True
            return True
        elif target_char == 'B':
            br, bc = tr, tc
            while True:
                nbr, nbc = br + dr, bc + dc
                if nbr < 0 or nbr >= len(self._grid) or nbc < 0 or nbc >= len(self._grid[0]):
                    break
                nch = self._grid[nbr][nbc]
                if nch == '#' or nch == 'B' or nch == 'E':
                    break
                br, bc = nbr, nbc
            
            if (br, bc) == (tr, tc):
                return False
                
            self._grid[tr][tc] = '.'
            self._grid[br][bc] = 'B'
            
            self._player = (tr, tc)
            self._moves += 1
            
            return True
        else:
            return False

def save_progress(completed: int, path: str = "progress.json") -> None:
    if not 0 <= completed <= len(LEVELS):
        raise ValueError("Completed count out of range")
    with open(path, 'w') as f:
        json.dump(completed, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return 0

if __name__ == "__main__":
    pass
