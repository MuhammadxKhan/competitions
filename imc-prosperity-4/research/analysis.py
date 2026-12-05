#Reason for this is to ask: How well do the assumptions behind this sytrategy hold during different market conditions 

import ast
import json
from io import StringIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"
DAYS = (2, 3, 4)


def load_constants():
    tree = ast.parse((ROOT / "src/trader.py").read_text(encoding="utf-8"))
    wanted = {"PRODUCT_GROUPS", "FAIR_OFFSET", "SIGNAL_THRESHOLD", "POSITION_LIMIT"}
    return {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in wanted}


def load_day(day, products):
    df = pd.read_csv(DATA / "round5" / f"prices_round_5_day_{day}.csv", sep=";")
    if df.duplicated(["timestamp", "product"]).any():
        raise ValueError(f"Duplicate book: day {day}")
    if set(df["product"]) != set(products):
        raise ValueError(f"Unexpected product universe: day {day}")

    book = df.set_index(["timestamp", "product"]).unstack("product").sort_index()
    if not np.array_equal(book.index, np.arange(0, 1000000, 100)):
        raise ValueError(f"Unexpected timestamps: day {day}")

    def col(name):
        return book[name].reindex(columns=products).to_numpy()

    mid = col("mid_price")
    bid, ask = col("bid_price_1"), col("ask_price_1")
    if not (np.isfinite(mid).all() and np.isfinite(bid).all()
            and np.isfinite(ask).all() and (bid < ask).all()
            and np.allclose(mid, (bid + ask) / 2)):
        raise ValueError(f"Invalid best quotes: day {day}")

    levels = {}
    for side in ("bid", "ask"):
        px = np.stack([col(f"{side}_price_{i}") for i in (1, 2, 3)], axis=1)
        vol = np.stack([col(f"{side}_volume_{i}") for i in (1, 2, 3)], axis=1)
        if not np.array_equal(np.isfinite(px), np.isfinite(vol)):
            raise ValueError(f"Incomplete level: day {day}")
        levels[side] = (np.nan_to_num(px), np.nan_to_num(np.abs(vol)))

    return mid, ask - bid, levels, len(df)


def replay(mid, relative, levels, offset, threshold, limit, protected=False):
    pos = np.zeros(mid.shape[1])
    cash, turnover, cost = 0., 0., 0.
    pnl, family_risk = [], []

    for t, m in enumerate(mid):
        r = relative[t] - offset
        fair = m - r

        target = np.where(r > threshold, -limit,
                          np.where(r < -threshold, limit, pos))

        for side, sign in (("ask", 1), ("bid", -1)):
            px, vol = levels[side]
            remaining = np.maximum(sign * (target - pos), 0)

            for price, size in zip(px[t], vol[t]):
                take = np.minimum(remaining, size)

                if protected:
                    take = np.where(sign * (price - fair) <= 0, take, 0)

                qty = sign * take
                pos += qty
                cash -= np.dot(qty, price)
                turnover += take.sum()
                cost += np.dot(qty, price - m)
                remaining -= take

        pnl.append(cash + np.dot(pos, m))
        family_risk.append(np.abs(pos.reshape(-1, 5).sum(axis=1)).max())

    curve = np.r_[0., pnl]

    return {"pnl": curve[-1],
            "max_drawdown": (np.maximum.accumulate(curve) - curve).max(),
            "units_traded": turnover,
            "mid_execution_cost": cost,
            "max_abs_family_units": max(family_risk)}, curve[1:]


def round4():
    path = DATA / "round4_submission.json"
    if not path.exists():
        return

    report = json.loads(path.read_text(encoding="utf-8"))
    graph = pd.read_csv(StringIO(report["graphLog"]), sep=";")
    value = graph["value"]

    summary = {"reported_profit": report["profit"],
               "sampled_min_pnl": value.min(),
               "sampled_max_drawdown": (value.cummax() - value).max(),
               "last_graph_value": value.iloc[-1],
               "graph_points": len(value)}

    pd.DataFrame([summary]).to_csv(OUT / "round4_summary.csv", index=False)

    ax = graph.plot(x="timestamp", y="value", legend=False, color="#245b85")
    ax.set(title="Round 4 submission: sampled PnL", ylabel="PnL")
    ax.figure.tight_layout()
    ax.figure.savefig(OUT / "round4_pnl.png", dpi=160)
    plt.close(ax.figure)


def main():
    OUT.mkdir(exist_ok=True)

    c = load_constants()
    products = [p for group in c["PRODUCT_GROUPS"].values() for p in group]
    offset = np.array([c["FAIR_OFFSET"][p] for p in products])
    threshold = np.array([c["SIGNAL_THRESHOLD"].get(p, np.inf) for p in products])
    active = np.isfinite(threshold)

    history, daily, scores = [], [], []
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    for day in DAYS:
        mid, spread, levels, rows = load_day(day, products)

        family = mid.reshape(len(mid), -1, 5).mean(axis=2)
        relative = mid - np.repeat(family, 5, axis=1)
        mean = relative.mean(axis=0)

        error = np.abs(mean - offset).mean()
        acf = pd.DataFrame(relative).apply(lambda s: s.autocorr(1)).median()

        trades = pd.read_csv(DATA / "round5" / f"trades_round_5_day_{day}.csv", sep=";")

        daily.append({"day": day,
                      "price_rows": rows,
                      "trade_rows": len(trades),
                      "median_spread": np.median(spread),
                      "offset_mae": error,
                      "median_lag1_acf": acf,
                      "signal_rate": (np.abs(relative[:, active] - offset[active])
                                      > threshold[active]).mean()})

        models = [("submitted_offsets", offset, False)]

        if history:
            models += [("previous_day", history[-1], False),
                       ("previous_day_protected", history[-1], True)]

        if len(history) > 1:
            models += [("pooled_prior_days", np.mean(history, axis=0), False)]

        for name, fit, protected in models:
            metrics, curve = replay(mid, relative, levels, fit, threshold,
                                    c["POSITION_LIMIT"], protected)

            scores.append({"day": day,
                           "model": name,
                           "offset_mae": np.abs(mean - fit).mean(),
                           **metrics})

            if day == DAYS[-1]:
                axes[1].plot(curve, label=name, linewidth=1)

        history.append(mean)

    daily = pd.DataFrame(daily)
    daily.to_csv(OUT / "round5_daily.csv", index=False)
    pd.DataFrame(scores).to_csv(OUT / "round5_replay.csv", index=False)

    axes[0].bar(daily["day"], daily["offset_mae"], color="#245b85")
    axes[0].set(title="Submitted offset error", xlabel="Day",
                ylabel="Mean absolute error", xticks=DAYS)

    axes[1].set(title="Day 4 snapshot replay (not official PnL)",
                xlabel="Snapshot index", ylabel="Marked PnL")
    axes[1].legend(fontsize=7)

    fig.tight_layout()
    fig.savefig(OUT / "round5_analysis.png", dpi=160)
    plt.close(fig)

    round4()


if __name__ == "__main__":
    main()
