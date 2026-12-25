"""Lecture 4.2: linear regression answers "how much?", logistic regression answers "yes or no?"."""
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import confusion_matrix, mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from customer_features import split, training_table

NORMAL_CUSTOMER = 10_000  # pounds. A few giants would pull the line up, like the billionaire in the cafe


def spend_model(table):
    """One straight line: money until today -> money in the next 90 days."""
    normal = table[table["total_spend"] <= NORMAL_CUSTOMER]
    x_train, x_test, y_train, y_test = train_test_split(
        normal[["total_spend"]], normal["next_spend"], test_size=0.2, random_state=42)
    model = LinearRegression()
    model.fit(x_train, y_train)
    return model, x_test, y_test


def return_model():
    """Put all columns on the same scale, then learn one weight for each column."""
    # TODO 1: put a StandardScaler() in front of the model
    return make_pipeline(LogisticRegression(max_iter=5))


def main():
    table = training_table()

    line, x_test, y_test = spend_model(table)
    print("How much will a customer spend in the next 90 days?")
    print(f"  Start: £{line.intercept_:.0f}, plus £{line.coef_[0] * 100:.0f} for every £100 until today")
    print(f"  Average mistake: £{mean_absolute_error(y_test, line.predict(x_test)):.0f}")
    print(f"  Without a model: £{(y_test - y_test.mean()).abs().mean():.0f}\n")

    x_train, x_test, y_train, y_test = split(table)
    model = return_model()
    model.fit(x_train, y_train)
    print("Will the customer come back in the next 90 days?")
    print(f"  Always say no:       {1 - y_test.mean():.1%} right")
    print(f"  Logistic regression: {model.score(x_test, y_test):.1%} right\n")

    chance = model.predict_proba(x_test.head(3))[:, 1]
    for customer, value in zip(x_test.head(3).index, chance):
        print(f"  Customer {customer}: chance {value:.0%}, came back: {'yes' if y_test[customer] else 'no'}")

    (true_no, false_yes), (false_no, true_yes) = confusion_matrix(y_test, model.predict(x_test))
    print("\n                 stayed away   came back")
    print(f"  We said no     {true_no:11}   {false_no:9}")
    print(f"  We said yes    {false_yes:11}   {true_yes:9}")
    print(f"  Precision: {true_yes / (true_yes + false_yes):.0%} of our yes answers are right")
    print(f"  Recall:    we find {true_yes / (true_yes + false_no):.0%} of the customers who come back")


if __name__ == "__main__":
    main()
