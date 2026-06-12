import argparse
import csv
import os
import re
import sys
import urllib.request
from datetime import datetime

DEFAULT_INPUT = "orders.csv"
DEFAULT_OUTPUT = "clean_orders.csv"

DATE_PATTERNS = [
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%m-%d-%Y",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
    "%d.%m.%Y",
    "%m.%d.%Y",
    "%B %d %Y",
    "%b %d %Y",
    "%d %B %Y",
    "%d %b %Y",
    "%Y.%m.%d",
]

NAME_KEYS = ["name", "customer", "buyer", "client", "contact"]
AMOUNT_KEYS = ["amount", "price", "total", "value", "cost", "order_value", "order_total"]
DATE_KEYS = ["date", "order_date", "ordered", "ship_date", "shipping_date"]


def download_csv(url):
    with urllib.request.urlopen(url, timeout=15) as response:
        text = response.read().decode("utf-8", errors="replace")
        return text.splitlines()


def read_csv(source):
    if source.startswith("http://") or source.startswith("https://"):
        lines = download_csv(source)
        return csv.DictReader(lines)
    if not os.path.exists(source):
        raise FileNotFoundError(f"Input file not found: {source}")
    with open(source, "r", encoding="utf-8", errors="replace", newline="") as f:
        return csv.DictReader(f)


def normalize_text(value):
    text = value.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def tidy_name(value):
    value = normalize_text(value)
    if not value:
        return ""
    parts = [part.capitalize() for part in value.split()]
    return " ".join(parts)


def normalize_amount(value):
    text = normalize_text(value)
    if not text:
        return ""
    text = text.replace("$", "")
    text = text.replace("£", "")
    text = text.replace("€", "")
    text = text.replace("₹", "")
    text = text.replace("¥", "")
    text = text.replace(",", "")
    text = text.replace(" ", "")
    text = text.replace("(", "-")
    text = text.replace(")", "")
    try:
        value = float(text)
        return f"{value:.2f}"
    except ValueError:
        return text


def normalize_date(value):
    text = normalize_text(value)
    if not text:
        return ""
    text = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", text, flags=re.IGNORECASE)
    text = text.replace(".", "-")
    text = text.replace("/", "-")
    text = re.sub(r"\s+", " ", text)
    for pattern in DATE_PATTERNS:
        try:
            parsed = datetime.strptime(text, pattern)
            return parsed.date().isoformat()
        except ValueError:
            continue
    try:
        from dateutil.parser import parse

        parsed = parse(text, dayfirst=False)
        return parsed.date().isoformat()
    except Exception:
        pass
    return text


def is_date_field(name):
    lower = name.lower()
    return any(key in lower for key in DATE_KEYS)


def is_amount_field(name):
    lower = name.lower()
    return any(key in lower for key in AMOUNT_KEYS)


def is_name_field(name):
    lower = name.lower()
    return any(key in lower for key in NAME_KEYS)


def clean_row(row, fieldnames):
    cleaned = {}
    for field in fieldnames:
        raw = row.get(field, "")
        if raw is None:
            raw = ""
        if is_date_field(field):
            cleaned[field] = normalize_date(raw)
        elif is_amount_field(field):
            cleaned[field] = normalize_amount(raw)
        elif is_name_field(field):
            cleaned[field] = tidy_name(raw)
        else:
            cleaned[field] = normalize_text(raw)
    return cleaned


def find_amount_field(fieldnames):
    for field in fieldnames:
        if is_amount_field(field):
            return field
    return None


def write_clean_csv(rows, fieldnames, output_path):
    with open(output_path, "w", encoding="utf-8", newline="") as out_file:
        writer = csv.DictWriter(out_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows, amount_field):
    total = 0.0
    count = 0
    for row in rows:
        count += 1
        if amount_field:
            raw = row.get(amount_field, "")
            try:
                total += float(raw)
            except ValueError:
                pass
    return total, count


def main():
    parser = argparse.ArgumentParser(description="Clean orders and print a report.")
    parser.add_argument("input", nargs="?", default=DEFAULT_INPUT, help="Input CSV file path or URL")
    parser.add_argument("--output", "-o", default=DEFAULT_OUTPUT, help="Output cleaned CSV file")
    args = parser.parse_args()

    try:
        reader = read_csv(args.input)
    except Exception as exc:
        print(f"Error reading input: {exc}")
        sys.exit(1)

    if reader.fieldnames is None:
        print("Could not detect CSV headers.")
        sys.exit(1)

    fieldnames = [name.strip() for name in reader.fieldnames]
    cleaned_rows = [clean_row(row, fieldnames) for row in reader]
    amount_field = find_amount_field(fieldnames)
    total, count = summarize(cleaned_rows, amount_field)

    try:
        write_clean_csv(cleaned_rows, fieldnames, args.output)
    except Exception as exc:
        print(f"Error writing output: {exc}")
        sys.exit(1)

    print(f"Cleaned orders written to: {args.output}")
    print(f"Number of orders: {count}")
    if amount_field:
        print(f"Total order value ({amount_field}): ${total:.2f}")
    else:
        print("No amount column could be identified to calculate total order value.")


if __name__ == "__main__":
    main()
