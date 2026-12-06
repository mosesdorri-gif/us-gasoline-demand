"""High vs. low demand classification, and K-means + PCA market regimes."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, roc_auc_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CLS_FEATURES = ["ln_p", "ln_y", "ln_wti", "ln_xle", "ln_gpr", "any_war", "covid_shock", "sin12", "cos12",
                "inflation_yoy"]
REGIME_FEATURES = ["d_ln_p", "d_ln_q", "d_ln_wti", "d_ln_xle", "ln_gpr", "inflation_yoy", "p_gap"]


def demand_labels(df: pd.DataFrame) -> pd.Series:
    """1 = high demand month.

    Consumption trends with income and has a strong seasonal cycle, so a raw median split would just
    separate early from late years. Instead: remove a 12-month centred trend and the calendar-month mean,
    then label months above the median of that cyclical component as high demand.
    """
    trend = df["ln_q"].rolling(13, center=True, min_periods=7).mean()
    cyc = df["ln_q"] - trend
    cyc = cyc - cyc.groupby(df.index.month).transform("mean")
    return (cyc > cyc.median()).astype(int).rename("high_demand")


def classify(df: pd.DataFrame, test_frac: float = 0.25, seed: int = 0) -> dict:
    """Predict next month's high/low demand from this month's information (time-ordered split)."""
    y = demand_labels(df)
    X = df[CLS_FEATURES].shift(1)  # only information available before the month starts
    X["lag_high"] = y.shift(1)
    data = pd.concat([X, y], axis=1).dropna()
    n_test = int(len(data) * test_frac)
    tr, te = data.iloc[:-n_test], data.iloc[-n_test:]
    feats = list(X.columns)
    models = {
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "Random forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=5, random_state=seed),
    }
    out, probs = {}, {}
    baseline = float((te["high_demand"] == tr["high_demand"].mode()[0]).mean())
    for name, m in models.items():
        m.fit(tr[feats], tr["high_demand"])
        p = m.predict_proba(te[feats])[:, 1]
        pred = (p >= 0.5).astype(int)
        probs[name] = pd.Series(p, index=te.index)
        out[name] = {
            "accuracy": accuracy_score(te["high_demand"], pred),
            "f1": f1_score(te["high_demand"], pred),
            "roc_auc": roc_auc_score(te["high_demand"], p),
            "confusion": confusion_matrix(te["high_demand"], pred),
        }
    rf = models["Random forest"]
    importance = pd.Series(rf.feature_importances_, index=feats).sort_values(ascending=False)
    logit = models["Logistic regression"][-1]
    coefs = pd.Series(logit.coef_[0], index=feats).sort_values()
    return {"metrics": pd.DataFrame(out).T, "baseline_accuracy": baseline, "labels": y,
            "test_start": te.index[0], "probs": pd.DataFrame(probs), "importance": importance,
            "logit_coefs": coefs, "n_train": len(tr), "n_test": len(te), "models": models, "features": feats,
            "confusion": {k: v["confusion"] for k, v in out.items()}, "X_last": data[feats].iloc[-1]}


def regime_frame(df: pd.DataFrame) -> pd.DataFrame:
    r = pd.DataFrame(index=df.index)
    for c in ["ln_p", "ln_q", "ln_wti", "ln_xle"]:
        r[f"d_{c}"] = df[c].diff(12)  # year-over-year log changes remove seasonality
    r["ln_gpr"] = df["ln_gpr"]
    r["inflation_yoy"] = df["inflation_yoy"]
    r["p_gap"] = df["ln_p"] - df["ln_p"].rolling(36, min_periods=12).mean()  # price vs. 3-year norm
    return r.dropna()


def regimes(df: pd.DataFrame, k: int | None = None, k_range=range(2, 7), seed: int = 0) -> dict:
    """Standardise, PCA to 2 components, then K-means. k is chosen by silhouette if not given."""
    R = regime_frame(df)
    Z = StandardScaler().fit_transform(R[REGIME_FEATURES])
    pca = PCA(n_components=2, random_state=seed)
    pcs = pca.fit_transform(Z)
    sil = {kk: silhouette_score(pcs, KMeans(kk, n_init=20, random_state=seed).fit_predict(pcs)) for kk in k_range}
    k = k or max(sil, key=sil.get)
    km = KMeans(k, n_init=20, random_state=seed).fit(pcs)
    lab = pd.Series(km.labels_, index=R.index, name="regime")
    prof = R.assign(regime=lab).groupby("regime").mean()
    # name regimes from their profile so the labels are readable
    names = {}
    sd = R.std()
    for g, row in prof.iterrows():
        z = (row - R.mean()) / sd  # how this cluster's average compares to the whole sample
        tags = ["rising prices" if z["d_ln_p"] > 0.4 else "falling prices" if z["d_ln_p"] < -0.4 else "steady prices"]
        if z["ln_gpr"] > 0.4:
            tags.append("high geopolitical risk")
        if z["d_ln_q"] < -0.4:
            tags.append("weak demand")
        elif z["d_ln_q"] > 0.4:
            tags.append("strong demand")
        if z["inflation_yoy"] > 0.6:
            tags.append("high inflation")
        names[g] = ", ".join(tags)
    prof["months"] = lab.value_counts().sort_index()
    prof["name"] = pd.Series(names)
    loadings = pd.DataFrame(pca.components_.T, index=REGIME_FEATURES, columns=["PC1", "PC2"])
    return {"labels": lab, "pcs": pd.DataFrame(pcs, index=R.index, columns=["PC1", "PC2"]),
            "explained_variance": pca.explained_variance_ratio_, "loadings": loadings,
            "silhouette": pd.Series(sil), "k": k, "profile": prof, "names": names,
            "centers": km.cluster_centers_}
