"""Lecture 4.3: a decision tree, a random forest, and XGBoost."""
import time

from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier, export_text
from xgboost import XGBClassifier

from customer_features import FEATURES, split, training_table


def main():
    x_train, x_test, y_train, y_test = split(training_table())

    small = DecisionTreeClassifier(max_depth=2, random_state=42).fit(x_train, y_train)
    print(export_text(small, feature_names=FEATURES, show_weights=True))

    print("Questions  Training   Exam")
    # TODO 1: test the depths 1, 2, 4, 6, 8, 10, 15 and None
    for depth in [1]:
        tree = DecisionTreeClassifier(max_depth=depth, random_state=42).fit(x_train, y_train)
        name = depth or "no limit"
        print(f"{name!s:>9}  {tree.score(x_train, y_train):8.1%}  {tree.score(x_test, y_test):5.1%}")

    print("\nMany trees")
    models = {
        "One big tree": DecisionTreeClassifier(random_state=42),
        "Random forest, 300 trees": RandomForestClassifier(300, min_samples_leaf=10, random_state=42),
        "XGBoost, 100 small trees": XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.05, random_state=42, n_jobs=1),
    }
    for name, model in models.items():
        start = time.perf_counter()
        model.fit(x_train, y_train)
        seconds = time.perf_counter() - start
        print(f"  {name:25} exam {model.score(x_test, y_test):.1%}, {seconds:.2f} seconds to learn")


if __name__ == "__main__":
    main()
