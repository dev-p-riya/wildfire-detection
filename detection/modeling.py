import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score
import numpy as np 
from .weather import BLOCK

WEATHER_FEATURES = ["temp_max", "rh_min", "wind_max", "rain", "rain_7d", "rain_30d"]


def build_table(cells, weather):
    """Join each cell-day with the weather of its block and add rain totals."""
    cells = cells.copy()
    weather = weather.copy()
    cells["date"] = pd.to_datetime(cells["date"])
    weather["date"] = pd.to_datetime(weather["date"])

    weather = weather.sort_values(["point_i", "point_j", "date"])
    rain = weather.groupby(["point_i", "point_j"])["rain"]
    weather["rain_7d"] = rain.transform(lambda s: s.rolling(7, min_periods=1).sum())
    weather["rain_30d"] = rain.transform(lambda s: s.rolling(30, min_periods=1).sum())

    cells["point_i"] = cells["cell_i"] // BLOCK
    cells["point_j"] = cells["cell_j"] // BLOCK
    data = cells.merge(weather, on=["point_i", "point_j", "date"], how="left")
    data["day_of_year"] = data["date"].dt.dayofyear
    covers = pd.get_dummies(data["land_cover"], prefix="cover", dtype=float)
    return pd.concat([data, covers], axis=1), list(covers.columns)


def evaluate(name, train, test, features, write):
    model = HistGradientBoostingClassifier(class_weight="balanced", random_state=0)
    model.fit(train[features], train["fire"])
    scores = model.predict_proba(test[features])[:, 1]
    top = test.assign(score=scores).nlargest(int(len(test) * 0.1), "score")
    capture = top["fire"].sum() / test["fire"].sum()
    write(f"{name}: ROC-AUC {roc_auc_score(test['fire'], scores):.3f}, "
          f"average precision {average_precision_score(test['fire'], scores):.3f}, "
          f"fires in top 10% of scores {capture:.0%}")
    return model


def run(cells, weather, test_year, write):
    data, cover_columns = build_table(cells, weather)
    years = data["date"].dt.year
    train, test = data[years != test_year], data[years == test_year]
    train_years = sorted(int(y) for y in years[years != test_year].unique())
    write(f"Test year {test_year}; training years {train_years}")
    write(f"Train: {len(train)} rows, fire rate {train['fire'].mean():.1%}")
    write(f"Test:  {len(test)} rows, fire rate {test['fire'].mean():.1%} "
          f"(a model with no skill scores about this average precision)")

    base = ["lat", "lon", "day_of_year"] + cover_columns
    evaluate("A. Place, land cover, day of year", train, test, base, write)
    evaluate("B. A + weather", train, test, base + WEATHER_FEATURES, write)
    no_date = ["lat", "lon"] + cover_columns + WEATHER_FEATURES
    evaluate("D. Place + land cover + weather (no date)", train, test, no_date, write)
    general = cover_columns + WEATHER_FEATURES
    model = evaluate("C. Weather + land cover only (no place or date)", train, test, general, write)

    result = permutation_importance(model, test[general], test["fire"],
                                    scoring="average_precision", n_repeats=3, random_state=0)
    write("Which inputs matter most in model C (drop in average precision when shuffled):")
    for name, value in sorted(zip(general, result.importances_mean), key=lambda p: -p[1])[:8]:
        write(f"  {name}: {value:.3f}")


def score_all_years(cells, weather, write):
    """Risk rank (0-100) for every cell-day, from a model trained on the other years."""
    data, cover_columns = build_table(cells, weather)
    features = ["lat", "lon", "day_of_year"] + cover_columns + WEATHER_FEATURES
    years = data["date"].dt.year
    parts = []
    for year in sorted(int(y) for y in years.unique()):
        train, test = data[years != year], data[years == year]
        model = HistGradientBoostingClassifier(class_weight="balanced", random_state=0)
        model.fit(train[features], train["fire"])
        scores = pd.Series(model.predict_proba(test[features])[:, 1], index=test.index)
        part = test[["cell_i", "cell_j", "date"]].copy()
        part["pct"] = (scores.rank(pct=True) * 100).round(1)
        parts.append(part)
        write(f"{year}: scored {len(part)} cell-days")
    return pd.concat(parts)



def live_scores(data, cover_columns, live, write):
    """Risk percentile (0-100) for live rows.

    The yardstick is made of scores the model gave to years it had NOT been trained on,
    so 90 means "riskier than 90% of past cell-days".
    """
    features = ["lat", "lon"] + cover_columns + WEATHER_FEATURES
    years = data["date"].dt.year
    reference = []
    for year in sorted(int(y) for y in years.unique()):
        model = HistGradientBoostingClassifier(class_weight="balanced", random_state=0)
        model.fit(data.loc[years != year, features], data.loc[years != year, "fire"])
        reference.append(model.predict_proba(data.loc[years == year, features])[:, 1])
        write(f"Yardstick built for {year}")
    reference = np.sort(np.concatenate(reference))

    final = HistGradientBoostingClassifier(class_weight="balanced", random_state=0)
    final.fit(data[features], data["fire"])
    scores = final.predict_proba(live[features])[:, 1]
    return np.searchsorted(reference, scores, side="right") / len(reference) * 100