import pytest
from main import DEFAULT_CATEGORIES, Categorizer

def test_default_categories_content_and_order():
    assert list(DEFAULT_CATEGORIES.keys()) == ["food", "transportation", "entertainment", "utilities"]
    assert DEFAULT_CATEGORIES["food"] == ["restaurant", "lunch", "dinner", "coffee", "grocery"]
    assert DEFAULT_CATEGORIES["transportation"] == ["bus", "taxi", "train", "fuel", "parking"]
    assert DEFAULT_CATEGORIES["entertainment"] == ["movie", "concert", "game", "netflix"]
    assert DEFAULT_CATEGORIES["utilities"] == ["electricity", "water", "internet", "phone"]

def test_init_isolation():
    c1 = Categorizer()
    c1.add_keyword("food", "pizza")
    assert "pizza" not in DEFAULT_CATEGORIES["food"]
    
    custom = {"cat1": ["kw1"]}
    c2 = Categorizer(custom)
    c2.add_keyword("cat1", "kw2")
    assert custom == {"cat1": ["kw1"]}

def test_categorize():
    c = Categorizer()
    assert c.categorize("Lunch at restaurant") == "food"
    assert c.categorize("BUYING FUEL") == "transportation"
    assert c.categorize("unknown item") == "other"
    
    c.add_category("custom", ["special"])
    assert c.categorize("special item") == "custom"
    # Order: default first
    assert c.categorize("coffee and special") == "food"

def test_add_category_errors():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("  ", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("other", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("food", ["kw"])

def test_add_keyword():
    c = Categorizer()
    with pytest.raises(KeyError):
        c.add_keyword("nonexistent", "kw")
    c.add_keyword("food", "pizza")
    assert c.categorize("pizza") == "food"

def test_add_expense():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("lunch", 0)
    with pytest.raises(ValueError):
        c.add_expense("lunch", -1)
    
    cat = c.add_expense("lunch", 10.5)
    assert cat == "food"
    assert c.expenses() == [{"description": "lunch", "amount": 10.5, "category": "food"}]

def test_summary():
    c = Categorizer()
    c.add_expense("lunch", 10.111)
    c.add_expense("dinner", 10.222)
    c.add_expense("bus", 5.0)
    
    s = c.summary()
    assert s["food"] == 20.33
    assert s["transportation"] == 5.0
    assert "entertainment" not in s
    assert "utilities" not in s

def test_top_category():
    c = Categorizer()
    assert c.top_category() is None
    
    c.add_expense("lunch", 100)
    c.add_expense("bus", 50)
    assert c.top_category() == "food"
