import pytest
from main import DEFAULT_CATEGORIES, Categorizer

def test_default_categories_copy():
    cat = Categorizer()
    cat.add_keyword("food", "pizza")
    assert "pizza" not in DEFAULT_CATEGORIES["food"]

def test_categorize_food():
    cat = Categorizer()
    assert cat.categorize("Lunch at restaurant") == "food"
    assert cat.categorize("Coffee") == "food"

def test_categorize_transportation():
    cat = Categorizer()
    assert cat.categorize("Taxi ride") == "transportation"
    assert cat.categorize("Fuel") == "transportation"

def test_categorize_other():
    cat = Categorizer()
    assert cat.categorize("Unknown expense") == "other"

def test_add_category_valid():
    cat = Categorizer()
    cat.add_category("health", ["gym", "doctor"])
    assert cat.categorize("Gym membership") == "health"

def test_add_category_invalid():
    cat = Categorizer()
    with pytest.raises(ValueError):
        cat.add_category("", ["a"])
    with pytest.raises(ValueError):
        cat.add_category("food", ["a"])
    with pytest.raises(ValueError):
        cat.add_category("other", ["a"])

def test_add_keyword():
    cat = Categorizer()
    cat.add_keyword("food", "pizza")
    assert cat.categorize("Pizza") == "food"
    with pytest.raises(KeyError):
        cat.add_keyword("nonexistent", "a")

def test_add_expense_valid():
    cat = Categorizer()
    result = cat.add_expense("Lunch", 10.5)
    assert result == "food"
    assert cat.expenses()[0] == {"description": "Lunch", "amount": 10.5, "category": "food"}

def test_add_expense_invalid_amount():
    cat = Categorizer()
    with pytest.raises(ValueError):
        cat.add_expense("Lunch", 0)
    with pytest.raises(ValueError):
        cat.add_expense("Lunch", -5)

def test_summary_and_top():
    cat = Categorizer()
    cat.add_expense("Lunch", 10.0)
    cat.add_expense("Dinner", 20.0)
    cat.add_expense("Taxi", 15.5)
    
    summary = cat.summary()
    assert summary == {"food": 30.0, "transportation": 15.5}
    assert cat.top_category() == "food"

def test_top_category_empty():
    cat = Categorizer()
    assert cat.top_category() is None
