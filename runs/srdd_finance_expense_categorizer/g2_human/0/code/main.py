import copy

DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "food": ["restaurant", "lunch", "dinner", "coffee", "grocery"],
    "transportation": ["bus", "taxi", "train", "fuel", "parking"],
    "entertainment": ["movie", "concert", "game", "netflix"],
    "utilities": ["electricity", "water", "internet", "phone"]
}

class Categorizer:
    def __init__(self, categories: dict = None):
        if categories is None:
            self._categories = copy.deepcopy(DEFAULT_CATEGORIES)
        else:
            self._categories = copy.deepcopy(categories)
        self._expenses = []

    def categorize(self, description: str) -> str:
        desc_lower = description.lower()
        for category, keywords in self._categories.items():
            for keyword in keywords:
                if keyword.lower() in desc_lower:
                    return category
        return "other"

    def add_category(self, name: str, keywords: list) -> None:
        stripped_name = name.strip()
        if not stripped_name or stripped_name == "other" or stripped_name in self._categories:
            raise ValueError("Invalid category name")
        self._categories[stripped_name] = keywords

    def add_keyword(self, category: str, keyword: str) -> None:
        if category not in self._categories:
            raise KeyError(f"Category '{category}' does not exist")
        self._categories[category].append(keyword)

    def add_expense(self, description: str, amount: float) -> str:
        if amount <= 0:
            raise ValueError("Amount must be greater than 0")
        category = self.categorize(description)
        self._expenses.append({
            "description": description,
            "amount": amount,
            "category": category
        })
        return category

    def expenses(self) -> list:
        return copy.deepcopy(self._expenses)

    def summary(self) -> dict:
        totals = {}
        for expense in self._expenses:
            cat = expense["category"]
            totals[cat] = totals.get(cat, 0) + expense["amount"]
        return {cat: round(total, 2) for cat, total in totals.items()}

    def top_category(self):
        summary = self.summary()
        if not summary:
            return None
        return max(summary, key=summary.get)

if __name__ == "__main__":
    pass
