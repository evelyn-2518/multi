import pytest
from main import DEFAULT_CATEGORIES, Categorizer

def test_default_categories_integrity():
    c = Categorizer()
    c.add_keyword("food", "pizza")
    assert "pizza" not in DEFAULT_CATEGORIES["food"]

def test_categorize_logic():
    c = Categorizer()
    assert c.categorize("Lunch at cafe") == "food"
    assert c.categorize("Taxi ride") == "transportation"
    assert c.categorize("Unknown item") == "other"

def test_add_category_errors():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("   ", [])
    with pytest.raises(ValueError):
        c.add_category("other", [])
    with pytest.raises(ValueError):
        c.add_category("food", [])
    c.add_category("shopping", ["mall"])
    assert c.categorize("visit mall") == "shopping"

def test_add_keyword_errors():
    c = Categorizer()
    with pytest.raises(KeyError):
        c.add_keyword("nonexistent", "key")
    c.add_keyword("food", "breakfast")
    assert c.categorize("eat breakfast") == "food"

def test_add_expense_and_expenses():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("bad", -1)
    with pytest.raises(ValueError):
        c.add_expense("zero", 0)
    
    cat = c.add_expense("coffee", 5.0)
    assert cat == "food"
    
    exps = c.expenses()
    assert len(exps) == 1
    assert exps[0] == {"description": "coffee", "amount": 5.0, "category": "food"}

def test_summary_and_top_category():
    c = Categorizer()
    c.add_expense("bus", 10.0)
    c.add_expense("taxi", 20.0)
    c.add_expense("movie", 15.0)
    
    summary = c.summary()
    assert summary["transportation"] == 30.0
    assert summary["entertainment"] == 15.0
    assert "food" not in summary
    
    assert c.top_category() == "transportation"

def test_top_category_empty():
    c = Categorizer()
    assert c.top_category() is None
