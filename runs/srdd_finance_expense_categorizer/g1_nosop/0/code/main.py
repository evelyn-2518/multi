import argparse
import copy
import json
import sys
from typing import Optional, Dict, List

DEFAULT_CATEGORIES: Dict[str, List[str]] = {
    "food": ["restaurant", "lunch", "dinner", "coffee", "grocery"],
    "transportation": ["bus", "taxi", "train", "fuel", "parking"],
    "entertainment": ["movie", "concert", "game", "netflix"],
    "utilities": ["electricity", "water", "internet", "phone"]
}

class Categorizer:
    def __init__(self, categories: Optional[Dict[str, List[str]]] = None):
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

    def add_category(self, name: str, keywords: List[str]) -> None:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Category name cannot be empty")
        if clean_name == "other":
            raise ValueError("Cannot use 'other' as a category name")
        if clean_name in self._categories:
            raise ValueError(f"Category '{clean_name}' already exists")
        self._categories[clean_name] = list(keywords)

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

    def expenses(self) -> List[Dict]:
        return copy.deepcopy(self._expenses)

    def summary(self) -> Dict[str, float]:
        totals = {}
        for exp in self._expenses:
            cat = exp["category"]
            totals[cat] = totals.get(cat, 0) + exp["amount"]
        return {k: round(v, 2) for k, v in totals.items()}

    def top_category(self) -> Optional[str]:
        if not self._expenses:
            return None
        s = self.summary()
        return max(s, key=s.get)

def main():
    parser = argparse.ArgumentParser(description="Expense Categorizer")
    parser.add_argument("--init", action="store_true", help="Initialize with default categories")
    parser.add_argument("--expense", nargs=2, metavar=("DESC", "AMOUNT"), help="Add an expense")
    parser.add_argument("--summary", action="store_true", help="Show summary")
    parser.add_argument("--top", action="store_true", help="Show top category")
    parser.add_argument("--add-cat", nargs=2, metavar=("NAME", "KEYWORDS"), help="Add a category (comma-separated keywords)")
    parser.add_argument("--add-kw", nargs=2, metavar=("CAT", "KW"), help="Add a keyword to a category")
    
    args = parser.parse_args()
    
    cat = Categorizer()
    
    if args.add_cat:
        name, kws = args.add_cat
        cat.add_category(name, kws.split(","))
        print(f"Category '{name.strip()}' added.")
        
    if args.add_kw:
        c, k = args.add_kw
        cat.add_keyword(c, k)
        print(f"Keyword '{k}' added to '{c}'.")

    if args.expense:
        desc, amt_str = args.expense
        try:
            amt = float(amt_str)
        except ValueError:
            print("Invalid amount.")
            sys.exit(1)
        c = cat.add_expense(desc, amt)
        print(f"Expense '{desc}' categorized as '{c}'.")

    if args.summary:
        print(json.dumps(cat.summary(), indent=2))
        
    if args.top:
        top = cat.top_category()
        print(f"Top category: {top}")

if __name__ == "__main__":
    main()
