"""Lecture 3.5: vectors, matrices and gradient descent in NumPy."""
import numpy as np
import pandas as pd

from database import ask_database

WHO_BOUGHT_WHAT = """
    SELECT DISTINCT stock_code, customer_id FROM sales
    WHERE customer_id IS NOT NULL
      AND stock_code IN (SELECT stock_code FROM sales GROUP BY stock_code
                         HAVING COUNT(DISTINCT customer_id) >= 50)
"""
DAYS = """
    SELECT DATE(sold_at) AS day, COUNT(DISTINCT invoice) AS orders, SUM(quantity * price) / 1000 AS revenue
    FROM sales GROUP BY day
"""


def similarity(a, b):
    """1 means the same direction, 0 means nothing in common."""
    # TODO 1: divide the dot product by the lengths of both vectors
    return 0.0


def product_matrix():
    """One row for each product, one column for each customer. 1 means: this customer bought it."""
    pairs = pd.DataFrame(ask_database(WHO_BOUGHT_WHAT))
    rows, products = pd.factorize(pairs["stock_code"], sort=True)
    columns, customers = pd.factorize(pairs["customer_id"], sort=True)
    matrix = np.zeros((len(products), len(customers)), dtype=np.float32)
    matrix[rows, columns] = 1
    return matrix, list(products)


def most_similar(matrix, row, count=5):
    """Compare one row with every row at once: one matrix times one vector."""
    lengths = np.linalg.norm(matrix, axis=1)
    scores = (matrix @ matrix[row]) / (lengths * lengths[row])
    scores[row] = -1  # not the product itself
    best = np.argsort(scores)[::-1][:count]
    return [(int(number), float(scores[number])) for number in best]


def gradient_descent(x, y, step=0.00004, rounds=15):
    """Find the weight w so that w * x comes close to y. Start with a bad guess and walk downhill."""
    w = 0.0
    for number in range(1, rounds + 1):
        error = w * x - y
        loss = (error**2).mean()
        slope = (2 * error * x).mean()
        # TODO 2: take one step downhill
        print(f"  Step {number}: loss {loss:8.1f}, new w {w:.3f}")
    return w


def main():
    cup, mug, clock = np.array([1, 1, 0, 1]), np.array([1, 1, 0, 0]), np.array([0, 0, 1, 0])
    print(f"Cup and mug:   {similarity(cup, mug):.2f}")
    print(f"Cup and clock: {similarity(cup, clock):.2f}\n")

    matrix, products = product_matrix()
    names = {row["stock_code"]: row["product"] for row in ask_database("SELECT * FROM products")}
    print("Matrix:", matrix.shape, "products x customers")
    row = int(matrix.sum(axis=1).argmax())
    print("Bought by the most customers:", names[products[row]])
    for number, score in most_similar(matrix, row):
        print(f"  {score:.2f}  {names[products[number]]}")

    days = pd.DataFrame(ask_database(DAYS))
    print(f"\nOrders and revenue on {len(days)} days")
    w = gradient_descent(days["orders"].to_numpy(), days["revenue"].to_numpy())
    print(f"One more order brings about £{w * 1000:.0f}")


if __name__ == "__main__":
    main()
