# CLI 輸出規格設計 (cli_design.md)

## 1. 命令結構
- **指令**: `python main.py report <event_id>`
- **參數**: `<event_id>` 必須為整數字串。

## 2. 成功情境 (Exit Code 0)
- **標準輸出 (stdout)**: 輸出 `attendance_report` 回傳的 JSON 物件。
- **格式**: `json.dumps(data, indent=2)` (建議格式化以便閱讀，或緊湊格式，需符合 JSON 規範)。
- **JSON 結構**:
  ```json
  {
    "invited": <int>,
    "yes": <int>,
    "no": <int>,
    "maybe": <int>,
    "pending": <int>,
    "response_rate": <float>
  }
  ```
- **範例**:
  ```json
  {
    "invited": 3,
    "yes": 1,
    "no": 1,
    "maybe": 0,
    "pending": 1,
    "response_rate": 0.67
  }
  ```

## 3. 失敗情境 (Exit Code 1)
- **標準錯誤 (stderr)**: 輸出簡潔的錯誤訊息。
- **標準輸出 (stdout)**: 空。
- **結束代碼**: `1` (或其他非 0 值)。

### 錯誤訊息範例
| 情境 | 例外類型 | stderr 訊息範例 |
| :--- | :--- | :--- |
| 參數非整數 | `ValueError` | `Error: Invalid event_id. Must be an integer.` |
| 活動不存在 | `KeyError` | `Error: Event with id <id> not found.` |
| 其他未預期錯誤 | `Exception` | `Error: <exception_message>` |

## 4. 例外處理與訊息呈現原則
1. **參數驗證**:
   - 在呼叫 `attendance_report` 前，先將 `<event_id>` 轉換為 `int`。若失敗，拋出或捕捉 `ValueError`，訊息明確指出參數格式錯誤。
2. **業務邏輯錯誤**:
   - 捕捉 `KeyError`：表示活動 ID 不存在。訊息需包含用戶輸入的 ID，方便排查。
   - 捕捉 `ValueError`：若 `attendance_report` 內部因資料損壞等拋出，訊息應反映具體問題。
3. **輸出分離**:
   - 成功資料僅輸出至 `stdout`，確保可被管道 (pipe) 正確解析。
   - 所有錯誤訊息僅輸出至 `stderr`，避免污染 stdout 的 JSON 結構。
4. **一致性**:
   - 所有錯誤訊息以 `Error: ` 開頭，保持格式統一。
   - 不輸出堆疊追蹤 (traceback) 至 stderr，僅輸出使用者可讀的訊息，以維持 CLI 介面簡潔。

## 5. 驗收對照
- **成功範例**: 輸出 JSON 結構與 `attendance_report` 規格完全一致。
- **失敗範例**: 明確區分參數錯誤與資料錯誤，stderr 訊息清晰，退出碼正確。
- **標準函式庫**: 僅使用 `json`, `sys`, `os` 等標準庫。
