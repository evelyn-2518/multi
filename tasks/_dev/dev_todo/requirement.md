# Todo List CLI

Build a command-line todo list manager. Users can add tasks, delete tasks, mark tasks as completed and list all tasks. Tasks must be saved to a file so they are still there the next time the program runs.

（中文）待辦清單命令列工具：使用者可以新增、刪除、標記完成與列出待辦事項；資料要存到檔案，下次執行時仍然存在。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 資料檔：目前工作目錄下的 `todo.json`（不存在時視為空清單；每次修改後立即寫回）。
- `def add_task(title: str) -> int`：新增一筆未完成的待辦，回傳新的 id。id 為從 1 開始遞增的整數，刪除後不重複使用。`title` 去掉前後空白後若為空字串，拋出 `ValueError`。
- `def delete_task(id: int) -> bool`：刪除指定待辦；存在則回傳 `True`，不存在回傳 `False`。
- `def complete_task(id: int) -> bool`：將指定待辦標記為完成；存在則回傳 `True`，不存在回傳 `False`。
- `def list_tasks() -> list[dict]`：依 id 由小到大回傳所有待辦，每筆為 `{"id": int, "title": str, "done": bool}`。
- CLI：
  - `python main.py add "<title>"`：新增並印出新 id
  - `python main.py done <id>`、`python main.py delete <id>`：成功以代碼 0 結束，id 不存在時印出錯誤訊息並以非 0 代碼結束
  - `python main.py list`：每筆一行，格式 `<id>. [x] <title>`（完成）或 `<id>. [ ] <title>`（未完成）
