# fixtures/fake_runs（步驟 B5）

三個手工建立、符合 README 2.3 格式的假 run，用來開發與測試 `eval/` 的評估程式，
**不是實驗結果，不可放進統計**。評估對象是 `tasks/_dev/dev_calc` 的驗收測試。

| 資料夾 | 程式狀態 | 預期可執行性 |
| --- | --- | --- |
| `good` | 等同參考解答，驗收全過 | 4 |
| `crash` | `main.py` 有 SyntaxError，`import main` 就失敗 | 1 |
| `partial` | 可 import，四則運算對，但不支援括號與一元負號 | 2 或 3 |

驗證：`pytest tests_b/test_eval.py -q`
