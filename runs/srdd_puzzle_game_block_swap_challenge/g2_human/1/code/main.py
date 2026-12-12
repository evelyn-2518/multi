import copy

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
            ch = board[r][c]
            if ch == '.':
                c += 1
                continue
            start = c
            while c < cols and board[r][c] == ch:
                c += 1
            length = c - start
            if length >= 3:
                for i in range(start, c):
                    matches.add((r, i))

    # Vertical matches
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
            length = r - start
            if length >= 3:
                for i in range(start, r):
                    matches.add((i, c))

    return matches


class Game:
    def __init__(self, board: list[str], moves: int, target: int):
        if moves < 1 or target < 1:
            raise ValueError("moves and target must be >= 1")
        if not board:
            raise ValueError("board must not be empty")
        
        valid_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ.")
        col_len = len(board[0])
        for row in board:
            if len(row) != col_len:
                raise ValueError("all rows must have equal length")
            for ch in row:
                if ch not in valid_chars:
                    raise ValueError(f"invalid character: {ch}")
        
        if find_matches(board):
            raise ValueError("initial board must not have matches")
            
        self._board = [list(row) for row in board]
        self._moves = moves
        self._target = target
        self._score = 0
        self._cleared = 0

    def board(self) -> list[str]:
        return ["".join(row) for row in self._board]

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

    def swap(self, r1: int, c1: int, r2: int, c2: int) -> int:
        if self.status() != "playing":
            raise RuntimeError("game is over")
            
        rows = len(self._board)
        cols = len(self._board[0])
        
        if not (0 <= r1 < rows and 0 <= c1 < cols and 0 <= r2 < rows and 0 <= c2 < cols):
            raise ValueError("coordinates out of bounds")
            
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            raise ValueError("cells must be adjacent")
            
        if self._board[r1][c1] == '.' or self._board[r2][c2] == '.':
            raise ValueError("cannot swap empty cells")

        # Swap
        self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
        
        matches = find_matches(self._board)
        if not matches:
            # Revert
            self._board[r1][c1], self._board[r2][c2] = self._board[r2][c2], self._board[r1][c1]
            raise ValueError("swap does not form a match")

        total_cleared = 0
        wave = 1
        
        while True:
            matches = find_matches(self._board)
            if not matches:
                break
            
            n = len(matches)
            total_cleared += n
            self._score += n * 10 * wave
            
            # Clear matches
            for r, c in matches:
                self._board[r][c] = '.'
                
            # Gravity
            for c in range(cols):
                col_blocks = []
                for r in range(rows):
                    if self._board[r][c] != '.':
                        col_blocks.append(self._board[r][c])
                # Fill column from bottom up
                for r in range(rows):
                    if r < rows - len(col_blocks):
                        self._board[r][c] = '.'
                    else:
                        block = col_blocks[r - (rows - len(col_blocks))]
                        self._board[r][c] = block
                        
            wave += 1

        self._moves -= 1
        self._cleared += total_cleared
        
        return total_cleared


if __name__ == "__main__":
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="Block Swap Challenge CLI")
    parser.add_argument("--board", type=str, help="Board rows separated by |, e.g. A.B|C.D|E.F")
    parser.add_argument("--moves", type=int, default=10, help="Number of moves")
    parser.add_argument("--target", type=int, default=10, help="Target blocks to clear")
    
    args = parser.parse_args()
    
    if args.board:
        board = args.board.split("|")
        try:
            game = Game(board, args.moves, args.target)
            print(f"Game initialized. Status: {game.status()}")
            print(f"Board: {game.board()}")
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        print("Usage: python main.py --board 'A.B|C.D|E.F' --moves 10 --target 10")
