"""Lecture 3.3: three charts, and every title says what the chart found."""
import matplotlib

matplotlib.use("Agg")  # draw into files, no window needed
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from database import ask_database
from load_data import FOLDER
from sales_questions import MONTHS

OUT = FOLDER / "outputs"
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
HOURS = """
    SELECT CAST(STRFTIME('%w', sold_at) AS INTEGER) AS day, CAST(STRFTIME('%H', sold_at) AS INTEGER) AS hour,
           COUNT(DISTINCT invoice) AS orders
    FROM sales GROUP BY day, hour
"""
ORDER_VALUES = "SELECT SUM(quantity * price) AS value FROM sales GROUP BY invoice"


def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=150)
    plt.close()
    print("Saved outputs/" + name)


def month_chart():
    months = pd.DataFrame(ask_database(MONTHS)).iloc[:-1]  # the last month is not complete
    best = months.loc[months["revenue"].idxmax()]
    plt.figure(figsize=(11, 5))
    colors = ["#f59a3c" if month.endswith("-11") else "#9db7ee" for month in months["month"]]
    plt.bar(months["month"], months["revenue"] / 1000, color=colors)
    plt.title(f"November is the big month: £{best['revenue'] / 1e6:.2f} million in {best['month']}", loc="left", fontsize=15)
    plt.ylabel("Revenue in thousand pounds")
    plt.xticks(rotation=60)
    save("chart-months.png")


def hour_chart():
    table = pd.DataFrame(ask_database(HOURS)).pivot(index="day", columns="hour", values="orders").fillna(0)
    table = table.reindex(range(7), fill_value=0)
    table.index = DAYS
    day, hour = table.stack().idxmax()
    plt.figure(figsize=(11, 4.5))
    sns.heatmap(table, cmap="Blues", linewidths=0.5, cbar_kws={"label": "Orders"})
    plt.title(f"Most orders come in on {day}, around {hour}:00", loc="left", fontsize=15)
    plt.xlabel("Hour of the day")
    save("chart-hours.png")


def value_chart():
    values = pd.DataFrame(ask_database(ORDER_VALUES))["value"]
    plt.figure(figsize=(11, 5))
    sns.histplot(values[values < 1500], bins=60, color="#9db7ee")
    plt.axvline(values.median(), color="#14734f", linewidth=3, label=f"Median £{values.median():.0f}")
    plt.axvline(values.mean(), color="#f59a3c", linewidth=3, label=f"Mean £{values.mean():.0f}")
    plt.title("A few huge orders pull the mean far away from a typical order", loc="left", fontsize=15)
    plt.xlabel("Order value in pounds (orders above £1,500 are cut off here)")
    plt.ylabel("Orders")
    plt.legend()
    save("chart-order-values.png")


if __name__ == "__main__":
    month_chart()
    hour_chart()
    value_chart()
