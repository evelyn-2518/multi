import copy

DEFAULT_CATEGORIES = {
    "food": ["restaurant", "lunch", "dinner", "coffee", "grocery"],
    "transportation": ["bus", "taxi", "train", "fuel", "parking"],
    "entertainment": ["movie", "concert", "game", "netflix"],
    "utilities": ["electricity", "water", "internet", "phone"],
}


class Categorizer:
    def __init__(self, categories=None):
        self._categories = copy.deepcopy(DEFAULT_CATEGORIES if categories is None else categories)
        self._expenses = []

    def categorize(self, description):
        text = description.lower()
        for name, keywords in self._categories.items():
            if any(k.lower() in text for k in keywords):
                return name
        return "other"

    def add_category(self, name, keywords):
        name = name.strip()
        if not name or name == "other" or name in self._categories:
            raise ValueError(f"invalid or duplicate category: {name!r}")
        self._categories[name] = list(keywords)

    def add_keyword(self, category, keyword):
        if category not in self._categories:
            raise KeyError(category)
        self._categories[category].append(keyword)

    def add_expense(self, description, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        category = self.categorize(description)
        self._expenses.append({"description": description, "amount": float(amount), "category": category})
        return category

    def expenses(self):
        return [dict(e) for e in self._expenses]

    def summary(self):
        totals = {}
        for e in self._expenses:
            totals[e["category"]] = totals.get(e["category"], 0.0) + e["amount"]
        return {k: round(v, 2) for k, v in totals.items()}

    def top_category(self):
        totals = self.summary()
        if not totals:
            return None
        return max(totals, key=totals.get)
