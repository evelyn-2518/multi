import pytest
from main import Categorizer, DEFAULT_CATEGORIES

def test_categorize_case_and_order():
    c = Categorizer()
    assert c.categorize("Coffee") == "food"
    assert c.categorize("Bus to work") == "transportation"
    assert c.categorize("Taxi") == "transportation"
    assert c.categorize("Unknown item") == "other"
    # Order check: food comes before transportation in DEFAULT_CATEGORIES
    # If a description matches both, it should return the first one in dict order.
    # Let's add a custom category that matches "bus" but is added later? No, custom is after defaults.
    # Let's verify priority: "food" is first. "restaurant" is in food. "bus" is in transportation.
    # Description "restaurant bus" -> contains "restaurant" (food) and "bus" (transportation).
    # Should return "food" because food is iterated first.
    assert c.categorize("restaurant bus") == "food"

def test_add_category_errors():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("   ", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("food", ["kw"])
    with pytest.raises(ValueError):
        c.add_category("other", ["kw"])

def test_add_keyword_error():
    c = Categorizer()
    with pytest.raises(KeyError):
        c.add_keyword("nonexistent", "kw")

def test_add_expense_amount_check():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("coffee", 0)
    with pytest.raises(ValueError):
        c.add_expense("coffee", -1.0)

def test_expenses_content_and_order():
    c = Categorizer()
    c.add_expense("lunch", 10.0)
    c.add_expense("taxi", 5.0)
    exps = c.expenses()
    assert len(exps) == 2
    assert exps[0] == {"description": "lunch", "amount": 10.0, "category": "food"}
    assert exps[1] == {"description": "taxi", "amount": 5.0, "category": "transportation"}

def test_summary_rounding():
    c = Categorizer()
    c.add_expense("coffee", 1.005)
    c.add_expense("bus", 2.005)
    s = c.summary()
    # Python's round uses banker's rounding. 
    # round(1.005, 2) might be 1.0 or 1.01 depending on float representation.
    # Let's use clearer numbers.
    c2 = Categorizer()
    c2.add_expense("coffee", 1.234)
    c2.add_expense("bus", 5.678)
    s2 = c2.summary()
    assert s2["food"] == 1.23
    assert s2["transportation"] == 5.68

def test_top_category_none_and_max():
    c = Categorizer()
    assert c.top_category() is None
    c.add_expense("coffee", 10.0)
    c.add_expense("bus", 20.0)
    assert c.top_category() == "transportation"
    c.add_expense("movie", 5.0)
    assert c.top_category() == "transportation"

def test_default_categories_not_modified():
    original = {k: list(v) for k, v in DEFAULT_CATEGORIES.items()}
    c = Categorizer()
    c.add_keyword("food", "new_keyword")
    c.add_category("custom", ["kw"])
    assert DEFAULT_CATEGORIES == original
    assert "new_keyword" not in DEFAULT_CATEGORIES["food"]
    assert "custom" not in DEFAULT_CATEGORIES

def test_custom_category_order():
    # Custom categories should be checked after default ones
    c = Categorizer()
    c.add_category("custom", ["bus"])
    # "bus" is in transportation (default) and custom (added later).
    # Transportation should be returned first.
    assert c.categorize("bus") == "transportation"
    
    # Now, let's make a keyword that is unique to custom
    c.add_category("unique", ["special"])
    assert c.categorize("special") == "unique"

def test_init_with_custom_categories():
    custom_cats = {"my_cat": ["my_kw"]}
    c = Categorizer(custom_cats)
    assert c.categorize("my_kw") == "my_cat"
    assert c.categorize("coffee") == "other" # default food not present
