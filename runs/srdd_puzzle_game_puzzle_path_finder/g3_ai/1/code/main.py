import json
import os
import heapq
from collections import deque

class Puzzle:
    def __init__(self, grid: list[str]):
        if not grid:
            raise ValueError("Grid cannot be empty")
        
        width = len(grid[0])
        s_count = 0
        g_count = 0
        self.grid = []
        
        for row in grid:
            if len(row) != width:
                raise ValueError("Grid rows must be equal length")
            new_row = []
            for ch in row:
                if ch not in ['.', '#', 'S', 'G']:
                    raise ValueError(f"Invalid character: {ch}")
                if ch == 'S':
                    s_count += 1
                elif ch == 'G':
                    g_count += 1
                new_row.append(ch)
            self.grid.append(new_row)
            
        if s_count != 1 or g_count != 1:
            raise ValueError("Must have exactly one S and one G")
            
        self.rows = len(self.grid)
        self.cols = width
        
        self.start = None
        self.goal = None
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c] == 'S':
                    self.start = (r, c)
                elif self.grid[r][c] == 'G':
                    self.goal = (r, c)
                    
        self._arrows = {}

    def place(self, row: int, col: int, direction: str) -> None:
        if direction not in ['^', 'v', '<', '>']:
            raise ValueError("Invalid direction")
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            raise ValueError("Out of bounds")
        if self.grid[row][col] in ['#', 'G']:
            raise ValueError("Cannot place arrow on wall or goal")
        self._arrows[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self._arrows:
            raise KeyError("No arrow at position")
        
        rot_map = {'^': '>', '>': 'v', 'v': '<', '<': '^'}
        new_dir = rot_map[self._arrows[key]]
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
        r, c = self.start
        path = [(r, c)]
        
        # Initial direction
        if (r, c) in self._arrows:
            direction = self._arrows[(r, c)]
        else:
            direction = '>'
            
        visited_states = set()
        visited_states.add(((r, c), direction))
        
        steps = 0
        deltas = {
            '^': (-1, 0),
            'v': (1, 0),
            '<': (0, -1),
            '>': (0, 1)
        }
        
        while True:
            dr, dc = deltas[direction]
            nr, nc = r + dr, c + dc
            
            # Check bounds
            if nr < 0 or nr >= self.rows or nc < 0 or nc >= self.cols:
                return {"success": False, "path": path, "steps": steps}
                
            # Check wall
            if self.grid[nr][nc] == '#':
                return {"success": False, "path": path, "steps": steps}
                
            # Check goal
            if (nr, nc) == self.goal:
                path.append((nr, nc))
                steps += 1
                return {"success": True, "path": path, "steps": steps}
                
            # Determine new direction
            if (nr, nc) in self._arrows:
                new_direction = self._arrows[(nr, nc)]
            else:
                new_direction = direction
                
            # Check loop
            state = ((nr, nc), new_direction)
            if state in visited_states:
                return {"success": False, "path": path, "steps": steps}
                
            visited_states.add(state)
            path.append((nr, nc))
            steps += 1
            
            r, c = nr, nc
            direction = new_direction

    def min_arrows(self) -> int:
        # BFS/Dijkstra over (pos, dir, config)
        # config is a frozenset of (cell, dir) tuples
        # To optimize, we can use a dictionary to store the minimum cost seen for a specific (pos, dir, config)
        # However, since config can grow, we just use a set of visited states to avoid re-processing.
        # Because we use Dijkstra (priority queue by cost), the first time we pop a state is the optimal cost for that state.
        
        start_pos = self.start
        # Initial state: at start, default dir '>', no arrows
        # Note: If we place an arrow at start, it changes the initial direction.
        # The problem says: "Initial direction is > unless start has arrow".
        # So if we place an arrow at start, the initial direction becomes that arrow.
        # This means the "place arrow at start" action should be considered at the very beginning, 
        # or as part of the state expansion from the start node.
        
        # Let's refine the state: (pos, dir, config)
        # Start state: (start, '>', frozenset())
        # But wait, if we place an arrow at start, the direction changes.
        # So from (start, '>', empty_config), we can:
        # 1. Move right (if possible)
        # 2. Place arrow '^' at start -> new state (start, '^', {(start, '^')})? 
        #    No, placing an arrow at start changes the direction *immediately* for the first move.
        #    So the state after placing arrow at start is effectively "at start, direction is arrow_dir".
        #    But we are still at start.
        #    So we can generate states:
        #    - (start, '>', empty_config)
        #    - (start, d, {(start, d)}) for d in ['^', 'v', '<', '>']
        
        # Let's initialize the heap with all possible "initial configurations" at the start.
        # Actually, it's simpler to just start with (start, '>', frozenset()) and allow placing arrows 
        # at the current position as an action that changes the direction for the *next* move?
        # No, the rule is: "Entering a cell with an arrow changes direction to that arrow".
        # Since we start at S, we don't "enter" it in the first step. 
        # But the rule says: "If start has arrow, initial direction is that arrow".
        # So placing an arrow at S is equivalent to changing the initial direction.
        
        # Let's handle it by adding the "place at start" options to the initial queue.
        
        deltas = {
            '^': (-1, 0),
            'v': (1, 0),
            '<': (0, -1),
            '>': (0, 1)
        }
        
        visited = set()
        heap = []
        
        # Initial state: no arrows, direction >
        heapq.heappush(heap, (0, self.start, '>', frozenset()))
        
        # Initial states with arrow at start
        # Placing an arrow at start costs 1 arrow.
        for d in ['^', 'v', '<', '>']:
            config = frozenset({(self.start, d)})
            heapq.heappush(heap, (1, self.start, d, config))
            
        while heap:
            cost, pos, dir, config = heapq.heappop(heap)
            
            key = (pos, dir, config)
            if key in visited:
                continue
            visited.add(key)
            
            r, c = pos
            dr, dc = deltas[dir]
            nr, nc = r + dr, c + dc
            
            # Check bounds
            if nr < 0 or nr >= self.rows or nc < 0 or nc >= self.cols:
                continue
                
            # Check wall
            if self.grid[nr][nc] == '#':
                continue
                
            # Check goal
            if (nr, nc) == self.goal:
                return cost
                
            # Determine new direction based on existing config at npos
            new_dir = dir
            for cell, d in config:
                if cell == (nr, nc):
                    new_dir = d
                    break
            
            # The state we move to is (npos, new_dir, config)
            # We don't add a new arrow *during* the move.
            # We add arrows *at* the cell we are currently at (pos) or the cell we are entering (npos)?
            
            # The decision to place an arrow is made at a cell.
            # When we are at `pos`, we can place an arrow at `pos`.
            # This arrow will affect future entries to `pos`.
            # It does NOT affect the current move to `npos` (unless `pos` is `npos`? No, we move to a different cell).
            # So, from state (pos, dir, config), we can transition to:
            # 1. (npos, new_dir, config) -- No new arrow placed at pos.
            # 2. (npos, new_dir, config_with_arrow_at_pos) -- Place arrow at pos.
            
            # Also, can we place an arrow at `npos`?
            # The problem says "place arrow". It doesn't restrict placement to only the current cell.
            # However, logically, if we are searching for a path, we can place arrows anywhere.
            # But to keep the search space manageable, we usually assume we place arrows at cells we visit.
            # If we place an arrow at `npos`, it affects the direction *upon entering* `npos`.
            # So if we place arrow `d` at `npos`, the `new_dir` becomes `d`.
            # This is a valid transition.
            
            # So, from (pos, dir, config):
            # Option A: Move to npos without placing arrow at npos.
            #   Next state: (npos, new_dir, config)
            # Option B: Move to npos and place arrow at npos (if npos is S or .).
            #   For each direction d:
            #   new_config = config with (npos, d) added/replaced.
            #   Next state: (npos, d, new_config)
            
            # What about placing arrow at `pos`?
            # If we place an arrow at `pos`, it doesn't change the move to `npos`.
            # So the next state is (npos, new_dir, config_with_arrow_at_pos).
            # This is also a valid transition.
            
            # So we have 3 types of transitions:
            # 1. No new arrow: (npos, new_dir, config)
            # 2. New arrow at npos: (npos, d, config | {(npos, d)}) for d in dirs
            # 3. New arrow at pos: (npos, new_dir, config | {(pos, d)}) for d in dirs
            
            # Note: If pos == npos? Impossible, we move to adjacent cell.
            
            # Let's generate these states.
            
            # 1. No new arrow
            heapq.heappush(heap, (cost, (nr, nc), new_dir, config))
            
            # 2. Place arrow at npos
            if self.grid[nr][nc] in ['.', 'S']:
                for d in ['^', 'v', '<', '>']:
                    # Remove existing arrow at npos if any
                    new_config = frozenset(
                        (cell, dd) for cell, dd in config if cell != (nr, nc)
                    ) | {((nr, nc), d)}
                    heapq.heappush(heap, (cost + 1, (nr, nc), d, new_config))
            
            # 3. Place arrow at pos
            if self.grid[r][c] in ['.', 'S']:
                for d in ['^', 'v', '<', '>']:
                    # Remove existing arrow at pos if any
                    new_config = frozenset(
                        (cell, dd) for cell, dd in config if cell != (r, c)
                    ) | {((r, c), d)}
                    heapq.heappush(heap, (cost + 1, (nr, nc), new_dir, new_config))
                    
        return -1

LEVELS = [
    [
        "S.G"
    ],
    [
        "S..",
        "###",
        "..G"
    ],
    [
        "S..#.",
        ".###.",
        ".#G#.",
        ".#.#.",
        "....."
    ]
]

def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if level < 0 or level >= len(LEVELS):
        raise ValueError("Invalid level index")
    if arrows_used < 0 or seconds < 0:
        raise ValueError("Arrows and seconds must be non-negative")
        
    progress = load_progress(path)
    
    if level in progress:
        existing = progress[level]
        # Keep best: fewer arrows, or same arrows and fewer seconds
        if arrows_used < existing["arrows"] or (arrows_used == existing["arrows"] and seconds < existing["seconds"]):
            progress[level] = {"arrows": arrows_used, "seconds": seconds}
    else:
        progress[level] = {"arrows": arrows_used, "seconds": seconds}
        
    # Convert keys to strings for JSON
    json_progress = {str(k): v for k, v in progress.items()}
    
    with open(path, 'w') as f:
        json.dump(json_progress, f)

def load_progress(path: str = "progress.json") -> dict[int, dict]:
    if not os.path.exists(path):
        return {}
        
    try:
        with open(path, 'r') as f:
            data = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}
        
    result = {}
    for k, v in data.items():
        result[int(k)] = v
    return result

if __name__ == "__main__":
    pass
