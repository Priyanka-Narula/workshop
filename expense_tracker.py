import argparse
import json
import os
from datetime import datetime

DATA_FILE = "expenses.json"


def load_expenses():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_expenses(expenses):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(expenses, f, indent=2)


def format_indian_currency(value):
    parts = f"{value:.2f}".split(".")
    whole, fraction = parts[0], parts[1]
    sign = ""
    if whole.startswith("-"):
        sign = "-"
        whole = whole[1:]
    if len(whole) <= 3:
        formatted = whole
    else:
        head = whole[-3:]
        tail = whole[:-3]
        groups = []
        while tail:
            groups.append(tail[-2:])
            tail = tail[:-2]
        formatted = ",".join(reversed(groups)) + "," + head
    return f"{sign}₹{formatted}.{fraction}"


def tidy_text(value):
    text = value.strip()
    text = " ".join(text.split())
    return text


def tidy_category(value):
    return " ".join(word.capitalize() for word in tidy_text(value).split()) if value else "Uncategorized"


def parse_date(value):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    raise argparse.ArgumentTypeError(
        "Date must be in YYYY-MM-DD, DD-MM-YYYY, or MM/DD/YYYY format"
    )


def add_expense(amount, description, date, category):
    expenses = load_expenses()
    try:
        value = float(amount)
    except ValueError:
        raise ValueError("Amount must be a number.")

    record = {
        "amount": round(value, 2),
        "description": tidy_text(description),
        "date": date,
        "category": tidy_category(category),
    }
    expenses.append(record)
    save_expenses(expenses)
    print("Expense added:")
    print(f"  Amount: {format_indian_currency(record['amount'])}")
    print(f"  Description: {record['description']}")
    print(f"  Date: {record['date']}")
    print(f"  Category: {record['category']}")


def delete_expense(index):
    expenses = load_expenses()
    if index < 1 or index > len(expenses):
        print(f"Invalid expense number: {index}")
        return
    removed = expenses.pop(index - 1)
    save_expenses(expenses)
    print("Deleted expense:")
    print(
        f"  {removed['date']} - {removed['category']} - {removed['description']} - {format_indian_currency(removed['amount'])}"
    )


def view_expenses():
    expenses = load_expenses()
    if not expenses:
        print("No expenses found.")
        return
    print("Expenses:")
    for idx, expense in enumerate(expenses, start=1):
        print(
            f"{idx}. {expense['date']} - {expense['category']} - {expense['description']} - {format_indian_currency(expense['amount'])}"
        )


def total_spent():
    expenses = load_expenses()
    if not expenses:
        print("No expenses found.")
        return
    total = 0.0
    category_totals = {}
    for expense in expenses:
        amount = expense.get("amount", 0)
        total += amount
        category = expense.get("category", "Uncategorized") or "Uncategorized"
        category_totals[category] = category_totals.get(category, 0.0) + amount

    print(f"Total spent: {format_indian_currency(total)}")
    print("Total by category:")
    for category, amount in sorted(category_totals.items()):
        print(f"  {category}: {format_indian_currency(amount)}")


def interactive_menu():
    print("Personal Expense Tracker")
    print("1. Add expense")
    print("2. View all expenses")
    print("3. Show total spent")
    print("4. Delete an expense")
    print("5. Exit")
    while True:
        choice = input("Choose an option (1-5): ").strip()
        if choice == "1":
            amount = input("Amount: ").strip()
            description = input("Description: ").strip()
            category = input("Category: ").strip()
            date_input = input("Date (YYYY-MM-DD): ").strip()
            try:
                parsed_date = parse_date(date_input)
                add_expense(amount, description, parsed_date, category)
            except Exception as exc:
                print(f"Error: {exc}")
        elif choice == "2":
            view_expenses()
        elif choice == "3":
            total_spent()
        elif choice == "4":
            view_expenses()
            number = input("Expense number to delete: ").strip()
            try:
                delete_expense(int(number))
            except ValueError:
                print("Please enter a valid number.")
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Please select 1, 2, 3, 4, or 5.")


def main():
    parser = argparse.ArgumentParser(description="Personal Expense Tracker")
    subparsers = parser.add_subparsers(dest="command")

    add_parser = subparsers.add_parser("add", help="Add an expense")
    add_parser.add_argument("amount", help="Expense amount")
    add_parser.add_argument("description", help="Expense description")
    add_parser.add_argument("category", nargs="?", default="Uncategorized", help="Expense category")
    add_parser.add_argument("date", type=parse_date, help="Expense date")

    subparsers.add_parser("list", help="View all expenses")
    subparsers.add_parser("total", help="Show total spent")
    delete_parser = subparsers.add_parser("delete", help="Delete an expense")
    delete_parser.add_argument("index", type=int, help="Expense number to delete")

    args = parser.parse_args()

    if args.command == "add":
        add_expense(args.amount, args.description, args.date, args.category)
    elif args.command == "list":
        view_expenses()
    elif args.command == "total":
        total_spent()
    elif args.command == "delete":
        delete_expense(args.index)
    else:
        interactive_menu()


if __name__ == "__main__":
    main()
