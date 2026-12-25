"""Lecture 4.5: K-Means finds customer groups, and PCA draws them on a flat map."""
import numpy as np  # noqa: F401, you need it for TODO 1
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from customer_features import TODAY, load_orders, make_features

COLUMNS = ["days_since_order", "orders", "total_spend"]


def scale(table):
    """The logarithm makes the giants smaller, and the scaler gives every column the same weight."""
    # TODO 1: first make the giants smaller with np.log1p, then scale
    return table[COLUMNS].to_numpy(dtype=float)


def find_groups(points, count):
    """Return a group number for every customer. Nobody told the model any answers."""
    model = KMeans(count, n_init=10, random_state=42)
    return model.fit_predict(points), model.inertia_


def draw_flat(points):
    """Press three columns into two, and say how much of the picture is left."""
    pca = PCA(2)
    return pca.fit_transform(points), pca.explained_variance_ratio_.sum()


def describe(table, groups):
    """A typical customer of each group. The best group comes first."""
    facts = table.groupby(groups)[COLUMNS].median()
    facts["customers"] = table.groupby(groups).size()
    facts["money"] = table.groupby(groups)["total_spend"].sum() / table["total_spend"].sum()
    return facts.sort_values("total_spend", ascending=False)


def main():
    table = make_features(*load_orders(), TODAY)
    points = scale(table)

    print("Groups  Distance  Silhouette")
    for count in range(2, 8):
        groups, distance = find_groups(points, count)
        print(f"{count:6}  {distance:8.0f}  {silhouette_score(points, groups):10.2f}")

    groups, _ = find_groups(points, 4)
    print("\nFour groups, a typical customer of each:")
    print(describe(table, groups).round(2).to_string())

    flat, kept = draw_flat(points)
    print(f"\nFrom three columns to {flat.shape[1]}: {kept:.0%} of the picture is left")


if __name__ == "__main__":
    main()
