# Notebook Linker

A software application that facilitates linking and connecting related notes within digital notebooks. Users can establish connections based on relevance, dependencies, or associations, enabling easy navigation and exploration of connections between ideas.

（中文）一個協助在數位筆記本中連結相關筆記的軟體。使用者可以依關聯性、相依性或聯想建立筆記之間的連結，方便瀏覽與探索想法之間的關係。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 資料檔：目前工作目錄下的 `notes.json`（不存在時視為沒有任何筆記；每次修改後立即寫回，每次讀取都以檔案內容為準）。
- 連結種類只有三種：`"relevance"`、`"dependency"`、`"association"`。連結有方向（從 `src` 指向 `dst`）；同一對 `src`、`dst` 最多一條連結，再次建立時改為新的種類。
- `def add_note(title: str, content: str = "") -> int`：新增筆記並回傳 id。id 為從 1 開始遞增的整數，刪除後不重複使用。`title` 去掉前後空白後為空，或與既有筆記標題相同（不分大小寫）時，拋出 `ValueError`。
- `def get_note(note_id: int) -> dict`：回傳 `{"id": int, "title": str, "content": str}`；不存在時拋出 `KeyError`。
- `def delete_note(note_id: int) -> bool`：刪除筆記及所有與它相關的連結；存在回傳 `True`，不存在回傳 `False`。
- `def link(src: int, dst: int, kind: str = "relevance") -> None`：建立連結。任一 id 不存在時拋出 `KeyError`；`src == dst` 或 `kind` 不是三種之一時拋出 `ValueError`。
- `def unlink(src: int, dst: int) -> bool`：刪除 `src` → `dst` 的連結；存在回傳 `True`，否則 `False`。
- `def get_links(note_id: int) -> list[dict]`：回傳由該筆記出發的連結，依 `to` 由小到大，每筆為 `{"to": int, "kind": str}`；筆記不存在時拋出 `KeyError`。
- `def related(note_id: int, kind: str | None = None) -> list[int]`：回傳與該筆記直接相連（不論方向）的筆記 id，由小到大、不重複；給定 `kind` 時只算該種類的連結。筆記不存在時拋出 `KeyError`。
- `def find_path(start: int, end: int) -> list[int]`：把連結視為雙向，回傳從 `start` 到 `end` 經過最少連結的路徑（含頭尾的 id 清單）；`start == end` 時回傳 `[start]`；不相通時回傳 `[]`。任一 id 不存在時拋出 `KeyError`。
- `def search(keyword: str) -> list[int]`：回傳標題或內容包含 `keyword`（不分大小寫）的筆記 id，由小到大。
