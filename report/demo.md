# 報告當天的 demo 流程（草稿）

> 原則：**現場不依賴網路與 API 額度**。主要示範用磁碟快取重播一個真實的正式 run，1～2 秒跑完；
> 網路正常、而且當天還有額度時，才加做即時生成。

## 事前準備（報告前一天）

1. 在要 demo 的電腦上 `git pull`，確認 `.cache/` 還在（快取只存在跑過實驗的那台電腦，**不在 git 裡**，所以要用 A 的電腦 demo）。
2. 預演一次下面的指令，確認 1～2 秒內完成、`total_tokens` 與正式結果相同（26,577）。
3. 先開好要展示的檔案：需求、AI 產生的 SOP、人工 SOP 對照（`results/case_*.md`）。

## Demo 1：從需求到程式（約 3 分鐘）

題目：**Office Event RSVP Tracker**（g3，正式 run，隱藏驗收 15/15，全程沒有修正就通過）。

1. **看需求**：`tasks/srdd_office_office_event_rsvp_tracker/requirement.md`
   - 指出「## 介面規格」：函式簽名、CLI、不需要 GUI。
2. **跑系統**（從快取重播，不花額度）：
   ```bash
   python -m executor.run --task tasks/srdd_office_office_event_rsvp_tracker --group g3_ai --seed 0 \
       --model cloudflare/@cf/qwen/qwen3.8-27b --out demo_out/rsvp_g3
   ```
   - 終端機最後印出 `meta.json`：`status: ok`、自我測試 10/10。
3. **看 AI 產生的 SOP**：`demo_out/rsvp_g3/sop.md`
   - 4 步：需求分析師 → UI 設計師 → 工程師 → 測試員。
   - 說明「UI 設計師」在這題是規劃 CLI 輸出格式，因為需求不需要 GUI。
   - 和 g2 固定 5 步（產品經理 → 架構師 → 專案經理 → 工程師 → 測試員）對照。
4. **看審核紀錄**：`demo_out/rsvp_g3/reviews.json`，兩個審核模型都通過。
5. **看產出**：`demo_out/rsvp_g3/docs/`（中間文件）、`code/main.py`、`tests/test_main.py`。
6. **跑隱藏驗收**（生成時系統看不到這些測試）：
   ```bash
   python -c "from eval.acceptance import run_acceptance; print(run_acceptance('demo_out/rsvp_g3', 'tasks/srdd_office_office_event_rsvp_tracker'))"
   ```
   - 預期 15/15。
7. **看紀錄**：`demo_out/rsvp_g3/log.jsonl`，每一步的角色、tokens、延遲。

## Demo 2：不同專案產生不同 SOP（約 1 分鐘，只看檔案）

並排打開兩份 g3 SOP，說明 SOP 會依專案特性改變：

| 題目 | AI 產生的流程 |
|---|---|
| Puzzle Path Finder（解謎遊戲） | 需求分析師 → **演算法設計師** → 工程師 → 測試員 |
| Data Correlation Analyzer（資料分析） | 需求分析師 → **統計邏輯工程師 → 資料處理工程師 → CLI 與輸出工程師** → 測試員 |
| Expense Categorizer（小型資料工具） | 需求分析師 → 工程師 → 測試員 |

檔案：`runs/<題目>/g3_ai/0/sop.md`，統計見 `results/sop_stats.md`。

## Demo 3（選用）：即時生成

只有網路正常、當天還有額度時才做。用開發題，約 3～4 分鐘：

```bash
python -m executor.run --task tasks/_dev/dev_calc --group g3_ai --seed 7 --out demo_out/live_calc
```

- 換一個沒用過的 seed，才不會命中快取。
- 現場失敗就直接切回 Demo 1，不影響報告。

## 注意事項

- `demo_out/` 是暫存資料夾，demo 後刪掉，不要 commit。
- Demo 1 的修正步驟會把輸出資料夾路徑寫進提示詞，所以**有修正迴圈的 run 換資料夾重播會命中不了快取**；RSVP g3 沒有修正，所以可以完整重播。
- 不要在 demo 時打開 `.env`。
