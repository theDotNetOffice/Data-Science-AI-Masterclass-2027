"""Lecture 3.1: clean one million sales rows with NumPy and Pandas."""
import time
from zipfile import ZipFile

import numpy as np
import pandas as pd

from load_data import FOLDER

ZIP = FOLDER / "data" / "Online-Retail-Dataset.zip"
NAMES = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "product",
    "Quantity": "quantity",
    "InvoiceDate": "sold_at",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}


def load_sales():
    """Read the CSV file straight out of the ZIP."""
    if not ZIP.exists():
        raise SystemExit("Please copy Online-Retail-Dataset.zip into the data folder. Do not extract it.")
    types = {"Invoice": str, "StockCode": str, "Customer ID": "Int64"}
    with ZipFile(ZIP) as pack, pack.open("online_retail_II.csv") as file:
        table = pd.read_csv(file, dtype=types, parse_dates=["InvoiceDate"])
    return table.rename(columns=NAMES)


def clean(raw):
    """Return two clean tables: sales and returns."""
    # TODO 1: remove the exact copies
    table = raw
    table = table[table["stock_code"].str.match(r"\d{5}")]  # products only, no postage or fees
    # TODO 2: keep only rows with a price above zero
    table = table.assign(product=table["product"].str.strip())

    # TODO 3: a return is an invoice that starts with "C". This line says "never" for now
    is_return = table["invoice"] == "never"
    returns = table[is_return].copy()
    returns["quantity"] = returns["quantity"].abs()
    sales = table[~is_return & (table["quantity"] > 0)].copy()
    return sales, returns


def outlier_limit(values):
    """The usual rule: everything far above the middle half of the values is an outlier."""
    low, high = np.percentile(values, [25, 75])
    return high + 1.5 * (high - low)


def race(sales):
    """Multiply every quantity by its price, once with a loop and once with NumPy."""
    quantity, price = sales["quantity"].to_numpy(), sales["price"].to_numpy()
    quantity_list, price_list = quantity.tolist(), price.tolist()

    start = time.perf_counter()
    total = 0
    for q, p in zip(quantity_list, price_list):
        total += q * p
    loop_time = time.perf_counter() - start

    start = time.perf_counter()
    total = (quantity * price).sum()
    numpy_time = time.perf_counter() - start
    print(f"Loop:  {loop_time * 1000:.1f} ms")
    print(f"NumPy: {numpy_time * 1000:.1f} ms, {loop_time / numpy_time:.0f} times faster")
    return total


def main():
    raw = load_sales()
    print("Rows and columns:", raw.shape)
    print(raw.head(3).to_string(), "\n")

    print("Exact copies:", f"{raw.duplicated().sum():,}")
    print("Missing values:")
    print(raw.isna().sum()[lambda count: count > 0].to_string(), "\n")

    sales, returns = clean(raw)
    print("Clean sales rows:", f"{len(sales):,}")
    print("Return rows:", f"{len(returns):,}\n")

    limit = outlier_limit(sales["quantity"])
    big = sales[sales["quantity"] > limit]
    print(f"Outliers: {len(big):,} rows with more than {limit:.0f} pieces")
    print(big.nlargest(3, "quantity")[["invoice", "product", "quantity"]].to_string(index=False), "\n")

    print(f"Shop total: {race(sales):,.2f}")


if __name__ == "__main__":
    main()
