import copy

def find_matches(board: list[str]) -> set[tuple[int, int]]:
    if not board:
        return set()
    
    rows = len(board)
    cols = len(board[0]) if rows > 0 else 0
    matches = set()

    # Check horizontal matches
    for r in range(rows):
        c = 0
        while c < cols:
            char = board[r][c]
            if char != '.':
                length = 1
                while c + length < cols and board[r][c + length] == char:
                    length += 1
                if length >= 3:
                    for i in range(length):
                        matches.add((r, c + i))
                c += length
            else:
                c += 1

    # Check vertical matches
    for c in range(cols):
        r = 0
        while r < rows:
            char = board[r][c]
            if char != '.':
                length = 1
                while r + length < rows and board[r + length][c] == char:
                    length += 1
                if length >= 3:
                    for i in range(length):
                        matches.add((r + i, c))
                r += length
            else:
                r += 1

    return matches

class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        # Validate board
        if not board:
            raise ValueError("Board cannot be empty")
        
        cols = len(board[0])
        for row in board:
            if len(row) != cols:
                raise ValueError("All rows must have the same length")
            for ch in row:
                if ch != '.' and not ('A' <= ch <= 'Z'):
                    raise ValueError(f"Invalid character: {ch}")
        
        # Validate moves and target
        if moves < 1:
            raise ValueError("Moves must be at least 1")
        if target < 1:
            raise ValueError("Target must be at least 1")
        
        # Validate no initial matches
        if find_matches(board):
            raise ValueError("Initial board contains matches")

        # Deep copy board to avoid modifying input
        # Convert to list of lists internally for mutation, but board() returns list of str
        self._board = [list(row) for row in board]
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
        # Return list of strings to match the interface specification
        return [''.join(row) for row in self._board]

    def status(self) -> str:
        if self._cleared >= self._target:
            return "won"
        elif self._moves_left == 0:
            return "lost"
        else:
            return "playing"

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        # Check if game is over
        if self.status() != "playing":
            raise RuntimeError("Game is already over")

        rows = len(self._board)
        cols = len(self._board[0]) if rows > 0 else 0

        # Validate coordinates
        if not (0 <= r1 < rows and 0 <= c1 < cols and 0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("Coordinates out of bounds")
        
        # Validate adjacency (Manhattan distance == 1)
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("Cells are not adjacent")
        
        # Validate cells are not empty
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("Cannot swap empty cells")

        # Perform swap
        self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]

        # Check for matches
        # Note: find_matches expects list[str]. We need to convert or adapt.
        # To avoid heavy conversion, let's make a helper or just convert for the check.
        # Since the board is small, converting to list[str] for find_matches is acceptable.
        # Alternatively, we can modify find_matches to accept list[list[str]]? 
        # The spec says find_matches(board: list[str]). 
        # So we must call find_matches with list[str].
        current_board_str = [''.join(row) for row in self._board]
        matches = find_matches(current_board_str)
        
        if not matches:
            # Revert swap
            self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
            raise ValueError("No matches formed after swap")

        # Process matches and cascades
        total_cleared_this_move = 0
        wave = 1
        
        while matches:
            # Remove matched blocks
            for r, c in matches:
                self._board[r][c] = '.'
            
            count = len(matches)
            total_cleared_this_move += count
            self._cleared += count
            self._score += count * 10 * wave
            
            # Apply gravity
            self._apply_gravity()
            
            # Check for new matches
            current_board_str = [''.join(row) for row in self._board]
            matches = find_matches(current_board_str)
            wave += 1

        # Decrement moves
        self._moves_left -= 1

        return total_cleared_this_move

    def _apply_gravity(self):
        rows = len(self._board)
        cols = len(self._board[0]) if rows > 0 else 0
        
        for c in range(cols):
            # Collect non-empty blocks in this column from bottom to top
            blocks = []
            for r in range(rows - 1, -1, -1):
                if self._board[r][c] != '.':
                    blocks.append(self._board[r][c])
            
            # Fill the column from bottom to top with collected blocks
            for r in range(rows - 1, -1, -1):
                if blocks:
                    self._board[r][c] = blocks.pop()
                else:
                    self._board[r][c] = '.'
