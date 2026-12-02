"""
Student Expense Tracker
=======================
A command-line program to:
  1. Capture expenses
  2. Review (view / search / delete) records
  3. Summarize spending (by category and by month)
  4. Check spending against a budget
  5. Keep the data saved in a file (JSON) between runs

Run:  python expense_tracker.py
Needs only Python 3.8+ (no extra libraries).
"""

import csv
import json
import os
from datetime import date, datetime

DATA_FILE = "expenses_data.json"
CURRENCY = "Rs."
CATEGORIES = ["Food", "Travel", "Books", "Rent", "Entertainment",
              "Shopping", "Health", "Other"]
WARN_AT = 80  # warn when this % of the budget is used


# --------------------------------------------------------------------------
# Data storage
# --------------------------------------------------------------------------
def default_data():
    return {"budget": {"monthly": 0.0, "categories": {}}, "expenses": []}


def load_data():
    """Load saved data; start fresh if the file is missing or damaged."""
    if not os.path.exists(DATA_FILE):
        return default_data()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        print("Warning: data file could not be read. Starting with empty data.")
        return default_data()
    data.setdefault("budget", {"monthly": 0.0, "categories": {}})
    data["budget"].setdefault("monthly", 0.0)
    data["budget"].setdefault("categories", {})
    data.setdefault("expenses", [])
    return data


def save_data(data):
    """Write to a temp file first so the data file never gets half-written."""
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, DATA_FILE)


# --------------------------------------------------------------------------
# Input helpers (all input is validated here)
# --------------------------------------------------------------------------
def ask_amount(prompt, allow_zero=False):
    while True:
        raw = input(prompt).strip().replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            print("  Please enter a number, e.g. 250 or 99.50")
            continue
        if value < 0 or (value == 0 and not allow_zero):
            print("  Amount must be greater than 0.")
            continue
        return round(value, 2)


def ask_date(prompt):
    """Accepts YYYY-MM-DD, or blank for today."""
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return date.today().isoformat()
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("  Use the format YYYY-MM-DD (e.g. 2026-12-02), or press Enter for today.")


def ask_category(prompt="Choose category: "):
    for i, c in enumerate(CATEGORIES, 1):
        print(f"  {i}. {c}")
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and 1 <= int(raw) <= len(CATEGORIES):
            return CATEGORIES[int(raw) - 1]
        for c in CATEGORIES:  # allow typing the name too
            if raw.lower() == c.lower():
                return c
        print("  Invalid choice. Enter a number from the list.")


def ask_month(prompt):
    """Returns 'YYYY-MM', or None for blank (meaning: all time)."""
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return None
        if raw.lower() == "now":
            return date.today().strftime("%Y-%m")
        try:
            datetime.strptime(raw, "%Y-%m")
            return raw
        except ValueError:
            print("  Use YYYY-MM (e.g. 2026-12), 'now', or press Enter for all time.")


def money(x):
    return f"{CURRENCY} {x:,.2f}"


# --------------------------------------------------------------------------
# 1. Capture expenses
# --------------------------------------------------------------------------
def next_id(data):
    return max((e["id"] for e in data["expenses"]), default=0) + 1


def add_expense(data):
    print("\n--- Add Expense ---")
    amount = ask_amount("Amount: ")
    category = ask_category()
    description = input("Description (optional): ").strip() or "-"
    when = ask_date("Date YYYY-MM-DD (Enter = today): ")

    data["expenses"].append({
        "id": next_id(data),
        "date": when,
        "amount": amount,
        "category": category,
        "description": description,
    })
    save_data(data)
    print(f"Saved: {money(amount)} on {category} ({when})")
    # Instant feedback if this pushes the month over budget
    check_after_add(data, when[:7], category)


def check_after_add(data, month, category):
    if month != date.today().strftime("%Y-%m"):
        return
    monthly = data["budget"]["monthly"]
    if monthly > 0:
        spent = spent_in(data, month)
        pct = spent / monthly * 100
        if pct >= 100:
            print(f"  !! Monthly budget exceeded: {money(spent)} of {money(monthly)}")
        elif pct >= WARN_AT:
            print(f"  ! Heads up: {pct:.0f}% of your monthly budget is used.")
    limit = data["budget"]["categories"].get(category, 0)
    if limit > 0:
        cat_spent = spent_in(data, month, category)
        if cat_spent > limit:
            print(f"  !! {category} limit exceeded: {money(cat_spent)} of {money(limit)}")


