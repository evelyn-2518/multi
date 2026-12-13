import copy

DEFAULT_CATEGORIES = {
    "food": ["restaurant", "lunch", "dinner", "coffee", "grocery"],
    "transportation": ["bus", "taxi", "train", "fuel", "parking"],
    "entertainment": ["movie", "concert", "game", "netflix"],
    "utilities": ["electricity", "water", "internet", "phone"]
}

class Categorizer:
    def __init__(self, categories=None):
        if categories is None:
            self._categories = copy.deepcopy(DEFAULT_CATEGORIES)
        else:
            self._categories = copy.deepcopy(categories)
        self._expenses = []

    def categorize(self, description):
        desc_lower = description.lower()
        for category, keywords in self._categories.items():
            for keyword in keywords:
                if keyword.lower() in desc_lower:
                    return category
        return "other"

    def add_category(self, name, keywords):
        if name.strip() == "" or name in self._categories or name == "other":
            raise ValueError("Invalid category name")
        self._categories[name] = list(keywords)

    def add_keyword(self, category, keyword):
        if category not in self._categories:
            raise KeyError(f"Category '{category}' does not exist")
        self._categories[category].append(keyword)

    def add_expense(self, description, amount):
        if amount <= 0:
            raise ValueError("Amount must be greater than 0")
        category = self.categorize(description)
        self._expenses.append({
            "description": description,
            "amount": amount,
            "category": category
        })
        return category

    def expenses(self):
        return [dict(exp) for exp in self._expenses]

    def summary(self):
        totals = {}
        for exp in self._expenses:
            cat = exp["category"]
            if cat not in totals:
                totals[cat] = 0.0
            totals[cat] += exp["amount"]
        return {k: round(v, 2) for k, v in totals.items()}

    def top_category(self):
        if not self._expenses:
            return None
        summary = self.summary()
        max_amount = -1
        top_cat = None
        for cat, amount in summary.items():
            if amount > max_amount:
                max_amount = amount
                top_cat = cat
        return top_cat
