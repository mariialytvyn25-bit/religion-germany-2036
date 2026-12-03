"""Religion in Germany, 2036: believing, belonging, practice (WVS Time Series; an EVS trend file is optional).

Run from the repository root:   python3 code/analysis.py
Put the microdata file(s) into data/ first (never commit them).
All numbers in results/ are computed from those files; nothing is hard-coded.
"""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES, FIGS = ROOT / "data", ROOT / "results" / "tables", ROOT / "results" / "figures"
EXTS = {".sav", ".dta", ".csv"}
CORE = ["S003", "S017", "S020", "X002", "F025", "F028", "F050"]
OPTIONAL = ["X003", "F024", "F063", "X048WVS", "X048A", "X048B", "X048C", "X048D", "X048"]
DIMS = ["believing", "belonging", "practice"]
TARGET = 2036
MIN_CELL = 50          # cells with fewer valid answers are not reported
ENTRY_AGE = 18
# Destatis, "Bevoelkerung nach dem Gebietsstand": East / (West + East).
# 1997 splits Berlin between the two sides; 2006 excludes Berlin, matching the survey's region codes.
# https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Bevoelkerungsstand/Tabellen/bevoelkerungsstand-gebietsstand-werte-basis-2022.html
OFFICIAL_EAST_SHARE = {1997: 15369371 / 82057379, 2006: 13244227 / (65666642 + 13244227)}
MAX_PRACTICE_MISSING = 0.25   # attendance is not used for a survey with more missing answers than this


# ---------------------------------------------------------------- loading
def find_files():
    files = [p for p in sorted(DATA.iterdir()) if p.suffix.lower() in EXTS]
    evs = [p for p in files if "ZA7503" in p.name.upper()]
    wvs = [p for p in files if p not in evs and any(k in p.name.upper() for k in ("WVS", "TRENDS_VS", "TIME_SERIES", "TIMESERIES"))]
    if len(evs) > 1 or len(wvs) > 1:
        sys.exit(f"Keep only one EVS and one WVS file in data/. Found: {[p.name for p in files]}")
    found = {k: v[0] for k, v in (("EVS", evs), ("WVS", wvs)) if v}
    if not found:
        sys.exit("No microdata in data/. See data/README.md.")
    return found


def read_file(path):
    """Read only the needed columns. Returns (data, value_labels)."""
    wanted = {v.upper() for v in CORE + OPTIONAL}
    suffix = path.suffix.lower()
    if suffix == ".sav":
        try:
            import pyreadstat
        except ImportError:
            sys.exit("Install the SPSS reader:  python3 -m pip install pyreadstat")
        try:
            _, meta = pyreadstat.read_sav(str(path), metadataonly=True)
            encoding = None
        except Exception:
            encoding = "latin1"
            _, meta = pyreadstat.read_sav(str(path), metadataonly=True, encoding=encoding)
        cols = [c for c in meta.column_names if c.upper() in wanted]
        df, meta = pyreadstat.read_sav(str(path), usecols=cols, encoding=encoding)
        labels = {c.upper(): meta.variable_value_labels.get(c, {}) for c in cols}
    elif suffix == ".dta":
        with pd.io.stata.StataReader(path) as reader:
            names = list(reader.variable_labels())
            sets = reader.value_labels()
            # pandas has no public variable -> label-set map; these attributes provide it
            link = dict(zip(getattr(reader, "_varlist", []), getattr(reader, "_lbllist", [])))
        cols = [c for c in names if c.upper() in wanted]
        df = pd.read_stata(path, columns=cols, convert_categoricals=False)
        labels = {c.upper(): sets.get(link.get(c), {}) for c in cols}
    else:
        sep = ";" if ";" in path.open(encoding="utf-8", errors="ignore").readline() else ","
        df = pd.read_csv(path, sep=sep, usecols=lambda c: c.upper() in wanted, low_memory=False)
        labels = {}
    df.columns = [c.upper() for c in df.columns]
    return df, labels


