"""角色名稱歸類：不同 SOP 對同一職責常用不同稱呼（產品經理／需求分析師），比較流程時先歸到同一類。

只用於分析（A10 的 case_study.py、sop_stats.py），不影響實驗執行。
"""
from __future__ import annotations

import re
from typing import List, Tuple

# 依序比對，第一個符合的類別勝出（「專案經理」要排在「產品／需求」之前，避免 PM 誤判）
ROLE_CATEGORIES: List[Tuple[str, str]] = [
    ("規劃", r"專案經理|項目經理|project\s*manager|規劃|排程|scrum"),
    ("需求分析", r"需求|產品|product|analyst|分析師|業務"),
    ("UI 設計", r"(?<![a-z])u[ix](?![a-z])|介面|界面|視覺|前端設計|互動設計"),
    ("資料設計", r"資料庫|數據庫|database|dba|資料模型|資料設計|資料工程|儲存|存儲|storage|persistence"),
    ("架構設計", r"架構|architect|系統設計|設計師|設計"),
    ("測試", r"測試|test|qa|品保|品質"),
    ("審查", r"審查|審核|review|code\s*review"),
    ("文件", r"文件|技術寫手|writer|document"),
    ("實作", r"工程|開發|程式|developer|engineer|coder|programmer|實作"),
]


def role_category(role: str) -> str:
    r = role.strip().lower()
    for cat, pattern in ROLE_CATEGORIES:
        if re.search(pattern, r):
            return cat
    return "其他"
