import sys
import string
import argparse

def find_matches(board: list[str]) -> set[tuple[int, int]]:
    matches = set()
    if not board:
        return matches
    rows = len(board)
    cols = len(board[0])
    
    # Horizontal
    for r in range(rows):
        c = 0
        while c < cols:
            if board[r][c] != '.':
                start = c
                while c < cols and board[r][c] == board[r][start]:
                    c += 1
                if c - start >= 3:
                    for i in range(start, c):
                        matches.add((r, i))
            else:
                c += 1
                
    # Vertical
    for c in range(cols):
        r = 0
        while r < rows:
            if board[r][c] != '.':
                start = r
                while r < rows and board[r][c] == board[start][c]:
                    r += 1
                if r - start >= 3:
                    for i in range(start, r):
                        matches.add((i, c))
            else:
                r += 1
                
    return matches

class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        if not board:
            raise ValueError("Board cannot be empty")
        if len(board) == 0:
            raise ValueError("Board cannot be empty")
        width = len(board[0])
        for row in board:
            if len(row) != width:
                raise ValueError("All rows must have the same length")
            for ch in row:
                if ch != '.' and not ch.isupper():
                    raise ValueError("Invalid character in board")
        if moves < 1 or target < 1:
            raise ValueError("Moves and target must be >= 1")
        
        # Convert to list of lists for mutability
        self._board = [list(row) for row in board]
        self._moves = moves
        self._target = target
        self._score = 0
        self._cleared = 0
        
        if find_matches(self._board):
            raise ValueError("Initial board cannot have matches")

    def board(self) -> list[str]:
        return ["".join(row) for row in self._board]

    @property
    def score(self):
        return self._score

    @property
    def moves_left(self):
        return self._moves

    @property
    def cleared(self):
        return self._cleared

    def status(self) -> str:
        if self._cleared >= self._target:
            return "won"
        elif self._moves == 0:
            return "lost"
        else:
            return "playing"

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        if self.status() != "playing":
            raise RuntimeError("Game is over")
        
        rows = len(self._board)
        cols = len(self._board[0])
        
        if not (0 <= r1 < rows and 0 <= c1 < cols):
            raise ValueError("Invalid coordinates")
        if not (0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("Invalid coordinates")
            
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("Cannot swap empty cells")
            
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("Cells must be adjacent")

        # Swap
        self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
        
        matches = find_matches(self._board)
        if not matches:
            # Revert
            self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
            raise ValueError("Swap did not create a match")

        self._moves -= 1
        total_cleared = 0
        wave = 1
        
        while True:
            matches = find_matches(self._board)
            if not matches:
                break
            
            n_cleared = len(matches)
            total_cleared += n_cleared
            self._cleared += n_cleared
            self._score += n_cleared * 10 * wave
            
            for r, c in matches:
                self._board[r][c] = '.'
            
            self._apply_gravity()
            wave += 1
            
        return total_cleared

    def _apply_gravity(self):
        rows = len(self._board)
        cols = len(self._board[0])
        for c in range(cols):
            col = [self._board[r][c] for r in range(rows)]
            non_empty = [ch for ch in col if ch != '.']
            empty_count = rows - len(non_empty)
            new_col = ['.'] * empty_count + non_empty
            for r in range(rows):
                self._board[r][c] = new_col[r]

def main():
    parser = argparse.ArgumentParser(description="Block Swap Challenge")
    parser.add_argument("--width", type=int, default=8)
    parser.add_argument("--height", type=int, default=8)
    parser.add_argument("--moves", type=int, default=20)
    parser.add_argument("--target", type=int, default=30)
    args = parser.parse_args()
    
    # Generate a random board without initial matches for demo
    import random
    letters = string.ascii_uppercase
    board = []
    while True:
        board = []
        for _ in range(args.height):
            row = []
            for _ in range(args.width):
                row.append(random.choice(letters))
            board.append("".join(row))
        if not find_matches(board):
            break
            
    game = Game(board, args.moves, args.target)
    
    print("Board:")
    for row in game.board():
        print(row)
    print(f"Moves: {game.moves_left}, Target: {game.cleared}/{game.target}, Score: {game.score}")
    
if __name__ == "__main__":
    main()
