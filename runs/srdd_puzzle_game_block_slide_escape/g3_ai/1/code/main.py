import json

LEVELS = [
    [
        "######",
        "#P..E#",
        "######"
    ],
    [
        "######",
        "#P.B.#",
        "#...E#",
        "######"
    ],
    [
        "######",
        "#P.B.#",
        "#B...#",
        "#.B.E#",
        "######"
    ]
]

class Game:
    def __init__(self, level: list[str]):
        if not level:
            raise ValueError("Level cannot be empty")
        
        # Validate rectangular shape
        width = len(level[0])
        for row in level:
            if len(row) != width:
                raise ValueError("All rows must have the same length")
        
        valid_chars = set('#.PEB')
        p_count = 0
        e_count = 0
        for row in level:
            for char in row:
                if char not in valid_chars:
                    raise ValueError(f"Invalid character: {char}")
                if char == 'P':
                    p_count += 1
                elif char == 'E':
                    e_count += 1
        
        if p_count != 1:
            raise ValueError("Must have exactly one Player (P)")
        if e_count != 1:
            raise ValueError("Must have exactly one Exit (E)")
            
        # Store initial state (deep copy)
        self._initial_grid = [list(row) for row in level]
        # Current state
        self._grid = [row[:] for row in self._initial_grid]
        
        # Find positions
        self._player_pos = self._find_char('P')
        self._exit_pos = self._find_char('E')
        self.moves = 0
        self._won = False

    def _find_char(self, target: str) -> tuple[int, int]:
        for r, row in enumerate(self._grid):
            for c, char in enumerate(row):
                if char == target:
                    return (r, c)
        return (0, 0)

    def player_position(self) -> tuple[int, int]:
        return self._player_pos

    def grid(self) -> list[str]:
        view = [row[:] for row in self._grid]
        pr, pc = self._player_pos
        view[pr][pc] = 'P'
        return [''.join(row) for row in view]

    def move(self, direction: str) -> bool:
        if direction not in ("up", "down", "left", "right"):
            raise ValueError(f"Invalid direction: {direction}")
        
        if self._won:
            return False

        dr, dc = 0, 0
        if direction == "up":
            dr, dc = -1, 0
        elif direction == "down":
            dr, dc = 1, 0
        elif direction == "left":
            dr, dc = 0, -1
        elif direction == "right":
            dr, dc = 0, 1

        pr, pc = self._player_pos
        tr, tc = pr + dr, pc + dc

        # Check bounds
        if not (0 <= tr < len(self._grid) and 0 <= tc < len(self._grid[0])):
            return False

        target_char = self._grid[tr][tc]

        if target_char == '#':
            return False

        if target_char == '.' or target_char == 'E':
            self._player_pos = (tr, tc)
            self.moves += 1
            if self._player_pos == self._exit_pos:
                self._won = True
            return True

        if target_char == 'B':
            br, bc = tr, tc
            # Slide block
            while True:
                nbr, nbc = br + dr, bc + dc
                if not (0 <= nbr < len(self._grid) and 0 <= nbc < len(self._grid[0])):
                    break
                next_char = self._grid[nbr][nbc]
                if next_char in ('#', 'B', 'E'):
                    break
                br, bc = nbr, nbc
            
            # If block didn't move, fail
            if (br, bc) == (tr, tc):
                return False
            
            # Update grid: remove block from original, place at new
            self._grid[tr][tc] = '.'
            self._grid[br][bc] = 'B'
            # Player moves to block's original position
            self._player_pos = (tr, tc)
            self.moves += 1
            return True

        return False

    def is_won(self) -> bool:
        return self._won

    def reset(self) -> None:
        self._grid = [row[:] for row in self._initial_grid]
        self._player_pos = self._find_char('P')
        self._exit_pos = self._find_char('E')
        self.moves = 0
        self._won = False

def save_progress(completed: int, path: str = "progress.json") -> None:
    if not (0 <= completed <= len(LEVELS)):
        raise ValueError("Completed levels out of range")
    with open(path, 'w') as f:
        json.dump({"completed": completed}, f)

def load_progress(path: str = "progress.json") -> int:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            return int(data.get("completed", 0))
    except (FileNotFoundError, json.JSONDecodeError, ValueError, TypeError):
        return 0
