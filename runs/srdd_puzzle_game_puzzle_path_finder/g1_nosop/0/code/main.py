import json
import os
import heapq

DIRS = ['^', '>', 'v', '<']
DIR_MAP = {
    '^': (-1, 0),
    '>': (0, 1),
    'v': (1, 0),
    '<': (0, -1)
}

class Puzzle:
    def __init__(self, grid: list[str]):
        if not grid:
            raise ValueError("Grid is empty")
        
        self.width = len(grid[0])
        self.height = len(grid)
        
        for row in grid:
            if len(row) != self.width:
                raise ValueError("Rows must be equal length")
            for c in row:
                if c not in ['#', '.', 'S', 'G']:
                    raise ValueError(f"Invalid character: {c}")

        start_count = sum(row.count('S') for row in grid)
        goal_count = sum(row.count('G') for row in grid)
        if start_count != 1 or goal_count != 1:
            raise ValueError("Must have exactly one S and one G")

        self.start = None
        self.goal = None
        for r in range(self.height):
            for c in range(self.width):
                if grid[r][c] == 'S':
                    self.start = (r, c)
                elif grid[r][c] == 'G':
                    self.goal = (r, c)

        self.arrows_dict = {}

    def _is_valid_pos(self, r, c):
        return 0 <= r < self.height and 0 <= c < self.width

    def place(self, row: int, col: int, direction: str) -> None:
        if not self._is_valid_pos(row, col):
            raise ValueError("Out of bounds")
        if self.grid[row][col] in ['#', 'G']:
            raise ValueError("Cannot place on wall or goal")
        if direction not in DIRS:
            raise ValueError("Invalid direction")
        self.arrows_dict[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self.arrows_dict:
            raise KeyError("No arrow at this position")
        current = self.arrows_dict[key]
        idx = DIRS.index(current)
        new_dir = DIRS[(idx + 1) % 4]
        self.arrows_dict[key] = new_dir
        return new_dir

    def remove(self, row: int, col: int) -> bool:
        key = (row, col)
        if key in self.arrows_dict:
            del self.arrows_dict[key]
            return True
        return False

    def arrows(self) -> dict[tuple[int, int], str]:
        return self.arrows_dict.copy()

    def run(self) -> dict:
        r, c = self.start
        path = [(r, c)]
        steps = 0
        
        if (r, c) in self.arrows_dict:
            d = self.arrows_dict[(r, c)]
        else:
            d = '>'

        visited_states = set()
        visited_states.add((r, c, d))

        while True:
            dr, dc = DIR_MAP[d]
            nr, nc = r + dr, c + dc

            if not self._is_valid_pos(nr, nc):
                return {"success": False, "path": path, "steps": steps}
            if self.grid[nr][nc] == '#':
                return {"success": False, "path": path, "steps": steps}

            path.append((nr, nc))
            steps += 1
            r, c = nr, nc

            if (r, c) == self.goal:
                return {"success": True, "path": path, "steps": steps}

            if (r, c) in self.arrows_dict:
                d = self.arrows_dict[(r, c)]

            if (r, c, d) in visited_states:
                return {"success": False, "path": path, "steps": steps}
            visited_states.add((r, c, d))

    def min_arrows(self) -> int:
        # BFS over states (r, c, d)
        # State: (row, col, direction)
        # Cost: number of arrows used.
        
        # Start state: (start_r, start_c, '>'. If we place arrow on start, it costs 1.
        
        # Let's use Dijkstra or BFS with cost.
        # State: (r, c, d)
        # Actions:
        # 1. Move forward (cost 0)
        # 2. Place arrow at current cell (cost 1). If current cell has no arrow, we can place one.
        #    Wait, the rule is "Enter a cell with arrow -> direction changes".
        #    So placing an arrow at (r,c) only affects *future* visits or *current* if we are at start?
        #    "If start has arrow, initial direction changes".
        #    So if we are at (r,c) and we decide to place an arrow there, it doesn't change our *current* direction 
        #    unless we are at start?
        #    No, "Enter a cell with arrow". If we are *on* the cell, we don't "enter" it again immediately.
        #    However, for the *start* cell, it says "If start has arrow, initial direction changes".
        #    So placing an arrow on start *does* change initial direction.
        #    Placing an arrow on other cells changes direction when *entering* that cell.
        
        # Let's model the search space.
        # State: (r, c, d)
        # We start at (sr, sc).
        # Possible initial directions:
        #   - '>' (cost 0 arrows)
        #   - '^', 'v', '<' (cost 1 arrow placed at start)
        
        # Transitions:
        # From (r, c, d):
        #   Next cell (nr, nc) = (r + dr, c + dc).
        #   If (nr, nc) is wall or out of bounds -> dead end.
        #   If (nr, nc) is goal -> success. Cost is current cost.
        #   If (nr, nc) is valid:
        #       New direction nd.
        #       Option 1: No arrow at (nr, nc). nd = d. Cost unchanged.
        #       Option 2: Place arrow at (nr, nc). 
        #           If (nr, nc) is start? No, we left start.
        #           So we place an arrow at (nr, nc). This costs 1.
        #           The direction becomes the arrow's direction.
        #           So we can choose nd to be any of the 4 directions?
        #           Yes, we can place an arrow pointing any way.
        #           So from (nr, nc), we can transition to any of the 4 directions with cost +1.
        #           BUT, we can also choose to *not* place an arrow, so nd = d with cost +0.
        
        # Wait, can we place an arrow on a cell we are *already* on?
        # The problem says "place arrow on empty or start".
        # In the simulation, we move *into* a cell.
        # So we can place an arrow on the cell we are moving *into*.
        
        # What about placing an arrow on the *current* cell?
        # If we are at (r,c) with direction d, and we haven't placed an arrow there yet,
        # can we place one now?
        # The rules say "Enter a cell... direction changes".
        # If we are *already* there, placing an arrow doesn't trigger "enter".
        # Exception: Start. "If start has arrow, initial direction changes".
        # So for start, we can effectively choose initial direction by placing an arrow (cost 1).
        # For other cells, we can only influence direction by placing an arrow *before* entering,
        # which effectively means when we arrive, we can choose to have an arrow there (cost 1)
        # or not (cost 0).
        
        # So the logic holds:
        # Start:
        #   State (sr, sc, '>'), cost 0
        #   State (sr, sc, '^'), cost 1
        #   State (sr, sc, 'v'), cost 1
        #   State (sr, sc, '<'), cost 1
        
        # Transition from (r, c, d) with cost C:
        #   nr, nc = r+dr, c+dc
        #   If invalid/wall: ignore
        #   If goal: return C
        #   If valid:
        #       # Option 1: No arrow at (nr, nc).
        #       #   New state: (nr, nc, d), cost C
        #       # Option 2: Arrow at (nr, nc).
        #       #   We can place arrow pointing any direction.
        #       #   New state: (nr, nc, nd), cost C + 1 for each nd in DIRS.
        
        # Wait, is it possible that placing an arrow on (nr, nc) is redundant if we already have one?
        # In this search, we are building the set of arrows.
        # The state (nr, nc, nd) implies that at (nr, nc), the direction is nd.
        # This is achieved by either:
        # 1. No arrow, and we entered with d, so nd=d. (Cost 0 added)
        # 2. Arrow placed, pointing nd. (Cost 1 added)
        
        # We need to track the minimum cost to reach each state (r, c, d).
        
        start_r, start_c = self.start
        # Initial states
        heap = []
        # No arrow at start: direction '>'
        heapq.heappush(heap, (0, start_r, start_c, '>'))
        # Arrow at start: direction '^', 'v', '<'
        for d in ['^', 'v', '<']:
            heapq.heappush(heap, (1, start_r, start_c, d))
            
        # dist[r][c][d] = min arrows
        # Use a dict or 3D array.
        # Since grid is small, dict is fine.
        dist = {}
        for item in heap:
            c, r, col, d = item
            key = (r, col, d)
            if key not in dist:
                dist[key] = c

        while heap:
            cost, r, c, d = heapq.heappop(heap)
            if (r, c, d) not in dist or dist[(r, c, d)] < cost:
                continue
                
            if (r, c) == self.goal:
                return cost

            dr, dc = DIR_MAP[d]
            nr, nc = r + dr, c + dc
            
            if not self._is_valid_pos(nr, nc):
                continue
            if self.grid[nr][nc] == '#':
                continue

            # Option 1: No arrow at (nr, nc)
            # Direction remains d
            new_state = (nr, nc, d)
            new_cost = cost
            if new_state not in dist or dist[new_state] > new_cost:
                dist[new_state] = new_cost
                heapq.heappush(heap, (new_cost, nr, nc, d))
                
            # Option 2: Place arrow at (nr, nc)
            # We can place arrow pointing any direction
            for nd in DIRS:
                new_state2 = (nr, nc, nd)
                new_cost2 = cost + 1
                if new_state2 not in dist or dist[new_state2] > new_cost2:
                    dist[new_state2] = new_cost2
                    heapq.heappush(heap, (new_cost2, nr, nc, nd))
                    
        return -1

LEVELS = [
    # Level 1: Simple straight path
    [
        "S.G",
    ],
    # Level 2: Turn required
    [
        "S.#",
        ".G.",
    ],
    # Level 3: More complex
    [
        "S..#.",
        "#####",
        ".G..#",
    ]
]

def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if level < 0 or level >= len(LEVELS):
        raise ValueError("Invalid level index")
    if arrows_used < 0 or seconds < 0:
        raise ValueError("Arrows and seconds must be non-negative")
        
    progress = load_progress(path)
    
    if level in progress:
        current = progress[level]
        # Compare: fewer arrows is better. If same arrows, fewer seconds is better.
        if arrows_used < current['arrows'] or (arrows_used == current['arrows'] and seconds < current['seconds']):
            progress[level] = {'arrows': arrows_used, 'seconds': seconds}
    else:
        progress[level] = {'arrows': arrows_used, 'seconds': seconds}
        
    with open(path, 'w') as f:
        json.dump({str(k): v for k, v in progress.items()}, f)

def load_progress(path: str = "progress.json") -> dict[int, dict]:
    if not os.path.exists(path):
        return {}
    with open(path, 'r') as f:
        data = json.load(f)
    return {int(k): v for k, v in data.items()}

if __name__ == "__main__":
    pass
