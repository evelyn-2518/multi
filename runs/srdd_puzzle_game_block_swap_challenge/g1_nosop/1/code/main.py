import sys

def find_matches(board: list[str]) -> set[tuple[int, int]]:
    if not board:
        return set()
    rows = len(board)
    cols = len(board[0])
    matches = set()
    
    # Horizontal matches
    for r in range(rows):
        c = 0
        while c < cols:
            if board[r][c] == '.':
                c += 1
                continue
            char = board[r][c]
            count = 1
            while c + count < cols and board[r][c + count] == char:
                count += 1
            if count >= 3:
                for i in range(count):
                    matches.add((r, c + i))
            c += count
            
    # Vertical matches
    for c in range(cols):
        r = 0
        while r < rows:
            if board[r][c] == '.':
                r += 1
                continue
            char = board[r][c]
            count = 1
            while r + count < rows and board[r + count][c] == char:
                count += 1
            if count >= 3:
                for i in range(count):
                    matches.add((r + i, c))
            r += count
            
    return matches

class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        # Validate inputs
        if not board:
            raise ValueError("Board cannot be empty")
        if moves < 1 or target < 1:
            raise ValueError("Moves and target must be >= 1")
            
        rows = len(board)
        if rows == 0:
            raise ValueError("Board cannot be empty")
            
        cols = len(board[0])
        for r in range(rows):
            if len(board[r]) != cols:
                raise ValueError("All rows must have the same length")
            for c in range(cols):
                ch = board[r][c]
                if ch != '.' and not ('A' <= ch <= 'Z'):
                    raise ValueError(f"Invalid character: {ch}")
                
        # Check for initial matches
        if find_matches(board):
            raise ValueError("Initial board contains matches")
            
        # Deep copy to avoid modifying input
        self._board = [list(row) for row in board]
        self._moves = moves
        self._target = target
        self._score = 0
        self._cleared = 0

    def board(self) -> list[str]:
        return [''.join(row) for row in self._board]

    @property
    def score(self) -> int:
        return self._score

    @property
    def moves_left(self) -> int:
        return self._moves

    @property
    def cleared(self) -> int:
        return self._cleared

    def status(self) -> str:
        if self._cleared >= self._target:
            return "won"
        elif self._moves == 0:
            return "lost"
        else:
            return "playing"

    def _is_adjacent(self, r1: int, c1: int, r2: int, c2: int) -> bool:
        return abs(r1 - r2) + abs(c1 - c2) == 1

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        # Check game status
        if self.status() != "playing":
            raise RuntimeError("Game is over")
            
        rows = len(self._board)
        cols = len(self._board[0])
        
        # Validate coordinates
        if not (0 <= r1 < rows and 0 <= c1 < cols):
            raise ValueError("Invalid coordinates")
        if not (0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("Invalid coordinates")
            
        # Check adjacency
        if not self._is_adjacent(r1, c1, r2, c2):
            raise ValueError("Blocks are not adjacent")
            
        # Check for empty cells
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("Cannot swap with empty cell")
            
        # Perform swap
        self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
        
        # Check if swap creates matches
        matches = find_matches(self._board)
        if not matches:
            # Revert swap
            self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
            raise ValueError("Swap does not create any matches")
            
        # Process elimination and cascades
        total_cleared = 0
        wave = 1
        while matches:
            # Count and eliminate
            total_cleared += len(matches)
            for r, c in matches:
                self._board[r][c] = '.'
            
            # Update score
            self._score += len(matches) * 10 * wave
            wave += 1
            
            # Apply gravity
            self._apply_gravity()
            
            # Check for new matches
            matches = find_matches(self._board)
            
        # Update game state
        self._cleared += total_cleared
        self._moves -= 1
        
        return total_cleared

    def _apply_gravity(self):
        rows = len(self._board)
        cols = len(self._board[0])
        
        for c in range(cols):
            # Collect non-empty blocks from bottom to top
            blocks = []
            for r in range(rows - 1, -1, -1):
                if self._board[r][c] != '.':
                    blocks.append(self._board[r][c])
            
            # Fill column from bottom to top
            for r in range(rows - 1, -1, -1):
                if blocks:
                    self._board[r][c] = blocks.pop()
                else:
                    self._board[r][c] = '.'

def main():
    print("Block Swap Challenge")

if __name__ == "__main__":
    main()
