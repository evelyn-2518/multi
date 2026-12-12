import json
import os
import heapq

class Puzzle:
    def __init__(self, grid: list[str]):
        self._grid = [row for row in grid]
        if not self._grid:
            raise ValueError("grid is empty")
        width = len(self._grid[0])
        for row in self._grid:
            if len(row) != width:
                raise ValueError("rows not equal length")
            for ch in row:
                if ch not in '#.SG':
                    raise ValueError("invalid char")
        s_count = sum(row.count('S') for row in self._grid)
        g_count = sum(row.count('G') for row in self._grid)
        if s_count != 1 or g_count != 1:
            raise ValueError("S and G must each appear exactly once")
        self._arrows = {}
        for r in range(len(self._grid)):
            for c in range(width):
                if self._grid[r][c] == 'S':
                    self._start = (r, c)
                if self._grid[r][c] == 'G':
                    self._goal = (r, c)

    def _is_valid_coord(self, r, c):
        return 0 <= r < len(self._grid) and 0 <= c < len(self._grid[r])

    def place(self, row: int, col: int, direction: str) -> None:
        if not self._is_valid_coord(row, col):
            raise ValueError("out of bounds")
        if self._grid[row][col] in '#G':
            raise ValueError("cannot place on wall or goal")
        if direction not in '^v<>':
            raise ValueError("invalid direction")
        self._arrows[(row, col)] = direction

    def rotate(self, row: int, col: int) -> str:
        key = (row, col)
        if key not in self._arrows:
            raise KeyError("no arrow at position")
        order = ['^', '>', 'v', '<']
        cur = self._arrows[key]
        new_dir = order[(order.index(cur) + 1) % 4]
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
        direction = self._arrows.get((r, c), '>')
        steps = 0
        visited = set()
        while True:
            visited.add((r, c, direction))
            dr, dc = {'^': (-1, 0), 'v': (1, 0), '<': (0, -1), '>': (0, 1)}[direction]
            nr, nc = r + dr, c + dc
            if not self._is_valid_coord(nr, nc) or self._grid[nr][nc] == '#':
                return {"success": False, "path": path, "steps": steps}
            
            r, c = nr, nc
            steps += 1
            path.append((r, c))
            
            if (r, c) == self._goal:
                return {"success": True, "path": path, "steps": steps}
            
            if (r, c) in self._arrows:
                direction = self._arrows[(r, c)]
                
            if (r, c, direction) in visited:
                return {"success": False, "path": path, "steps": steps}

    def min_arrows(self) -> int:
        sr, sc = self._start
        gr, gc = self._goal
        dir_chars = ['^', '>', 'v', '<']
        dir_to_idx = {'^': 0, '>': 1, 'v': 2, '<': 3}
        deltas = [(-1, 0), (0, 1), (1, 0), (0, -1)]
        
        dist = {}
        heap = []
        
        # Initial state: at (sr, sc), direction '>' (cost 0) or other directions (cost 1 if arrow placed)
        heap.append((0, sr, sc, 1))
        dist[(sr, sc, 1)] = 0
        
        for d_idx in [0, 2, 3]:
            heap.append((1, sr, sc, d_idx))
            dist[(sr, sc, d_idx)] = 1
            
        heapq.heapify(heap)
        
        while heap:
            cost, r, c, d_idx = heapq.heappop(heap)
            if dist.get((r, c, d_idx), float('inf')) < cost:
                continue
            if (r, c) == (gr, gc):
                return cost
            dr, dc = deltas[d_idx]
            nr, nc = r + dr, c + dc
            if not self._is_valid_coord(nr, nc) or self._grid[nr][nc] == '#':
                continue
            for next_d_idx in range(4):
                if (nr, nc) == (gr, gc):
                    new_cost = cost
                else:
                    if next_d_idx == d_idx:
                        new_cost = cost
                    else:
                        new_cost = cost + 1
                if (nr, nc, next_d_idx) not in dist or dist[(nr, nc, next_d_idx)] > new_cost:
                    dist[(nr, nc, next_d_idx)] = new_cost
                    heapq.heappush(heap, (new_cost, nr, nc, next_d_idx))
        return -1

LEVELS = [
    ["S.G"],
    ["SG"],
    ["S",
     ".",
     "G"]
]

def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None:
    if level < 0 or level >= len(LEVELS):
        raise ValueError("invalid level")
    if arrows_used < 0 or seconds < 0:
        raise ValueError("negative value")
    progress = load_progress(path)
    if level in progress:
        if arrows_used < progress[level]["arrows"] or (arrows_used == progress[level]["arrows"] and seconds < progress[level]["seconds"]):
            progress[level] = {"arrows": arrows_used, "seconds": seconds}
    else:
        progress[level] = {"arrows": arrows_used, "seconds": seconds}
    with open(path, 'w') as f:
        json.dump(progress, f)

def load_progress(path: str = "progress.json") -> dict[int, dict]:
    if not os.path.exists(path):
        return {}
    with open(path, 'r') as f:
        data = json.load(f)
    return {int(k): v for k, v in data.items()}

if __name__ == "__main__":
    pass
