"""Lecture 3.2: five questions for the shop database, answered with SQL."""
import pandas as pd

from database import ask_database

# TODO 1: join the products table, and show products.product instead of the code
ORDER_LINES = """
    SELECT sales.stock_code, sales.stock_code AS product, sales.quantity, sales.price
    FROM sales
    WHERE sales.invoice = ?
"""

MONTHS = """
    SELECT STRFTIME('%Y-%m', sold_at) AS month, ROUND(SUM(quantity * price)) AS revenue
    FROM sales
    GROUP BY month
    ORDER BY month
"""

COUNTRIES = """
    SELECT country, COUNT(DISTINCT invoice) AS orders, ROUND(SUM(quantity * price)) AS revenue
    FROM sales
    GROUP BY country
    ORDER BY revenue DESC
    LIMIT 5
"""

COMING_BACK = """
    WITH sold AS (SELECT stock_code, SUM(quantity) AS pieces FROM sales GROUP BY stock_code),
         back AS (SELECT stock_code, SUM(quantity) AS pieces FROM returns GROUP BY stock_code)
    SELECT products.product, sold.pieces AS sold, back.pieces AS came_back,
           ROUND(100.0 * back.pieces / sold.pieces, 1) AS percent
    FROM sold
    JOIN back ON back.stock_code = sold.stock_code
    JOIN products ON products.stock_code = sold.stock_code
    WHERE sold.pieces >= 1000
    ORDER BY percent DESC
    LIMIT 5
"""

# TODO 2: count the different return invoices as "times"
COMING_BACK_OFTEN = """
    SELECT products.product, 0 AS times, SUM(returns.quantity) AS pieces
    FROM returns
    JOIN products ON products.stock_code = returns.stock_code
    GROUP BY returns.stock_code
    ORDER BY times DESC
    LIMIT 5
"""


def main():
    show("What was in order 536365?", ORDER_LINES, ["536365"])
    show("Which countries buy the most?", COUNTRIES)
    show("Of which products do most pieces come back?", COMING_BACK)
    show("Which products come back most often?", COMING_BACK_OFTEN)
    show("How much did we sell each month?", MONTHS)


def show(title, question, values=()):
    print(title)
    print(pd.DataFrame(ask_database(question, values)).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
