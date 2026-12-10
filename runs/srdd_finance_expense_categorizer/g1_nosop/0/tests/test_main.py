import pytest
from main import Categorizer, DEFAULT_CATEGORIES

def test_init_default():
    c = Categorizer()
    assert "food" in c._categories
    assert "restaurant" in c._categories["food"]

def test_init_custom_no_mutate():
    custom = {"cat1": ["kw1"]}
    c = Categorizer(custom)
    c.add_keyword("cat1", "kw2")
    assert "kw2" not in custom["cat1"]
    assert DEFAULT_CATEGORIES["food"][0] == "restaurant"

def test_categorize_match():
    c = Categorizer()
    assert c.categorize("Lunch at restaurant") == "food"
    assert c.categorize("BUYING FUEL") == "transportation"
    assert c.categorize("unknown item") == "other"

def test_categorize_order():
    c = Categorizer()
    c.add_category("new", ["coffee"])
    assert c.categorize("coffee") == "food" # food is before new

def test_add_category_errors():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("  ", [])
    with pytest.raises(ValueError):
        c.add_category("food", [])
    with pytest.raises(ValueError):
        c.add_category("other", [])

def test_add_keyword_error():
    c = Categorizer()
    with pytest.raises(KeyError):
        c.add_keyword("nonexist", "kw")

def test_add_expense_valid():
    c = Categorizer()
    cat = c.add_expense("taxi ride", 10.5)
    assert cat == "transportation"
    exps = c.expenses()
    assert len(exps) == 1
    assert exps[0]["amount"] == 10.5

def test_add_expense_invalid_amount():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("taxi", 0)
    with pytest.raises(ValueError):
        c.add_expense("taxi", -5)

def test_summary_and_top():
    c = Categorizer()
    c.add_expense("bus", 10.0)
    c.add_expense("bus", 20.0)
    c.add_expense("movie", 15.0)
    
    s = c.summary()
    assert s["transportation"] == 30.0
    assert s["entertainment"] == 15.0
    assert c.top_category() == "transportation"

def test_top_category_empty():
    c = Categorizer()
    assert c.top_category() is None

def test_rounding():
    c = Categorizer()
    c.add_expense("bus", 10.005)
    s = c.summary()
    assert s["transportation"] == 10.01
