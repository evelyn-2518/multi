import pytest
import os
import subprocess
import sys

# 確保能匯入 main
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import load_csv, pearson, correlation_matrix, strongest_pairs, interpret

def test_load_csv(tmp_path):
    # 1. 正常案例：包含數值與非數值欄位
    csv_file = tmp_path / "normal.csv"
    csv_file.write_text("name,age,salary\nAlice,30,50000\nBob,40,60000\n", encoding="utf-8")
    data = load_csv(str(csv_file))
    assert list(data.keys()) == ["age", "salary"]
    assert data["age"] == [30.0, 40.0]
    assert data["salary"] == [50000.0, 60000.0]

    # 2. 邊界：空檔案（無標題）
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(empty_file))

    # 3. 邊界：只有標題，無資料
    header_only = tmp_path / "header_only.csv"
    header_only.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(header_only))

    # 4. 邊界：無數值欄位
    no_numeric = tmp_path / "no_numeric.csv"
    no_numeric.write_text("name,city\nAlice,Taipei\nBob,NTU\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(no_numeric))

def test_pearson():
    # 正常
    x = [1, 2, 3]
    y = [2, 4, 6]
    assert abs(pearson(x, y) - 1.0) < 1e-9
    
    # 邊界：長度不同
    with pytest.raises(ValueError):
        pearson([1, 2], [1, 2, 3])
        
    # 邊界：少於 2 筆
    with pytest.raises(ValueError):
        pearson([1], [1])
        
    # 邊界：零變異數
    with pytest.raises(ValueError):
        pearson([1, 1, 1], [1, 2, 3])

def test_correlation_matrix():
    data = {
        "a": [1.0, 2.0, 3.0],
        "b": [2.0, 4.0, 6.0],
        "c": [1.0, 1.0, 1.0] # 零變異數，會導致 pearson 拋錯，但此測試主要驗證結構
    }
    # 為了避免零變異數導致 ValueError，我們只選 a 和 b 來測試結構
    matrix = correlation_matrix(data, columns=["a", "b"])
    
    # 對角線為 1.0
    assert matrix["a"]["a"] == 1.0
    assert matrix["b"]["b"] == 1.0
    
    # 對稱性
    assert matrix["a"]["b"] == matrix["b"]["a"]
    
    # KeyError
    with pytest.raises(KeyError):
        correlation_matrix(data, columns=["a", "z"])

def test_strongest_pairs():
    data = {
        "a": [1.0, 2.0, 3.0, 4.0],
        "b": [2.0, 4.0, 6.0, 8.0], # r=1
        "c": [1.0, 1.0, 1.0, 1.0], # 零變異數，應被排除
        "d": [4.0, 3.0, 2.0, 1.0], # r(a,d)=-1
    }
    pairs = strongest_pairs(data, n=2)
    # 預期順序：(a,b, 1.0) 和 (a,d, -1.0) 或 (b,d, -1.0) 等，取絕對值最大
    # a,b 是 1.0, a,d 是 -1.0, b,d 是 -1.0
    # 排序依據絕對值，兩者都是 1.0。穩定排序或特定順序？
    # 規格說：欄名1 在原欄位順序中排在欄名2 之前。
    # 對 (a,b): a 在 b 前。 r=1
    # 對 (a,d): a 在 d 前。 r=-1
    # 對 (b,d): b 在 d 前。 r=-1
    # 對 (b,c), (c,d) 被排除。
    
    # 檢查結果長度
    assert len(pairs) == 2
    # 檢查每個對的絕對值
    assert all(abs(r) == 1.0 for _, _, r in pairs)
    # 檢查去重與順序規則
    # 第一個對應該是 a,b 或 a,d 或 b,d 中絕對值最大的。
    # 由於都是 1.0，順序可能取決於實現細節（遍歷順序）。
    # 遍歷 i<j:
    # (a,b) -> 1.0
    # (a,c) -> skip
    # (a,d) -> -1.0
    # (b,c) -> skip
    # (b,d) -> -1.0
    # (c,d) -> skip
    # 列表: [(a,b,1.0), (a,d,-1.0), (b,d,-1.0)]
    # 排序 by abs(r) desc: 所有都是 1.0。Python sort 是穩定的，所以保持原順序。
    assert pairs[0] == ('a', 'b', 1.0)
    assert pairs[1] == ('a', 'd', -1.0)

def test_interpret():
    assert interpret(0.0) == "none"
    assert interpret(0.8) == "strong positive"
    assert interpret(-0.8) == "strong negative"
    assert interpret(0.5) == "moderate positive"
    assert interpret(-0.5) == "moderate negative"
    assert interpret(0.1) == "weak positive"
    assert interpret(-0.1) == "weak negative"

def test_cli_success(tmp_path):
    csv_file = tmp_path / "test_cli.csv"
    csv_file.write_text("a,b\n1,2\n2,4\n3,6\n", encoding="utf-8")
    
    # 執行 CLI
    result = subprocess.run([sys.executable, "main.py", str(csv_file)], capture_output=True, text=True)
    
    assert result.returncode == 0
    lines = result.stdout.strip().split('\n')
    
    # 第一列為欄名標題
    assert lines[0] == "a,b"
    
    # 每列以欄名開頭
    assert lines[1].startswith("a,")
    assert lines[2].startswith("b,")
    
    # 驗證格式：欄名, 數值, 數值
    parts1 = lines[1].split(',')
    assert parts1[0] == 'a'
    float(parts1[1]) # 確保是數值
    float(parts1[2])
    
    parts2 = lines[2].split(',')
    assert parts2[0] == 'b'
    float(parts2[1])
    float(parts2[2])

def test_cli_error(tmp_path):
    # 檔案不存在
    result = subprocess.run([sys.executable, "main.py", "non_existent.csv"], capture_output=True, text=True)
    assert result.returncode != 0
    assert result.stderr.strip() != ""
    assert result.stdout == ""
