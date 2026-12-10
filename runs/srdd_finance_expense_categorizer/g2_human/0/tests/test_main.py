import pytest
from main import Categorizer, DEFAULT_CATEGORIES

def test_init_isolation():
    c1 = Categorizer()
    c1.add_keyword("food", "new_keyword")
    assert "new_keyword" not in DEFAULT_CATEGORIES["food"]
    
    custom = {"test": ["kw"]}
    c2 = Categorizer(custom)
    c2.add_keyword("test", "another")
    assert "another" not in custom["test"]

def test_categorize_default_and_case_insensitive():
    c = Categorizer()
    assert c.categorize("Lunch at restaurant") == "food"
    assert c.categorize("Random Thing") == "other"
    assert c.categorize("BUS fare") == "transportation"

def test_categorize_custom_order():
    c = Categorizer()
    c.add_category("travel", ["plane"])
    # "plane" matches custom, but if it matched default first, order matters.
    # Let's add a keyword to custom that might conflict or just check custom works.
    assert c.categorize("plane ticket") == "travel"
    # Ensure default still works
    assert c.categorize("lunch") == "food"

def test_add_category_errors():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("   ", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("other", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("food", ["kw"]) # Already exists

def test_add_keyword_errors():
    c = Categorizer()
    with pytest.raises(KeyError):
        c.add_keyword("non_existent", "kw")
    c.add_keyword("food", "snack")
    assert "snack" in c._categories["food"]

def test_add_expense_and_expenses():
    c = Categorizer()
    cat1 = c.add_expense("lunch", 10.5)
    cat2 = c.add_expense("taxi", 20.0)
    assert cat1 == "food"
    assert cat2 == "transportation"
    
    exps = c.expenses()
    assert len(exps) == 2
    assert exps[0] == {"description": "lunch", "amount": 10.5, "category": "food"}
    assert exps[1] == {"description": "taxi", "amount": 20.0, "category": "transportation"}

def test_add_expense_invalid_amount():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("lunch", 0)
    with pytest.raises(ValueError):
        c.add_expense("lunch", -1.0)

def test_summary():
    c = Categorizer()
    c.add_expense("lunch", 10.125)
    c.add_expense("dinner", 10.125)
    c.add_expense("bus", 5.0)
    
    s = c.summary()
    assert s["food"] == 20.25 # 10.125 + 10.125 = 20.25
    assert s["transportation"] == 5.0
    assert "other" not in s
    assert "entertainment" not in s

def test_top_category():
    c = Categorizer()
    assert c.top_category() is None
    
    c.add_expense("lunch", 10.0)
    c.add_expense("bus", 20.0)
    assert c.top_category() == "transportation"
    
    c.add_expense("dinner", 15.0)
    # food total: 25.0, transport: 20.0
    assert c.top_category() == "food"
