"""Lecture 4.1: turn one million sales rows into one row of facts for every customer."""
import sqlite3
from contextlib import closing

import pandas as pd
from sklearn.model_selection import train_test_split

from database import DATABASE

SPLIT_DAY = "2011-09-10"  # the model sees everything before this day, and must guess the 90 days after it
TODAY = "2011-12-10"  # the day after the last sale in our data
FEATURES = [
    "days_since_order",
    "orders",
    "recent_orders",
    "total_spend",
    "average_order",
    "products_per_order",
    "days_as_customer",
    "returns",
]


def load_orders():
    """One row for every order, and one row for every return, of the customers that we know."""
    orders = """
        SELECT customer_id, invoice, MIN(sold_at) AS day, SUM(quantity * price) AS value,
               COUNT(DISTINCT stock_code) AS products
        FROM sales WHERE customer_id IS NOT NULL GROUP BY customer_id, invoice"""
    returns = """
        SELECT customer_id, invoice, MIN(sold_at) AS day
        FROM returns WHERE customer_id IS NOT NULL GROUP BY customer_id, invoice"""
    with closing(sqlite3.connect(DATABASE)) as db:
        return pd.read_sql(orders, db, parse_dates=["day"]), pd.read_sql(returns, db, parse_dates=["day"])


def make_features(orders, returns, day):
    """What did we know about every customer on the morning of this day? Nothing later is allowed in."""
    day = pd.Timestamp(day)
    # TODO 1: keep only the orders before this day. Now the model can look into the future
    past = orders
    recent = past[past["day"] >= day - pd.Timedelta(days=90)]
    sent_back = returns[returns["day"] < day]

    groups = past.groupby("customer_id")
    table = pd.DataFrame({
        "days_since_order": (day - groups["day"].max()).dt.days,
        "orders": groups.size(),
        "recent_orders": recent.groupby("customer_id").size(),
        "total_spend": groups["value"].sum().round(2),
        "average_order": 0,  # TODO 2: the mean of the column "value" in each group, with two digits
        "products_per_order": groups["products"].mean().round(1),
        "days_as_customer": (day - groups["day"].min()).dt.days,
        "returns": sent_back.groupby("customer_id").size(),
    })
    table = table[table["orders"] > 0]  # somebody with only a return is not a customer yet
    return table.fillna(0).astype({"orders": int, "recent_orders": int, "returns": int, "days_since_order": int, "days_as_customer": int})


def add_answers(table, orders, day):
    """The future: did the customer buy again after this day, and for how much money?"""
    future = orders[orders["day"] >= pd.Timestamp(day)]
    next_spend = future.groupby("customer_id")["value"].sum().round(2)
    return table.assign(
        came_back=table.index.isin(future["customer_id"]).astype(int),
        next_spend=next_spend.reindex(table.index, fill_value=0),
    )


def split(table, answer="came_back"):
    """Hide one customer out of five from the model. We keep them for the exam."""
    # TODO 3: hide only one customer out of five, not four out of five
    return train_test_split(table[FEATURES], table[answer], test_size=0.8, random_state=42, stratify=table["came_back"])


def training_table():
    orders, returns = load_orders()
    return add_answers(make_features(orders, returns, SPLIT_DAY), orders, SPLIT_DAY)


def main():
    table = training_table()
    print(f"Customers: {len(table):,}")
    print(table.loc[[12347, 12748, 17850]].T.to_string(), "\n")

    back = table["came_back"].mean()
    print(f"Came back in the next 90 days: {back:.1%}")

    x_train, x_test, y_train, y_test = split(table)
    print(f"To learn from: {len(x_train):,} customers")
    print(f"For the exam:  {len(x_test):,} customers")
    print(f"Always say no: {1 - y_test.mean():.1%} right")


if __name__ == "__main__":
    main()
