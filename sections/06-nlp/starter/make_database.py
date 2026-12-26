"""Lecture 3.2: put the clean tables into one database file, data/shop.db."""
import sqlite3
from contextlib import closing

import pandas as pd

from clean_sales import clean, load_sales
from database import DATABASE
from load_data import FOLDER

TICKETS = """
CREATE TABLE IF NOT EXISTS tickets (
    number INTEGER PRIMARY KEY,
    customer TEXT, message TEXT, order_id INTEGER, status TEXT, draft TEXT
)"""


def split_products(sales, returns):
    """Every product gets one name, in its own small table."""
    names = sales[["stock_code", "product"]].value_counts().reset_index()
    products = names.drop_duplicates("stock_code")[["stock_code", "product"]]
    columns = ["invoice", "stock_code", "quantity", "price", "sold_at", "customer_id", "country"]
    return products, sales[columns], returns[columns]


def main():
    print("Cleaning the sales data ...")
    products, sales, returns = split_products(*clean(load_sales()))
    orders = pd.read_csv(FOLDER / "data" / "orders.csv")

    print("Writing data/shop.db ...")
    tables = {"products": products, "sales": sales, "returns": returns, "orders": orders}
    with closing(sqlite3.connect(DATABASE)) as db, db:
        for name, table in tables.items():
            table.to_sql(name, db, if_exists="replace", index=False)
            print(f"  {name}: {len(table):,} rows")
        db.execute("CREATE INDEX sales_invoice ON sales (invoice)")
        db.execute("CREATE INDEX sales_product ON sales (stock_code)")
        db.execute("CREATE INDEX sales_country ON sales (country)")
        db.execute(TICKETS)
    print(f"Done, {DATABASE.stat().st_size / 1024 / 1024:.0f} MB")


if __name__ == "__main__":
    main()
