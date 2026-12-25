"""Lecture 3.4: the statistics you will really use, on real orders."""
import numpy as np
import pandas as pd

from database import ask_database

ORDERS = """
    SELECT invoice, country, COUNT(DISTINCT stock_code) AS products,
           SUM(quantity) AS pieces, SUM(quantity * price) AS value
    FROM sales
    GROUP BY invoice
"""
MOST_COMMON = "SELECT quantity, COUNT(*) AS often FROM sales GROUP BY quantity ORDER BY often DESC LIMIT 1"
RETURNS = "SELECT COUNT(DISTINCT invoice) AS number FROM returns"


def typical_order(value):
    print("1. What is a typical order?")
    print(f"   Mean £{value.mean():,.2f}, median £{value.median():,.2f}")
    print(f"   {(value < value.mean()).mean():.0%} of the orders are smaller than the mean")
    print(f"   Mode, the most common quantity in one line: {ask_database(MOST_COMMON)[0]['quantity']}")


def spread_of_orders(value):
    print("2. How far apart are the orders?")
    distance = value - value.mean()
    # TODO 1: square the distances and take the mean
    variance = 0
    print(f"   Variance {variance:,.0f}, standard deviation £{np.sqrt(variance):,.2f}")
    low, high = np.percentile(value, [25, 75])
    print(f"   The middle half lies between £{low:,.2f} and £{high:,.2f}")


def shape_of_orders(value):
    print("3. Do they follow a bell curve?")
    near = value.between(value.mean() - value.std(), value.mean() + value.std()).mean()
    print(f"   Within one standard deviation of the mean: {near:.0%}. On a bell curve it is 68%.")
    print(f"   The top 1% of the orders brings {value.nlargest(len(value) // 100).sum() / value.sum():.0%} of the money")


def chance_of_a_return(orders, returns):
    print("4. How likely is a return?")
    chance = returns / (orders + returns)
    print(f"   {returns:,} of {orders + returns:,} invoices are returns: {chance:.1%}")
    print(f"   At least one return in the next 5 invoices: {1 - (1 - chance) ** 5:.0%}")


def do_they_move_together(orders):
    print("5. Do bigger baskets bring more money?")
    products, value = orders["products"], orders["value"]
    covariance = ((products - products.mean()) * (value - value.mean())).mean()
    correlation = covariance / (products.std(ddof=0) * value.std(ddof=0))
    print(f"   Covariance {covariance:,.0f}, correlation {correlation:.2f}")

    normal = orders[orders["value"] < 5000]
    print(f"   Correlation without the giant orders: {normal['products'].corr(normal['value']):.2f}")


def is_it_luck(first, second, rounds=5000):
    """Shuffle the two groups many times. How often is pure luck as big as the real difference?"""
    real = abs(first.mean() - second.mean())
    everyone = np.concatenate([first, second])
    dice = np.random.default_rng(42)
    lucky = 0
    for _ in range(rounds):
        dice.shuffle(everyone)
        difference = everyone[: len(first)].mean() - everyone[len(first) :].mean()
        # TODO 2: add 1 to lucky if this difference is as big as the real one
    return real, (lucky + 1) / (rounds + 1)


def compare_countries(orders, one, two):
    print(f"   {one} or {two}?")
    first = orders.loc[orders["country"] == one, "value"].to_numpy()
    second = orders.loc[orders["country"] == two, "value"].to_numpy()
    print(f"     {one}: {len(first)} orders, mean £{first.mean():,.2f}")
    print(f"     {two}: {len(second)} orders, mean £{second.mean():,.2f}")
    difference, p_value = is_it_luck(first, second)
    print(f"     Difference £{difference:,.2f}, p-value {p_value:.4f}")
    print("     Probably not luck" if p_value < 0.05 else "     This can easily be luck")


def main():
    orders = pd.DataFrame(ask_database(ORDERS))
    returns = ask_database(RETURNS)[0]["number"]
    print(f"{len(orders):,} orders\n")
    typical_order(orders["value"])
    spread_of_orders(orders["value"])
    shape_of_orders(orders["value"])
    chance_of_a_return(len(orders), returns)
    do_they_move_together(orders)
    print("6. Which country places bigger orders, or is it just luck?")
    compare_countries(orders, "Germany", "France")
    compare_countries(orders, "Germany", "EIRE")  # EIRE is Ireland


if __name__ == "__main__":
    main()
