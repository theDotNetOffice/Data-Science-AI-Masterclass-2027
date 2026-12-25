"""Lecture 4.4: a fair test for seven models, fewer columns, better settings, and the final exam.

Run it once before you start app.py. It saves the winner in data/customer_model.joblib.
"""
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from customer_features import FEATURES, add_answers, load_orders, make_features, split, training_table
from load_data import FOLDER

MODEL_FILE = FOLDER / "data" / "customer_model.joblib"
# TODO 2: three values for each setting. Depth 2, 3, 4, learning rate 0.05, 0.1, 0.2, and 50, 100, 200 trees
SETTINGS = {"max_depth": [6], "learning_rate": [0.3], "n_estimators": [200]}


def make_model(name, depth=4, neighbours=5):
    """Build one of the seven models. The live app uses the same function."""
    models = {
        "Logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression()),
        "Decision tree": lambda: DecisionTreeClassifier(max_depth=depth, random_state=42),
        "Random forest": lambda: RandomForestClassifier(200, max_depth=depth, random_state=42),
        "XGBoost": lambda: XGBClassifier(n_estimators=100, max_depth=depth, learning_rate=0.1, random_state=42, n_jobs=1),
        "KNN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(neighbours)),
        "SVM": lambda: make_pipeline(StandardScaler(), SVC()),
        "Naive Bayes": lambda: GaussianNB(),
    }
    return models[name]()


MODEL_NAMES = ["Logistic regression", "Decision tree", "Random forest", "XGBoost", "KNN", "SVM", "Naive Bayes"]


def winter_test(model):
    """The same model one year earlier, right before Christmas: what did it expect, and what happened?"""
    orders, returns = load_orders()
    orders = orders[orders["day"] < "2011-03-10"]  # 90 days after the 10th of December 2010
    table = add_answers(make_features(orders, returns, "2010-12-10"), orders, "2010-12-10")
    return model.predict_proba(table[FEATURES])[:, 1].mean(), table["came_back"].mean()


def main():
    x_train, x_test, y_train, y_test = split(training_table())

    print("Cross-validation: five small exams, only with the training customers")
    for name in MODEL_NAMES:
        # TODO 1: five rounds, not two
        scores = cross_val_score(make_model(name), x_train, y_train, cv=2)
        print(f"  {name:20} {scores.mean():.1%}   from {scores.min():.1%} to {scores.max():.1%}")

    print("\nTuning XGBoost ...")
    search = GridSearchCV(XGBClassifier(random_state=42, n_jobs=1), SETTINGS, cv=5)
    search.fit(x_train, y_train)
    print(f"  {len(search.cv_results_['params'])} settings, 5 exams each. The best: {search.best_params_}")
    print(f"  Cross-validation: {search.best_score_:.1%}")

    print("\nWhich columns does it need?")
    weights = pd.Series(search.best_estimator_.feature_importances_, FEATURES).sort_values(ascending=False)
    for count in range(1, len(FEATURES) + 1):
        columns = list(weights.index[:count])
        score = cross_val_score(XGBClassifier(random_state=42, n_jobs=1, **search.best_params_), x_train[columns], y_train, cv=5).mean()
        print(f"  {score:.1%}  + {columns[-1]}")

    print(f"\nThe final exam, only once: {search.score(x_test, y_test):.1%}")
    expected, real = winter_test(search.best_estimator_)
    print(f"Winter test: it expected that {expected:.0%} come back, in reality it was {real:.0%}")

    joblib.dump(search.best_estimator_, MODEL_FILE)
    print("Saved data/customer_model.joblib")


if __name__ == "__main__":
    main()
