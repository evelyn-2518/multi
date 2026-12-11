import string

def find_matches(board: list[str]) -> set[tuple[int, int]]:
    rows = len(board)
    cols = len(board[0]) if rows else 0
    matches = set()
    
    # Horizontal
    for r in range(rows):
        c = 0
        while c < cols:
            if board[r][c] == '.':
                c += 1
                continue
            length = 1
            while c + length < cols and board[r][c + length] == board[r][c]:
                length += 1
            if length >= 3:
                for i in range(length):
                    matches.add((r, c + i))
            c += length
    
    # Vertical
    for c in range(cols):
        r = 0
        while r < rows:
            if board[r][c] == '.':
                r += 1
                continue
            length = 1
            while r + length < rows and board[r + length][c] == board[r][c]:
                length += 1
            if length >= 3:
                for i in range(length):
                    matches.add((r + i, c))
            r += length
            
    return matches

class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        if not board:
            raise ValueError("Board is empty")
        if moves < 1 or target < 1:
            raise ValueError("moves and target must be >= 1")
        
        rows = len(board)
        cols = len(board[0])
        valid_chars = set(string.ascii_uppercase) | {'.'}
        
        for r in range(rows):
            if len(board[r]) != cols:
                raise ValueError("Uneven board rows")
            for c in range(cols):
                if board[r][c] not in valid_chars:
                    raise ValueError("Invalid character")
        
        if find_matches(board):
            raise ValueError("Initial board has matches")
            
        self._board = [list(row) for row in board]
        self._moves_left = moves
        self._target = target
        self._score = 0
        self._cleared = 0

    @property
    def score(self):
        return self._score

    @property
    def moves_left(self):
        return self._moves_left

    @property
    def cleared(self):
        return self._cleared

    def board(self) -> list[str]:
        return ["".join(row) for row in self._board]

    def status(self) -> str:
        if self._cleared >= self._target:
            return "won"
        if self._moves_left == 0:
            return "lost"
        return "playing"

    def _apply_gravity(self):
        rows = len(self._board)
        cols = len(self._board[0])
        for c in range(cols):
            write_row = rows - 1
            for r in range(rows - 1, -1, -1):
                if self._board[r][c] != '.':
                    self._board[write_row][c] = self._board[r][c]
                    if write_row != r:
                        self._board[r][c] = '.'
                    write_row -= 1
            for r in range(write_row, -1, -1):
                self._board[r][c] = '.'

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        if self.status() != "playing":
            raise RuntimeError("Game is over")
            
        rows = len(self._board)
        cols = len(self._board[0])
        
        if not (0 <= r1 < rows and 0 <= c1 < cols and 0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("Coordinates out of bounds")
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("Not adjacent")
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("Cannot swap empty space")
            
        # Temporarily swap
        self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
        
        current_board_str = ["".join(row) for row in self._board]
        matches = find_matches(current_board_str)
        
        if not matches:
            # Revert
            self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
            raise ValueError("No matches formed")
            
        # Valid swap
        self._moves_left -= 1
        total_cleared = 0
        k = 1
        
        while matches:
            count = len(matches)
            total_cleared += count
            self._cleared += count
            self._score += count * 10 * k
            
            for r, c in matches:
                self._board[r][c] = '.'
                
            self._apply_gravity()
            
            current_board_str = ["".join(row) for row in self._board]
            matches = find_matches(current_board_str)
            k += 1
            
        return total_cleared

if __name__ == "__main__":
    pass