def load():
    frames, label_rows, file_rows = [], [], []
    for source, path in find_files().items():
        print(f"Reading {source}: {path.name}")
        df, labels = read_file(path)
        missing = [v for v in CORE if v not in df.columns]
        if missing:
            sys.exit(f"{path.name}: required variables not found: {missing}. Do not guess; check the codebook.")
        df = df[pd.to_numeric(df["S003"], errors="coerce") == 276].copy()
        if df.empty:
            sys.exit(f"{path.name}: no rows with S003 == 276 (Germany).")
        df["source"] = source
        df["region_group"] = east_west(df, labels)
        for var, mapping in labels.items():
            present = set(df[var].dropna().unique()) if var in df else set()
            label_rows += [(source, var, code, text) for code, text in mapping.items() if code in present]
        file_rows.append((source, path.name, len(df)))
        frames.append(df)
    pd.DataFrame(label_rows, columns=["source", "variable", "code", "label"]).to_csv(TABLES / "value_labels_germany.csv", index=False)
    pd.DataFrame(file_rows, columns=["source", "file", "germany_rows"]).to_csv(TABLES / "files_used.csv", index=False)
    return pd.concat(frames, ignore_index=True)


def east_west(df, labels):
    """East / West / Berlin / unknown, from region value labels only (no guessing from codes)."""
    out = pd.Series("unknown", index=df.index)
    east = ("DE4", "DE8", "DED", "DEE", "DEG", "SACHSEN", "SAXONY", "THUERING", "THÜRING", "THURING",
            "BRANDENBURG", "BRADENBURG", "MECKLENBURG", "OST-BERLIN", "EAST")
    west = ("DE1", "DE2", "DE5", "DE6", "DE7", "DE9", "DEA", "DEB", "DEC", "DEF", "WEST", "BAYERN", "BAVARIA",
            "BADEN", "HESS", "HAMBURG", "BREMEN", "NIEDERSACHSEN", "LOWER SAXONY", "NORDRHEIN", "NORTH RHINE",
            "RHEINLAND", "RHINELAND", "SAARLAND", "SCHLESWIG")

    def classify(text):
        t = str(text).upper().replace("DE:", "").strip()
        if "NIEDERSACHSEN" in t or "LOWER SAXONY" in t or "WEST-BERLIN" in t:
            return "West"
        if any(k in t for k in east):
            return "East"
        if "DE3" in t or "BERLIN" in t:
            return "Berlin"
        if any(k in t for k in west):
            return "West"
        return "unknown"

    for var in [c for c in df.columns if c.startswith("X048")]:
        mapping = labels.get(var, {})
        if not mapping:
            continue
        found = df[var].map({code: classify(text) for code, text in mapping.items()}).fillna("unknown")
        out = out.where(out != "unknown", found)
    return out


# ---------------------------------------------------------------- corrections
def fix_east_weights(df):
    """Post-stratify East/West where the supplied weight leaves the East over-sampled."""
    rows = []
    for (source, year), g in df.groupby(["source", "year"]):
        if int(year) not in OFFICIAL_EAST_SHARE:
            continue
        east, west = g.index[g["region_group"] == "East"], g.index[g["region_group"] == "West"]
        if len(east) == 0 or len(west) == 0:
            continue
        we, ww = df.loc[east, "weight"].sum(), df.loc[west, "weight"].sum()
        before, target = we / (we + ww), OFFICIAL_EAST_SHARE[int(year)]
        df.loc[east, "weight"] *= target / before
        df.loc[west, "weight"] *= (1 - target) / (1 - before)
        rows.append({"source": source, "year": year, "east_share_survey_weight": before, "east_share_official": target})
    pd.DataFrame(rows).to_csv(TABLES / "weight_adjustment.csv", index=False)
    return df


