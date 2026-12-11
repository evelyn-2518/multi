import sys
from game_core import Game, find_matches

def display_board(board: list[str]) -> None:
    for row in board:
        print(row)

def parse_board_input() -> list[str]:
    print("請輸入盤面（每行一個字串，輸入空行結束）：")
    board = []
    while True:
        line = input()
        if line == "":
            break
        board.append(line)
    return board

def main():
    print("=== Block Swap Challenge ===")
    
    # 輸入盤面
    board = parse_board_input()
    
    # 輸入 moves
    while True:
        try:
            moves = int(input("請輸入可用步數 (moves): "))
            if moves >= 1:
                break
            print("步數必須大於等於 1，請重新輸入。")
        except ValueError:
            print("請輸入整數。")
    
    # 輸入 target
    while True:
        try:
            target = int(input("請輸入目標消除方塊數 (target): "))
            if target >= 1:
                break
            print("目標必須大於等於 1，請重新輸入。")
        except ValueError:
            print("請輸入整數。")
    
    # 建立遊戲
    try:
        game = Game(board, moves, target)
    except ValueError as e:
        print(f"錯誤：{e}")
        return
    
    # 遊戲主循環
    while True:
        print(f"\n盤面：")
        display_board(game.board())
        print(f"分數: {game.score} | 剩餘步數: {game.moves_left} | 已消除: {game.cleared} | 狀態: {game.status()}")
        
        status = game.status()
        if status != "playing":
            if status == "won":
                print("🎉 過關！")
            else:
                print("💀 失敗！")
            break
        
        # 輸入交換座標
        try:
            r1, c1 = map(int, input("請輸入第一格座標 (列 行): ").split())
            r2, c2 = map(int, input("請輸入第二格座標 (列 行): ").split())
        except ValueError:
            print("座標格式錯誤，請輸入兩個整數。")
            continue
        
        try:
            cleared = game.swap(r1, c1, r2, c2)
            print(f"本步消除 {cleared} 個方塊。")
        except ValueError as e:
            print(f"交換失敗：{e}")
        except RuntimeError as e:
            print(f"遊戲結束：{e}")
            break

if __name__ == "__main__":
    main()
