# Board Game Dice Tower Simulator

Accurately simulate a dice tower for board games with customizable appearance and sound effects. Enhance the board game experience by adding a touch of realism.

（中文）為桌遊精確模擬骰塔，可自訂外觀與音效，為桌遊體驗增添真實感。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 骰子表示法 `"NdS"` 或 `"NdS+M"`、`"NdS-M"`：N 顆 S 面骰，總和再加減修正值 M。N 為 1–100 的整數，S 為 2–1000 的整數，M 為非負整數；`d` 可大寫或小寫，前後可有空白。
- `def parse(notation: str) -> tuple[int, int, int]`：回傳 `(N, S, 修正值)`，修正值含正負號（例：`parse("3d6-2")` 回傳 `(3, 6, -2)`）。格式不符或數值超出範圍時拋出 `ValueError`。
- `def roll(notation: str, seed: int | None = None) -> dict`：擲一組骰子，回傳 `{"notation": str, "rolls": list[int], "total": int}`。`rolls` 為每顆骰子的點數（N 個、各在 1–S 之間），`total` 為點數總和加修正值。給定相同 `seed` 時結果必須相同；`seed` 為 `None` 時每次隨機。表示法不合法時拋出 `ValueError`。
- `def drop(notations: list[str], seed: int | None = None) -> dict`：模擬把多組骰子一起丟進骰塔，回傳 `{"results": list[dict], "grand_total": int}`。`results` 依輸入順序，每項格式同 `roll` 的回傳值；`grand_total` 為所有 `total` 的總和。給定相同 `seed` 時整體結果必須相同。`notations` 為空或任何一項不合法時拋出 `ValueError`。
- CLI：`python main.py <notation> [<notation> ...] [--seed <int>]`：印出每組的點數，最後一行只印出總和（整數）並以代碼 0 結束；表示法不合法時在標準錯誤輸出印出錯誤訊息並以非 0 代碼結束。