def check_practice(df):
    """Drop attendance for surveys where many answers are missing (shares would not be comparable)."""
    rows = []
    for (source, year), g in df.groupby(["source", "year"]):
        miss = g["practice"].isna()
        drop = miss.mean() > MAX_PRACTICE_MISSING
        rows.append({"source": source, "year": year, "missing_all": miss.mean(),
                     "missing_members": miss[g["belonging"] == 1].mean(),
                     "missing_non_members": miss[g["belonging"] == 0].mean(),
                     "raw_codes": str(g["F028"].fillna(-99).astype(int).value_counts().sort_index().to_dict()),
                     "excluded": drop})
        if drop:
            df.loc[g.index, "practice"] = np.nan
    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "practice_missing_check.csv", index=False)
    print("\nATTENDANCE CHECK (-99 = missing)\n", out.to_string(index=False))
    return df


# ---------------------------------------------------------------- recoding
def recode(df):
    for c in ["S017", "S020", "X002", "X003", "F024", "F025", "F028", "F050", "F063"]:
        df[c] = pd.to_numeric(df[c], errors="coerce") if c in df else np.nan
        if c != "F028":
            df.loc[df[c] < 0, c] = np.nan                # negative codes = missing
    # valid codes follow the WVS Time Series Variables Report v5.0
    df["believing"] = df["F050"].map({0: 0.0, 1: 1.0})
    df["belonging"] = df["F025"].map({0: 0.0, **{k: 1.0 for k in range(1, 10)}})
    df["practice"] = df["F028"].map({**{k: 1.0 for k in (1, 2, 3)}, **{k: 0.0 for k in (4, 5, 6, 7, 8)}})
    df["belonging_source"] = "F025"
    for _, idx in df.groupby(["source", "S020"]).groups.items():
        if df.loc[idx, "belonging"].notna().sum() == 0 and df.loc[idx, "F024"].isin([0, 1]).any():
            df.loc[idx, "belonging"] = df.loc[idx, "F024"].map({0: 0.0, 1: 1.0})
            df.loc[idx, "belonging_source"] = "F024"
    df["year"] = df["S020"].astype("Int64")
    df["birth"] = df["X002"].where(df["X002"].between(1880, 2020))
    start = (np.floor(df["birth"] / 10) * 10)
    df["cohort"] = start.clip(lower=1920).map(lambda v: np.nan if pd.isna(v) else int(v))
    df["weight"] = df["S017"].where(df["S017"] > 0)
    if df["weight"].isna().any():
        print(f"WARNING: {int(df['weight'].isna().sum())} rows without a positive weight are excluded.")
    return df[df["year"].notna() & df["weight"].notna()].copy()


# ---------------------------------------------------------------- estimates
def estimate(g, dim):
    v = g[[dim, "weight"]].dropna()
    n = len(v)
    if n == 0:
        return {"n": 0, "share": np.nan, "low": np.nan, "high": np.nan}
    p = np.average(v[dim], weights=v["weight"])
    neff = v["weight"].sum() ** 2 / (v["weight"] ** 2).sum()
    se = np.sqrt(p * (1 - p) / neff)
    return {"n": n, "share": 100 * p, "low": 100 * max(p - 1.96 * se, 0), "high": 100 * min(p + 1.96 * se, 1)}


def table(df, by):
    rows = []
    for key, g in df.groupby(by):
        key = key if isinstance(key, tuple) else (key,)
        for dim in DIMS:
            r = estimate(g, dim)
            if r["n"] < MIN_CELL:
                r.update(share=np.nan, low=np.nan, high=np.nan)
            rows.append({**dict(zip(by, key)), "dimension": dim, **r})
    return pd.DataFrame(rows)


def coverage(df):
    rows = []
    for (source, year), g in df.groupby(["source", "year"]):
        known = g[g["region_group"].isin(["East", "West"])]
        east_w = known.loc[known["region_group"] == "East", "weight"].sum() / known["weight"].sum() if len(known) else np.nan
        rows.append({"source": source, "year": year, "respondents": len(g),
                     **{f"n_{d}": int(g[d].notna().sum()) for d in DIMS},
                     "belonging_variable": g["belonging_source"].iloc[0],
                     "n_birth_year": int(g["birth"].notna().sum()),
                     **{f"n_{r}": int((g["region_group"] == r).sum()) for r in ["West", "East", "Berlin", "unknown"]},
                     "weighted_east_share_excl_berlin": east_w})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- forecasting