# --------------------------------------------------------------------------
# 2. Review records
# --------------------------------------------------------------------------
def print_table(expenses):
    if not expenses:
        print("  (no records)")
        return
    print(f"\n{'ID':<5}{'Date':<12}{'Category':<15}{'Amount':>14}  Description")
    print("-" * 66)
    for e in expenses:
        print(f"{e['id']:<5}{e['date']:<12}{e['category']:<15}"
              f"{e['amount']:>14,.2f}  {e['description']}")
    print("-" * 66)
    print(f"{'Total':<32}{sum(e['amount'] for e in expenses):>14,.2f}")


def sorted_expenses(expenses):
    return sorted(expenses, key=lambda e: (e["date"], e["id"]), reverse=True)


def view_all(data):
    print("\n--- All Expenses (newest first) ---")
    print_table(sorted_expenses(data["expenses"]))


def search_expenses(data):
    print("\n--- Search / Filter ---")
    print("  1. By category")
    print("  2. By month")
    print("  3. By keyword in description")
    choice = input("Choose: ").strip()
    results = data["expenses"]
    if choice == "1":
        cat = ask_category()
        results = [e for e in results if e["category"] == cat]
    elif choice == "2":
        month = ask_month("Month (YYYY-MM or 'now'): ")
        if month:
            results = [e for e in results if e["date"].startswith(month)]
    elif choice == "3":
        word = input("Keyword: ").strip().lower()
        results = [e for e in results if word in e["description"].lower()]
    else:
        print("Invalid choice.")
        return
    print_table(sorted_expenses(results))


def delete_expense(data):
    print("\n--- Delete Expense ---")
    view_all(data)
    raw = input("Enter ID to delete (Enter to cancel): ").strip()
    if not raw.isdigit():
        print("Cancelled.")
        return
    target = int(raw)
    for e in data["expenses"]:
        if e["id"] == target:
            if input(f"Delete '{e['description']}' {money(e['amount'])}? (y/n): ").lower() == "y":
                data["expenses"].remove(e)
                save_data(data)
                print("Deleted.")
            else:
                print("Cancelled.")
            return
    print("No expense with that ID.")


# --------------------------------------------------------------------------
# 3. Summaries
# --------------------------------------------------------------------------
def spent_in(data, month=None, category=None):
    total = 0.0
    for e in data["expenses"]:
        if month and not e["date"].startswith(month):
            continue
        if category and e["category"] != category:
            continue
        total += e["amount"]
    return total


def summary(data):
    print("\n--- Spending Summary ---")
    month = ask_month("Month (YYYY-MM, 'now', or Enter for all time): ")
    items = [e for e in data["expenses"] if not month or e["date"].startswith(month)]
    label = month if month else "All time"

    if not items:
        print(f"No expenses for {label}.")
        return

    total = sum(e["amount"] for e in items)
    biggest = max(items, key=lambda e: e["amount"])
    print(f"\nPeriod        : {label}")
    print(f"Transactions  : {len(items)}")
    print(f"Total spent   : {money(total)}")
    print(f"Average       : {money(total / len(items))}")
    print(f"Largest       : {money(biggest['amount'])} ({biggest['category']}, {biggest['description']})")

    # By category
    by_cat = {}
    for e in items:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]
    print("\nBy category:")
    for cat, amt in sorted(by_cat.items(), key=lambda kv: kv[1], reverse=True):
        pct = amt / total * 100
        print(f"  {cat:<15}{amt:>12,.2f}  {pct:5.1f}%  {'#' * int(pct / 4)}")

    # By month (only useful when looking at all time)
    if not month:
        by_month = {}
        for e in items:
            by_month[e["date"][:7]] = by_month.get(e["date"][:7], 0) + e["amount"]
        print("\nBy month:")
        for m in sorted(by_month):
            print(f"  {m}   {by_month[m]:>12,.2f}")


