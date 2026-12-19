"""Refit the capacity model from the private UPF lab data, without executing notebook cells."""

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import (
    GridSearchCV,
    KFold,
    cross_val_score,
    train_test_split,
)
from sklearn.tree import DecisionTreeRegressor


def estimate(path):
    frame = pd.read_csv(path)
    features = frame[["fixed_cost", "n_customers"]]
    target = frame.capacity
    a, b, y, z = train_test_split(features, target, test_size=0.2, random_state=42)
    cv = KFold(5, shuffle=True, random_state=42)
    grid = GridSearchCV(
        DecisionTreeRegressor(random_state=42),
        {
            "min_samples_leaf": [1, 2, 3],
            "min_impurity_decrease": [0, 0.01, 0.1],
            "max_depth": [2, 5, 10],
            "ccp_alpha": [0, 0.01, 0.1],
        },
        cv=cv,
        scoring="neg_mean_squared_error",
    ).fit(a, y)
    reg = LinearRegression()
    score = -cross_val_score(reg, a, y, cv=cv, scoring="neg_mean_squared_error").mean()
    if score > -grid.best_score_:
        raise ValueError(
            "Tree won. The optimisation requires a linear predictor. Review before updating."
        )
    holdout = mean_squared_error(z, reg.fit(a, y).predict(b))
    reg.fit(features, target)
    return {
        "n_train": len(a),
        "n_test": len(b),
        "linear_cv_mse": round(score, 5),
        "tree_cv_mse": round(-grid.best_score_, 5),
        "test_mse": round(holdout, 5),
        "intercept": reg.intercept_,
        "fixed_slope": reg.coef_[0],
        "count_slope": reg.coef_[1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    result = estimate(parser.parse_args().csv)
    Path(__file__).with_name("data").joinpath("model.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(result)