def to_logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def inv_logit(x):
    return 1 / (1 + np.exp(-x))


def trend_forecast(points, dim, year):
    """Model A: straight line in log-odds through survey-level shares."""
    s = points[(points["dimension"] == dim)].dropna(subset=["share"])
    if s["year"].nunique() < 2:
        return np.nan
    slope, intercept = np.polyfit(s["year"].astype(float), to_logit(s["share"] / 100), 1)
    return 100 * inv_logit(intercept + slope * year)


def cohort_forecast(train, dim, year):
    """Model B: cohort replacement. Cohorts keep their average level from the training data.

    The age mix in `year` is taken from the latest training survey year (assumption:
    same adult age structure). Cohorts not yet observed get the youngest observed level.
    """
    d = train.dropna(subset=[dim, "birth"])
    if d.empty:
        return np.nan
    d = d.assign(c=(d["birth"] // 10 * 10).clip(lower=1920))
    sums = d.assign(y=d[dim] * d["weight"]).groupby("c").agg(y=("y", "sum"), w=("weight", "sum"), n=(dim, "size"))
    sums = sums[sums["n"] >= MIN_CELL]
    levels = sums["y"] / sums["w"]
    if levels.empty:
        return np.nan
    last = d[d["year"] == d["year"].max()]
    ages = (last["year"].astype(float) - last["birth"]).to_numpy()
    births = year - ages[ages >= ENTRY_AGE]
    cohorts = np.clip(births // 10 * 10, levels.index.min(), levels.index.max())
    values = np.array([levels.iloc[np.abs(levels.index.to_numpy() - c).argmin()] for c in cohorts])
    return 100 * np.average(values, weights=last["weight"].to_numpy()[ages >= ENTRY_AGE])


def predict(train, dim, year):
    points = table(train, ["year"])
    return {"trend": trend_forecast(points, dim, year), "cohort": cohort_forecast(train, dim, year)}


def backtest(df):
    """Hide a survey year and everything after it, then predict it. No future information is used."""
    rows = []
    for dim in DIMS:
        obs = table(df, ["year"])
        obs = obs[obs["dimension"] == dim].dropna(subset=["share"]).sort_values("year")
        years = obs["year"].tolist()
        first = 3 if len(years) > 4 else 2    # short series (one programme only): train on 2+ surveys
        for i in range(first, len(years)):
            target = years[i]
            train = df[df["year"].isin(years[:i])]
            actual = obs.loc[obs["year"] == target, "share"].iloc[0]
            for model, pred in predict(train, dim, int(target)).items():
                rows.append({"dimension": dim, "target_year": int(target), "model": model,
                             "train_years": " ".join(str(int(y)) for y in years[:i]),
                             "predicted": pred, "actual": actual, "error_pp": pred - actual,
                             "abs_error_pp": abs(pred - actual)})
    return pd.DataFrame(rows, columns=["dimension", "target_year", "model", "train_years",
                                       "predicted", "actual", "error_pp", "abs_error_pp"])


def forecast(df, bt):
    """Range = lowest to highest model estimate, widened by the mean absolute back-test error."""
    rows = []
    for dim in DIMS:
        est = predict(df, dim, TARGET)
        valid = [v for v in est.values() if not np.isnan(v)]
        mae = bt.loc[bt["dimension"] == dim, "abs_error_pp"].mean()
        if len(valid) < 2 or np.isnan(mae):
            rows.append({"dimension": dim, "status": "NOT ESTIMATED: not enough data"})
            continue
        rows.append({"dimension": dim, "status": "ok", "trend_model": est["trend"], "cohort_model": est["cohort"],
                     "backtest_mae_pp": mae, "range_low": max(min(valid) - mae, 0), "range_high": min(max(valid) + mae, 100)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- figures
def fig_trends(waves, fc):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, dim in zip(axes, DIMS):
        s = waves[waves["dimension"] == dim].dropna(subset=["share"])
        for source, marker in (("EVS", "o"), ("WVS", "s")):
            g = s[s["source"] == source]
            if g.empty:
                continue
            ax.errorbar(g["year"].astype(float), g["share"], yerr=[g["share"] - g["low"], g["high"] - g["share"]],
                        fmt=marker, capsize=3, label=source)
        f = fc[(fc["dimension"] == dim) & (fc["status"] == "ok")]
        if len(f):
            ax.vlines(TARGET, f["range_low"].iloc[0], f["range_high"].iloc[0], color="black", lw=6, alpha=.45, label="2036 range")
        ax.set_title(dim.capitalize())
        ax.set_xlabel("Survey year")
        ax.set_ylim(0, 100)
        ax.grid(alpha=.3)
    axes[0].set_ylabel("Weighted share of valid answers (%)")
    axes[0].legend()
    fig.suptitle("Germany: observed shares (95% CI, approximate) and 2036 forecast range")
    fig.tight_layout()
    fig.savefig(FIGS / "trends_forecast.png", dpi=200)
    plt.close(fig)


def fig_lines(tab, group, filename, title):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, dim in zip(axes, DIMS):
        for key, g in tab[tab["dimension"] == dim].dropna(subset=["share"]).groupby(group):
            g = g.groupby("year")["share"].mean()
            label = f"born {int(key)}s" if group == "cohort" else str(key)
            if group == "cohort" and key == 1920:
                label = "born before 1930"
            ax.plot(g.index.astype(float), g.values, marker="o", label=label)
        ax.set_title(dim.capitalize())
        ax.set_xlabel("Survey year")
        ax.set_ylim(0, 100)
        ax.grid(alpha=.3)
    axes[0].set_ylabel("Weighted share (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    if not handles:
        handles, labels = axes[1].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="lower center", ncol=6)
    fig.suptitle(title)
    fig.tight_layout(rect=(0, .12, 1, 1))
    fig.savefig(FIGS / filename, dpi=200)
    plt.close(fig)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    df = check_practice(fix_east_weights(recode(load())))

    cov = coverage(df)
    cov.to_csv(TABLES / "coverage.csv", index=False)
    print("\nCOVERAGE\n", cov.to_string(index=False))
    if (cov["weighted_east_share_excl_berlin"] > 0.28).any():
        print("WARNING: East looks over-represented after weighting in some years. Do not interpret yet.")

    waves = table(df, ["source", "year"])
    cohorts = table(df.dropna(subset=["cohort"]), ["year", "cohort"])
    regions = table(df[df["region_group"].isin(["East", "West"])], ["year", "region_group"])
    waves.to_csv(TABLES / "by_wave.csv", index=False)
    cohorts.to_csv(TABLES / "by_cohort_and_year.csv", index=False)
    regions.to_csv(TABLES / "by_east_west.csv", index=False)

    # Models use all-Germany surveys only: 1981 covered West Germany only.
    model_df = df[df["year"] >= 1990]
    bt = backtest(model_df)
    fc = forecast(model_df, bt)
    bt.to_csv(TABLES / "backtest.csv", index=False)
    fc.to_csv(TABLES / "forecast_2036.csv", index=False)
    print("\nBY SURVEY\n", waves.round(1).to_string(index=False))
    print("\nBACK-TEST\n", bt.round(1).to_string(index=False))
    print("\nFORECAST 2036\n", fc.round(1).to_string(index=False))

    fig_trends(waves, fc)
    fig_lines(cohorts, "cohort", "cohorts.png", "Germany: birth cohorts across survey years")
    if len(regions):
        fig_lines(regions, "region_group", "east_west.png", "Germany: East and West (Berlin excluded if side is unknown)")
    else:
        print("East/West NOT PRODUCED: no usable region labels.")
    print("\nDone. See results/tables and results/figures.")


if __name__ == "__main__":
    main()