# --------------------------------------------------------------------------
# 4. Budget
# --------------------------------------------------------------------------
def set_budget(data):
    print("\n--- Set Budget ---")
    print("  1. Overall monthly budget")
    print("  2. Category limit (monthly)")
    print("  3. Clear a category limit")
    choice = input("Choose: ").strip()
    if choice == "1":
        data["budget"]["monthly"] = ask_amount("Monthly budget (0 to remove): ", allow_zero=True)
        print(f"Monthly budget set to {money(data['budget']['monthly'])}")
    elif choice == "2":
        cat = ask_category()
        limit = ask_amount(f"Monthly limit for {cat}: ")
        data["budget"]["categories"][cat] = limit
        print(f"{cat} limit set to {money(limit)}")
    elif choice == "3":
        cat = ask_category()
        if data["budget"]["categories"].pop(cat, None) is not None:
            print(f"{cat} limit removed.")
        else:
            print(f"No limit was set for {cat}.")
    else:
        print("Invalid choice.")
        return
    save_data(data)


def budget_bar(pct, width=30):
    filled = min(width, int(width * pct / 100))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def check_budget(data):
    month = date.today().strftime("%Y-%m")
    print(f"\n--- Budget Check ({month}) ---")
    monthly = data["budget"]["monthly"]
    spent = spent_in(data, month)

    if monthly <= 0:
        print(f"No overall budget set. Spent this month: {money(spent)}")
    else:
        pct = spent / monthly * 100
        remaining = monthly - spent
        print(f"Budget : {money(monthly)}")
        print(f"Spent  : {money(spent)}  ({pct:.1f}%)")
        print(budget_bar(pct))
        if remaining >= 0:
            print(f"Remaining: {money(remaining)}")
            today = date.today()
            if today.month == 12:
                days_in_month = 31
            else:
                days_in_month = (date(today.year, today.month + 1, 1) - date(today.year, today.month, 1)).days
            days_left = days_in_month - today.day + 1
            print(f"Safe to spend per day for the rest of the month: {money(remaining / days_left)}")
        else:
            print(f"OVER BUDGET by {money(-remaining)}")
        if pct >= 100:
            print("Status: EXCEEDED")
        elif pct >= WARN_AT:
            print("Status: WARNING - close to the limit")
        else:
            print("Status: On track")

    limits = data["budget"]["categories"]
    if limits:
        print("\nCategory limits:")
        for cat, limit in limits.items():
            cs = spent_in(data, month, cat)
            pct = cs / limit * 100
            flag = "EXCEEDED" if pct >= 100 else ("warning" if pct >= WARN_AT else "ok")
            print(f"  {cat:<15}{cs:>10,.2f} / {limit:>10,.2f}  {pct:5.1f}%  {flag}")


# --------------------------------------------------------------------------
# Bonus: export to CSV
# --------------------------------------------------------------------------
def export_csv(data):
    if not data["expenses"]:
        print("Nothing to export.")
        return
    name = f"expenses_export_{date.today().isoformat()}.csv"
    with open(name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "date", "category", "amount", "description"])
        for e in sorted(data["expenses"], key=lambda e: (e["date"], e["id"])):
            writer.writerow([e["id"], e["date"], e["category"], e["amount"], e["description"]])
    print(f"Exported {len(data['expenses'])} records to {name}")


# --------------------------------------------------------------------------
# Main menu
# --------------------------------------------------------------------------
MENU = """
========== STUDENT EXPENSE TRACKER ==========
  1. Add expense
  2. View all expenses
  3. Search / filter expenses
  4. Delete an expense
  5. Spending summary
  6. Set budget
  7. Check budget
  8. Export to CSV
  0. Exit
============================================="""


def main():
    data = load_data()
    actions = {
        "1": add_expense,
        "2": view_all,
        "3": search_expenses,
        "4": delete_expense,
        "5": summary,
        "6": set_budget,
        "7": check_budget,
        "8": export_csv,
    }
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "0":
            save_data(data)
            print("Data saved. Goodbye!")
            break
        action = actions.get(choice)
        if action:
            action(data)
        else:
            print("Invalid option, try again.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting. Your saved data is safe.")