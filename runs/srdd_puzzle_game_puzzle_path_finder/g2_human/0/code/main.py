import json
import os

DIR_MAP = {'^': (-1, 0), 'v': (1, 0), '<': (0, -1), '>': (0, 1)}
ROT_MAP = {'^': '>', '>': 'v', 'v': '<', '<': '^'}
VALID_CHARS = set('#.SG')


class Puzzle:
    def __init__(self, grid: list[str]):
        if not grid:
            raise ValueError("grid is empty")
        width = len(grid[0])
        for row in grid:
            if len(row) != width:
                raise ValueError("rows have different lengths")
            for ch in row:
                if ch not in VALID_CHARS:
                    raise ValueError(f"invalid character: {ch}")
        s_count = sum(row.count('S') for row in grid)
        g_count = sum(row.count('G') for row in grid)
        if s_count != 1 or g_count != 1:
            raise ValueError("exactly one S and one G required")
        self._grid = [row[:] for row in grid]
        self._rows = len(grid)
        self._cols = width
        self._arrows: dict[tuple[int, int], str] = {}
        for r in range(self._rows):
            for c in range(self._cols):
                if grid[r][c] == 'S':
                    self._start = (r, c)
                elif grid[r][c] == 'G':
                    self._goal = (r, c)

    def place(self, row: int, col: int, direction: str) -> None:
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("out of bounds")
        if direction not in DIR_MAP:
            raise ValueError("invalid direction")
        cell = self._grid[row][col]
        if cell == '#' or cell == 'G':
            raise ValueError("cannot place on wall or goal")
        self._arrows[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self._arrows:
            raise KeyError(f"no arrow at {key}")
        new_dir = ROT_MAP[self._arrows[key]]
        self._arrows[key] = new_dir
        return new_dir

    def remove(self, row: int, col: int) -> bool:
        key = (row, col)
        if key in self._arrows:
            del self._arrows[key]
            return True
        return False

    def arrows(self) -> dict[tuple[int, int], str]:
        return dict(self._arrows)

    def run(self) -> dict:
        r, c = self._start
        path = [(r, c)]
        if (r, c) in self._arrows:
            direction = self._arrows[(r, c)]
        else:
            direction = '>'
        steps = 0
        visited = set()
        visited.add(((r, c), direction))
        while True:
            dr, dc = DIR_MAP[direction]
            nr, nc = r + dr, c + dc
            if not (0 <= nr < self._rows and 0 <= nc < self._cols):
                break
            if self._grid[nr][nc] == '#':
                break
            path.append((nr, nc))
            steps += 1
            if (nr, nc) == self._goal:
                return {"success": True, "path": path, "steps": steps}
            if (nr, nc) in self._arrows:
                direction = self._arrows[(nr, nc)]
            state = ((nr, nc), direction)
            if state in visited:
                break
            visited.add(state)
            r, c = nr, nc
        return {"success": False, "path": path, "steps": steps}

    def min_arrows(self) -> int:
        from collections import deque
        
        start_r, start_c = self._start
        goal_r, goal_c = self._goal
        
        # State: (row, col, direction, arrows_tuple)
        # arrows_tuple is a sorted tuple of ((r, c), dir) to be hashable
        # Using Dijkstra's algorithm because costs are not uniform (0 for move, 1 for place)
        # Actually, simple BFS doesn't work directly because moving costs 0 arrows, placing costs 1.
        # We want to minimize arrows.
        # Let's use a priority queue (heapq) where the priority is the number of arrows used.
        # State: (arrows_used, row, col, direction, arrows_config)
        # arrows_config: frozenset of ((r,c), dir)
        
        import heapq
        
        # Initial states
        # 1. No arrow at start, dir = '>'
        # 2. Arrow at start, dir in 4 directions
        
        initial_arrows = frozenset()
        
        pq = []
        heapq.heappush(pq, (0, start_r, start_c, '>', initial_arrows))
        
        # visited: (row, col, direction, arrows_config) -> min arrows used to reach this state
        # Actually, since we minimize arrows, if we reach the same (row, col, dir, config) with higher arrows, it's useless.
        # But config is part of the state.
        # visited set of (row, col, dir, config)
        visited = set()
        
        while pq:
            cost, r, c, direction, arrows = heapq.heappop(pq)
            
            state_key = (r, c, direction, arrows)
            if state_key in visited:
                continue
            visited.add(state_key)
            
            # Move
            dr, dc = DIR_MAP[direction]
            nr, nc = r + dr, c + dc
            
            if not (0 <= nr < self._rows and 0 <= nc < self._cols):
                continue
            if self._grid[nr][nc] == '#':
                continue
            
            if (nr, nc) == (goal_r, goal_c):
                return cost
            
            # Option 1: No arrow at (nr, nc). Continue in same direction.
            # Cost remains same.
            state_no_arrow = (nr, nc, direction, arrows)
            if state_no_arrow not in visited:
                heapq.heappush(pq, (cost, nr, nc, direction, arrows))
            
            # Option 2: Place an arrow at (nr, nc).
            # Check if arrow already exists at (nr, nc) in current config
            has_arrow = any(pos == (nr, nc) for pos, _ in arrows)
            if not has_arrow:
                for d in ['^', 'v', '<', '>']:
                    new_arrows = arrows | {((nr, nc), d)}
                    state_with_arrow = (nr, nc, d, new_arrows)
                    if state_with_arrow not in visited:
                        heapq.heappush(pq, (cost + 1, nr, nc, d, new_arrows))
        
        return -1


LEVELS: list[list[str]] = [
    [
        "S.G",
    ],
    [
        "S..G",
        "####",
    ],
    [
        "S.#.G",
        ".#.#.",
        ".#.#.",
        ".....",
    ],
]


def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if not isinstance(level, int) or level < 0 or level >= len(LEVELS):
        raise ValueError("invalid level index")
    if arrows_used < 0:
        raise ValueError("arrows_used must be non-negative")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    
    progress = load_progress(path)
    key = level
    
    if key in progress:
        existing = progress[key]
        # If new is worse or equal, do nothing
        if arrows_used > existing["arrows"]:
            return
        if arrows_used == existing["arrows"] and seconds >= existing["seconds"]:
            return
    
    progress[key] = {"arrows": arrows_used, "seconds": seconds}
    
    # Write back with string keys
    data = {str(k): v for k, v in progress.items()}
    with open(path, 'w') as f:
        json.dump(data, f)


def load_progress(path: str = "progress.json") -> dict[int, dict]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r') as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}
    result = {}
    for k, v in data.items():
        try:
            result[int(k)] = {"arrows": int(v["arrows"]), "seconds": float(v["seconds"])}
        except (KeyError, ValueError, TypeError):
            continue
    return result


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        level_idx = int(sys.argv[1])
        if 0 <= level_idx < len(LEVELS):
            p = Puzzle(LEVELS[level_idx])
            print(f"Level {level_idx}: min arrows = {p.min_arrows()}")
        else:
            print("Invalid level index")
    else:
        print("Usage: python main.py <level_index>")
