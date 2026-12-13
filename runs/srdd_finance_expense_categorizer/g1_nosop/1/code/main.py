import sys
import argparse
from typing import Dict, List, Optional, Union

DEFAULT_CATEGORIES: Dict[str, List[str]] = {
    "food": ["restaurant", "lunch", "dinner", "coffee", "grocery"],
    "transportation": ["bus", "taxi", "train", "fuel", "parking"],
    "entertainment": ["movie", "concert", "game", "netflix"],
    "utilities": ["electricity", "water", "internet", "phone"],
}


class Categorizer:
    def __init__(self, categories: Optional[Dict[str, List[str]]] = None):
        if categories is None:
            self._categories = {k: list(v) for k, v in DEFAULT_CATEGORIES.items()}
        else:
            self._categories = {k: list(v) for k, v in categories.items()}
        self._expenses: List[Dict[str, Union[str, float]]] = []

    def categorize(self, description: str) -> str:
        desc_lower = description.lower()
        for cat, keywords in self._categories.items():
            for kw in keywords:
                if kw.lower() in desc_lower:
                    return cat
        return "other"

    def add_category(self, name: str, keywords: List[str]) -> None:
        name = name.strip()
        if not name or name == "other" or name in self._categories:
            raise ValueError(f"Invalid category name: {name}")
        self._categories[name] = list(keywords)

    def add_keyword(self, category: str, keyword: str) -> None:
        if category not in self._categories:
            raise KeyError(f"Category not found: {category}")
        if keyword not in self._categories[category]:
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

    def expenses(self) -> List[Dict[str, Union[str, float]]]:
        return list(self._expenses)

    def summary(self) -> Dict[str, float]:
        totals = {}
        for exp in self._expenses:
            cat = exp["category"]
            totals[cat] = totals.get(cat, 0) + exp["amount"]
        return {cat: round(amt, 2) for cat, amt in totals.items()}

    def top_category(self) -> Optional[str]:
        if not self._expenses:
            return None
        totals = self.summary()
        return max(totals, key=totals.get)


def main():
    parser = argparse.ArgumentParser(description="Expense Categorizer")
    parser.add_argument("--description", type=str, help="Expense description")
    parser.add_argument("--amount", type=float, help="Expense amount")
    parser.add_argument("--category", type=str, help="Custom category name")
    parser.add_argument("--keywords", type=str, nargs="+", help="Keywords for custom category")
    parser.add_argument("--add-keyword", type=str, nargs=2, metavar=("CATEGORY", "KEYWORD"), help="Add keyword to category")
    parser.add_argument("--summary", action="store_true", help="Show summary")
    parser.add_argument("--top", action="store_true", help="Show top category")
    
    args = parser.parse_args()
    
    cat = Categorizer()
    
    if args.category and args.keywords:
        cat.add_category(args.category, args.keywords)
        print(f"Added category: {args.category}")
    
    if args.add_keyword:
        cat.add_keyword(args.add_keyword[0], args.add_keyword[1])
        print(f"Added keyword: {args.add_keyword[1]} to {args.add_keyword[0]}")
    
    if args.description and args.amount is not None:
        result = cat.add_expense(args.description, args.amount)
        print(f"Expense categorized as: {result}")
    
    if args.summary:
        print("Summary:")
        for cat_name, amount in cat.summary().items():
            print(f"  {cat_name}: ${amount:.2f}")
    
    if args.top:
        top = cat.top_category()
        if top:
            print(f"Top category: {top}")
        else:
            print("No expenses recorded.")

if __name__ == "__main__":
    main()
