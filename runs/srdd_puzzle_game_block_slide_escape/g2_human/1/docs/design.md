# Block Slide Escape 設計文件

## 1. 檔案結構
- `main.py`：單一入口檔，包含所有邏輯、資料結構與類別。

## 2. 資料結構
- `LEVELS`：`list[list[str]]`，至少 3 個關卡，難度遞增，皆可解。
- `Game` 內部狀態：
  - `_grid`：`list[list[str]]`，內部使用二維陣列以便修改，`grid()` 方法轉回 `list[str]`。
  - `_player`：`tuple[int, int]`，玩家座標 `(row, col)`。
  - `_moves`：`int`，成功移動步數。
  - `_won`：`bool`，是否過關。
  - `_initial_grid`：`list[str]`，初始關卡快照，用於 `reset()`。

## 3. 資料庫／儲存設計
- **格式**：JSON 檔案，內容為單一整數（已完成關卡數）。
- **讀寫時機**：
  - `save_progress`：驗證 `0 <= completed <= len(LEVELS)`，寫入檔案。
  - `load_progress`：讀取檔案；若檔案不存在或 JSON 解析失敗，回傳 `0`。
- **檔案不存在處理**：`load_progress` 捕捉 `FileNotFoundError` 與 `json.JSONDecodeError`，回傳 `0`。

## 4. 函式清單

### 類別 `Game`
| 名稱 | 參數 | 回傳值 | 例外 |
|------|------|--------|------|
| `__init__` | `level: list[str]` | `None` | `ValueError`（空、不等長、非法字元、P/E 數量錯誤） |
| `move` | `direction: str` | `bool` | `ValueError`（方向非法） |
| `player_position` | - | `tuple[int, int]` | - |
| `grid` | - | `list[str]` | - |
| `is_won` | - | `bool` | - |
| `reset` | - | `None` | - |

### 模組級函式
| 名稱 | 參數 | 回傳值 | 例外 |
|------|------|--------|------|
| `save_progress` | `completed: int, path: str = "progress.json"` | `None` | `ValueError`（completed 超出範圍） |
| `load_progress` | `path: str = "progress.json"` | `int` | - |

## 5. 移動邏輯重點
- 過關後所有 `move` 回傳 `False`。
- 推動方塊：方塊沿方向滑動至遇 `#`、`B`、`E` 或邊界；方塊不可進入 `E`。若方塊無法移動，回傳 `False`。
- 玩家站上 `E` 時，`grid()` 該格顯示 `P`，且 `_won` 設為 `True`。
