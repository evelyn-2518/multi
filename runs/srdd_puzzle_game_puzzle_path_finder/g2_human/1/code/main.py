import json
import os

DIRECTIONS = {'^': (-1, 0), 'v': (1, 0), '<': (0, -1), '>': (0, 1)}
ROTATION = {'^': '>', '>': 'v', 'v': '<', '<': '^'}
VALID_CHARS = set('#.SG^v<>')

class Puzzle:
    def __init__(self, grid: list[str]):
        if not grid:
            raise ValueError("Grid is empty")
        
        rows = len(grid)
        cols = len(grid[0])
        
        if any(len(row) != cols for row in grid):
            raise ValueError("Grid rows have different lengths")
            
        s_count = 0
        g_count = 0
        start = None
        goal = None
        
        for r in range(rows):
            for c in range(cols):
                char = grid[r][c]
                if char not in VALID_CHARS:
                    raise ValueError(f"Invalid character: {char}")
                if char == 'S':
                    s_count += 1
                    start = (r, c)
                elif char == 'G':
                    g_count += 1
                    goal = (r, c)
                    
        if s_count != 1 or g_count != 1:
            raise ValueError("Must have exactly one S and one G")
            
        self._grid = [row for row in grid]
        self._rows = rows
        self._cols = cols
        self._start = start
        self._goal = goal
        self._arrows = {}

    def place(self, row: int, col: int, direction: str) -> None:
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("Out of bounds")
        if direction not in DIRECTIONS:
            raise ValueError("Invalid direction")
        
        cell = self._grid[row][col]
        if cell == '#' or cell == 'G':
            raise ValueError("Cannot place on wall or goal")
            
        self._arrows[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self._arrows:
            raise KeyError("No arrow at this position")
            
        current = self._arrows[key]
        new_dir = ROTATION[current]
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
        pos = self._start
        # Initial direction: arrow at start or '>'
        dir_char = self._arrows.get(self._start, '>')
        
        path = [pos]
        steps = 0
        visited = set()
        
        while True:
            dr, dc = DIRECTIONS[dir_char]
            next_pos = (pos[0] + dr, pos[1] + dc)
            
            # Check bounds
            if not (0 <= next_pos[0] < self._rows and 0 <= next_pos[1] < self._cols):
                return {"success": False, "path": path, "steps": steps}
                
            # Check wall
            if self._grid[next_pos[0]][next_pos[1]] == '#':
                return {"success": False, "path": path, "steps": steps}
                
            # Check loop: (pos, dir) visited
            # Note: The rule says "If the character passes through the same cell with the same direction for the second time"
            # This implies the state is (cell, direction_entering).
            # We are entering next_pos with dir_char.
            state = (next_pos, dir_char)
            if state in visited:
                return {"success": False, "path": path, "steps": steps}
            visited.add(state)
            
            # Move
            pos = next_pos
            path.append(pos)
            steps += 1
            
            # Check goal
            if pos == self._goal:
                return {"success": True, "path": path, "steps": steps}
                
            # Update direction if arrow exists
            if pos in self._arrows:
                dir_char = self._arrows[pos]

    def min_arrows(self) -> int:
        # State: (row, col, direction, arrows_tuple)
        # arrows_tuple is a sorted tuple of (row, col, dir) for all placed arrows.
        # Since we want min arrows, we can use BFS where cost is number of arrows.
        # However, standard BFS explores states. Here, placing an arrow changes the state space.
        # A more efficient approach for small grids:
        # We can model this as a shortest path problem in a graph where nodes are (pos, dir) and edges represent moves.
        # But arrows are persistent.
        
        # Given the constraints of "standard library" and potentially small levels, 
        # and the difficulty of persistent state in BFS without exponential blowup,
        # we can use a heuristic search or simply iterate over possible arrow counts?
        # No, let's use BFS on (pos, dir, frozenset_of_arrows).
        # For very small grids (e.g., 5x5), this might be feasible if the solution is short.
        # However, a better interpretation for "min arrows" in such puzzles often implies
        # that we can place arrows to guide the path. 
        
        # Alternative: Dijkstra-like search where state is (pos, dir) and we track the set of arrows used?
        # Actually, if we place an arrow, it stays. 
        # Let's try a BFS where the state is (pos, dir, arrows_config).
        # To keep it simple and robust for small levels:
        
        from collections import deque
        
        start_state = (self._start, '>', frozenset())
        # dist[state] = min arrows used to reach this state
        # But state includes arrows_config.
        
        # Optimization: If we reach (pos, dir) with a superset of arrows that was visited before with a subset,
        # the superset is worse. But managing this is complex.
        
        # Let's stick to BFS on (pos, dir, arrows_tuple).
        # If the grid is too large, this will timeout, but LEVELS are likely small.
        
        q = deque()
        q.append(start_state)
        visited = {start_state}
        min_arrows_found = float('inf')
        
        while q:
            pos, dir_char, arrows_set = q.popleft()
            current_arrows_count = len(arrows_set)
            
            if pos == self._goal:
                min_arrows_found = min(min_arrows_found, current_arrows_count)
                continue
                
            # 1. Move forward
            dr, dc = DIRECTIONS[dir_char]
            next_pos = (pos[0] + dr, pos[1] + dc)
            
            if 0 <= next_pos[0] < self._rows and 0 <= next_pos[1] < self._cols:
                cell_char = self._grid[next_pos[0]][next_pos[1]]
                if cell_char != '#':
                    # Determine next direction
                    # If there is an arrow in arrows_set at next_pos, use it.
                    # Otherwise, direction remains dir_char (unless we place one? No, move first).
                    next_dir = dir_char
                    for (r, c, d) in arrows_set:
                        if (r, c) == next_pos:
                            next_dir = d
                            break
                    
                    next_state = (next_pos, next_dir, arrows_set)
                    if next_state not in visited:
                        visited.add(next_state)
                        q.append(next_state)
            
            # 2. Place an arrow at current position (if not already there and valid)
            # We can only place an arrow if we are at a cell where it's allowed.
            # Allowed: not wall, not goal.
            if self._grid[pos[0]][pos[1]] not in ['#', 'G']:
                # Check if we already have an arrow at pos in arrows_set
                has_arrow_at_pos = any((r, c) == pos for (r, c, d) in arrows_set)
                
                if not has_arrow_at_pos:
                    for new_dir in DIRECTIONS:
                        new_arrow = (pos[0], pos[1], new_dir)
                        # Create new frozenset
                        new_arrows_set = frozenset(list(arrows_set) + [new_arrow])
                        
                        # If we place an arrow, the direction for *future* moves from this cell changes.
                        # But the *current* move decision was already made?
                        # The rule says: "When entering a cell with an arrow, direction changes."
                        # If we place an arrow *at* the current cell, does it affect the *next* move?
                        # Yes, because we are still at the current cell. The next move will use the new direction.
                        # So, we can consider a state where we are at `pos`, and we decide to place an arrow.
                        # This effectively changes the direction for the next step.
                        
                        # State after placing: (pos, new_dir, new_arrows_set)
                        # Note: We don't move, we just change the state's direction and arrow set.
                        # This is a 0-cost move in terms of steps, but +1 cost in arrows.
                        # Since we are doing BFS on (pos, dir, arrows), and we want min arrows,
                        # we should treat "place arrow" as a transition.
                        
                        next_state = (pos, new_dir, new_arrows_set)
                        if next_state not in visited:
                            visited.add(next_state)
                            q.append(next_state)
        
        if min_arrows_found == float('inf'):
            return -1
        return min_arrows_found

LEVELS = [
    [
        "S.G"
    ],
    [
        "S.#G",
        ".#.."
    ],
    [
        "S..#G",
        ".##..",
        "....."
    ]
]

def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if level < 0 or level >= len(LEVELS):
        raise ValueError("Invalid level index")
    if arrows_used < 0 or seconds < 0:
        raise ValueError("Negative value")
        
    progress = load_progress(path)
    
    existing = progress.get(level)
    
    if existing is None:
        progress[level] = {"arrows": arrows_used, "seconds": seconds}
    else:
        # Compare
        if arrows_used < existing["arrows"] or (arrows_used == existing["arrows"] and seconds < existing["seconds"]):
            progress[level] = {"arrows": arrows_used, "seconds": seconds}
            
    # Save
    # Convert keys to strings for JSON
    json_data = {str(k): v for k, v in progress.items()}
    with open(path, 'w') as f:
        json.dump(json_data, f)

def load_progress(path: str = "progress.json") -> dict[int, dict]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r') as f:
            data = json.load(f)
        # Convert keys back to int
        return {int(k): v for k, v in data.items()}
    except (json.JSONDecodeError, ValueError, TypeError):
        return {}

if __name__ == "__main__":
    print("Puzzle Path Finder initialized.")
