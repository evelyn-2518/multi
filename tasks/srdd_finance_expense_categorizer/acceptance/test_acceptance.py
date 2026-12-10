import pytest

from main import DEFAULT_CATEGORIES, Categorizer


def test_default_categories_present():
    for name in ("food", "transportation", "entertainment", "utilities"):
        assert name in DEFAULT_CATEGORIES


@pytest.mark.parametrize("desc,expected", [
    ("Lunch with team", "food"), ("Taxi to airport", "transportation"),
    ("MOVIE tickets", "entertainment"), ("Electricity bill March", "utilities"),
    ("Birthday gift", "other"), ("Weekly Grocery run", "food"),
])
def test_default_categorization(desc, expected):
    assert Categorizer().categorize(desc) == expected


def test_first_matching_category_wins():
    # "coffee"（food）與 "train"（transportation）都出現時，取類別順序較前的 food
    assert Categorizer().categorize("coffee on the train") == "food"


def test_custom_category():
    c = Categorizer()
    c.add_category("health", ["pharmacy", "doctor"])
    assert c.categorize("Pharmacy - vitamins") == "health"
    assert c.categorize("lunch at pharmacy") == "food"   # 預設類別排在自訂類別之前


def test_add_keyword():
    c = Categorizer()
    c.add_category("health", ["pharmacy"])
    c.add_keyword("health", "gym")
    assert c.categorize("Gym membership") == "health"
    c.add_keyword("food", "bakery")
    assert c.categorize("bakery") == "food"


def test_invalid_category_operations():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_category("food", ["x"])
    with pytest.raises(ValueError):
        c.add_category("   ", ["x"])
    with pytest.raises(ValueError):
        c.add_category("other", ["x"])
    with pytest.raises(KeyError):
        c.add_keyword("travel", "hotel")


def test_defaults_not_mutated():
    c = Categorizer()
    c.add_keyword("food", "sushi")
    c.add_category("pets", ["vet"])
    assert "sushi" not in DEFAULT_CATEGORIES["food"]
    assert "pets" not in DEFAULT_CATEGORIES
    custom = {"books": ["novel"]}
    c2 = Categorizer(custom)
    c2.add_keyword("books", "comic")
    assert custom == {"books": ["novel"]}
    assert c2.categorize("lunch") == "other"


def test_add_expense_and_list():
    c = Categorizer()
    assert c.add_expense("Bus card top-up", 20) == "transportation"
    assert c.add_expense("Concert", 55.5) == "entertainment"
    assert c.expenses() == [
        {"description": "Bus card top-up", "amount": 20.0, "category": "transportation"},
        {"description": "Concert", "amount": 55.5, "category": "entertainment"},
    ]


def test_invalid_amount():
    c = Categorizer()
    with pytest.raises(ValueError):
        c.add_expense("Lunch", 0)
    with pytest.raises(ValueError):
        c.add_expense("Lunch", -5)
    assert c.expenses() == []


def test_summary_and_top_category():
    c = Categorizer()
    assert c.summary() == {}
    assert c.top_category() is None
    c.add_expense("lunch", 10.1)
    c.add_expense("dinner", 20.2)
    c.add_expense("fuel", 25)
    c.add_expense("random thing", 3)
    s = c.summary()
    assert s == {"food": pytest.approx(30.3), "transportation": 25.0, "other": 3.0}
    assert c.top_category() == "food"
