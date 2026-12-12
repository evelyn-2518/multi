import copy

def find_matches(board: list[str]) -> set[tuple[int, int]]:
    if not board:
        return set()
    rows = len(board)
    cols = len(board[0])
    matches = set()
    
    # Check horizontal matches
    for r in range(rows):
        c = 0
        while c < cols:
            ch = board[r][c]
            if ch == '.':
                c += 1
                continue
            start = c
            while c < cols and board[r][c] == ch:
                c += 1
            if c - start >= 3:
                for k in range(start, c):
                    matches.add((r, k))
                    
    # Check vertical matches
    for c in range(cols):
        r = 0
        while r < rows:
            ch = board[r][c]
            if ch == '.':
                r += 1
                continue
            start = r
            while r < rows and board[r][c] == ch:
                r += 1
            if r - start >= 3:
                for k in range(start, r):
                    matches.add((k, c))
                    
    return matches

class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        if not board:
            raise ValueError("Board cannot be empty")
        if moves < 1 or target < 1:
            raise ValueError("Moves and target must be >= 1")
            
        row_len = len(board[0])
        valid_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ.")
        for row in board:
            if len(row) != row_len:
                raise ValueError("All rows must have the same length")
            for ch in row:
                if ch not in valid_chars:
                    raise ValueError("Invalid character")
                    
        if find_matches(board):
            raise ValueError("Initial board must not contain matches")
            
        self._board = copy.deepcopy(board)
        self._moves_left = moves
        self._target = target
        self._score = 0
        self._cleared = 0

    @property
    def score(self) -> int:
        return self._score

    @property
    def moves_left(self) -> int:
        return self._moves_left

    @property
    def cleared(self) -> int:
        return self._cleared

    def board(self) -> list[str]:
        return copy.deepcopy(self._board)

    def status(self) -> str:
        if self._cleared >= self._target:
            return "won"
        if self._moves_left == 0:
            return "lost"
        return "playing"

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        if self.status() != "playing":
            raise RuntimeError("Game is already over")
            
        rows = len(self._board)
        cols = len(self._board[0])
        
        if not (0 <= r1 < rows and 0 <= c1 < cols and 0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("Coordinates out of bounds")
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("Cells are not adjacent")
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("Cannot swap empty cells")
            
        # Simulate swap
        sim_board = [list(row) for row in self._board]
        sim_board[r1][c1], sim_board[r2][c2] = sim_board[r2][c2], sim_board[r1][c1]
        sim_strs = [''.join(row) for row in sim_board]
        
        if not find_matches(sim_strs):
            raise ValueError("Swap does not result in any matches")
            
        # Execute swap
        row1 = list(self._board[r1])
        row2 = list(self._board[r2])
        row1[c1], row2[c2] = row2[c2], row1[c1]
        self._board[r1] = ''.join(row1)
        self._board[r2] = ''.join(row2)
        
        self._moves_left -= 1
        
        total_cleared = 0
        k = 1
        
        while True:
            matches = find_matches(self._board)
            if not matches:
                break
                
            count = len(matches)
            total_cleared += count
            self._cleared += count
            self._score += count * 10 * k
            
            mutable_board = [list(row) for row in self._board]
            for r, c in matches:
                mutable_board[r][c] = '.'
                
            # Apply gravity
            for c in range(cols):
                col_chars = [mutable_board[r][c] for r in range(rows)]
                # Filter out empty spaces
                blocks = [ch for ch in col_chars if ch != '.']
                # Fill from bottom up
                for r in range(rows):
                    if r < rows - len(blocks):
                        mutable_board[r][c] = '.'
                    else:
                        mutable_board[r][c] = blocks[r - (rows - len(blocks))]
                        
            self._board = [''.join(row) for row in mutable_board]
            k += 1
            
        return total_cleared
