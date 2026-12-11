import json
import heapq

DIRS = {'^': (-1, 0), 'v': (1, 0), '<': (0, -1), '>': (0, 1)}
ROTATE = {'^': '>', '>': 'v', 'v': '<', '<': '^'}

class Puzzle:
    def __init__(self, grid: list[str]):
        if not grid:
            raise ValueError("Empty grid")
        
        rows = len(grid)
        cols = len(grid[0])
        
        for r in range(rows):
            if len(grid[r]) != cols:
                raise ValueError("Rows not equal length")
            
        valid_chars = set('#.SG')
        s_count = 0
        g_count = 0
        self._rows = rows
        self._cols = cols
        self._grid = []
        
        for r in range(rows):
            row_list = []
            for c in range(cols):
                ch = grid[r][c]
                if ch not in valid_chars:
                    raise ValueError(f"Invalid character: {ch}")
                if ch == 'S':
                    s_count += 1
                    self._start = (r, c)
                elif ch == 'G':
                    g_count += 1
                    self._goal = (r, c)
                row_list.append(ch)
            self._grid.append(row_list)
            
        if s_count != 1 or g_count != 1:
            raise ValueError("Must have exactly one S and one G")
            
        self._arrows = {}

    def place(self, row: int, col: int, direction: str) -> None:
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("Out of bounds")
        if self._grid[row][col] in ('#', 'G'):
            raise ValueError("Cannot place on wall or goal")
        if direction not in DIRS:
            raise ValueError("Invalid direction")
        self._arrows[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self._arrows:
            raise KeyError("No arrow at this position")
        new_dir = ROTATE[self._arrows[key]]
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
        initial_dir = self._arrows.get((r, c), '>')
        cur_r, cur_c = r, c
        cur_dir = initial_dir
        path = [(cur_r, cur_c)]
        visited = set()
        visited.add((cur_r, cur_c, cur_dir))
        steps = 0
        
        max_steps = self._rows * self._cols * 4
        
        while steps < max_steps:
            dr, dc = DIRS[cur_dir]
            nr, nc = cur_r + dr, cur_c + dc
            
            if not (0 <= nr < self._rows and 0 <= nc < self._cols) or self._grid[nr][nc] == '#':
                break
                
            steps += 1
            cur_r, cur_c = nr, nc
            path.append((cur_r, cur_c))
            
            if self._grid[cur_r][cur_c] == 'G':
                return {"success": True, "path": path, "steps": steps}
            
            if (cur_r, cur_c) in self._arrows:
                cur_dir = self._arrows[(cur_r, cur_c)]
                
            state = (cur_r, cur_c, cur_dir)
            if state in visited:
                break
            visited.add(state)
            
        return {"success": False, "path": path, "steps": steps}

    def min_arrows(self) -> int:
        rows, cols = self._rows, self._cols
        start = self._start
        goal = self._goal
        grid = self._grid
        
        start_r, start_c = start
        goal_r, goal_c = goal
        
        # State: (cost, r, c, dir, arrows_tuple)
        # arrows_tuple is a sorted tuple of (r, c, dir)
        
        heap = []
        # Option 1: No arrow at start
        heapq.heappush(heap, (0, start_r, start_c, '>', ()))
        
        # Option 2: Arrow at start
        for d in DIRS:
            arrow_tuple = ((start_r, start_c, d),)
            heapq.heappush(heap, (1, start_r, start_c, d, arrow_tuple))
            
        visited = set()
        
        while heap:
            cost, r, c, d, arr_tuple = heapq.heappop(heap)
            
            if (r, c) == (goal_r, goal_c):
                return cost
                
            state_key = (r, c, d, arr_tuple)
            if state_key in visited:
                continue
            visited.add(state_key)
            
            dr, dc = DIRS[d]
            nr, nc = r + dr, c + dc
            
            if not (0 <= nr < rows and 0 <= nc < cols) or grid[nr][nc] == '#':
                continue
            
            if (nr, nc) == (goal_r, goal_c):
                heapq.heappush(heap, (cost, nr, nc, d, arr_tuple))
                continue
            
            next_dir = d
            has_arrow = False
            for (ar, ac, ad) in arr_tuple:
                if ar == nr and ac == nc:
                    next_dir = ad
                    has_arrow = True
                    break
            
            if has_arrow:
                state1 = (nr, nc, next_dir, arr_tuple)
                if state1 not in visited:
                    heapq.heappush(heap, (cost, nr, nc, next_dir, arr_tuple))
            else:
                state1 = (nr, nc, d, arr_tuple)
                if state1 not in visited:
                    heapq.heappush(heap, (cost, nr, nc, d, arr_tuple))
                
                for new_d in DIRS:
                    new_arr = arr_tuple + ((nr, nc, new_d),)
                    new_arr_sorted = tuple(sorted(new_arr))
                    state2 = (nr, nc, new_d, new_arr_sorted)
                    if state2 not in visited:
                        heapq.heappush(heap, (cost + 1, nr, nc, new_d, new_arr_sorted))
                        
        return -1

LEVELS = [
    # Level 1: Straight line right
    [
        "S.G"
    ],
    # Level 2: Simple L-shape (requires 1 arrow)
    [
        "S..",
        "..G"
    ],
    # Level 3: Maze requiring turns (requires 2 arrows)
    [
        "S.#G",
        "####",
        "S...G" # Wait, this is invalid grid structure (S appears twice). 
        # Let's use a valid 3rd level.
    ]
]

# Correcting LEVELS to be valid and solvable
LEVELS = [
    # Level 1: Straight line right (0 arrows)
    [
        "S.G"
    ],
    # Level 2: Simple L-shape (1 arrow)
    [
        "S..",
        "..G"
    ],
    # Level 3: Maze requiring 2 turns (2 arrows)
    [
        "S..G",
        "####",
        "...."
    ]
]

def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if level < 0 or level >= len(LEVELS):
        raise ValueError("Invalid level index")
    if arrows_used < 0:
        raise ValueError("Arrows used cannot be negative")
    if seconds < 0:
        raise ValueError("Seconds cannot be negative")
    
    progress = load_progress(path)
    current = progress.get(level)
    
    if current is None:
        progress[level] = {"arrows": arrows_used, "seconds": seconds}
    else:
        if arrows_used < current["arrows"] or (arrows_used == current["arrows"] and seconds < current["seconds"]):
            progress[level] = {"arrows": arrows_used, "seconds": seconds}
    
    with open(path, 'w') as f:
        json.dump(progress, f)

def load_progress(path: str = "progress.json") -> dict[int, dict]:
    try:
        with open(path, 'r') as f:
            data = json.load(f)
        return {int(k): v for k, v in data.items()}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

if __name__ == "__main__":
    for i, level in enumerate(LEVELS):
        p = Puzzle(level)
        result = p.run()
        min_a = p.min_arrows()
        print(f"Level {i}: Success={result['success']}, Min Arrows={min_a}")
