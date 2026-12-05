"""Compare original and revised poker equity estimators."""

import csv
import importlib.util
import random
import time

from itertools import combinations, product
from pathlib import Path

import eval7
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

DECK = [
    rank + suit
    for rank in "23456789TJQKA"
    for suit in "shdc"
]

CARDS = {card: eval7.Card(card) for card in DECK}


def load_bot(name, path):
    spec = importlib.util.spec_from_file_location(
        name, path
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not module._HAS_EVAL7:
        raise RuntimeError("eval7 is required.")

    return module


def score(cards):
    return eval7.evaluate([CARDS[c] for c in cards])


def showdown_share(hero, board, opponents):
    hero_score = score(list(hero) + list(board))

    scores = [
        score(list(hand) + list(board))
        for hand in opponents
    ]

    if hero_score < max(scores):
        return 0.0

    tied = sum(s == hero_score for s in scores)

    return 1.0 / (1 + tied)


def uniform_range(hero, board):
    blocked = set(hero) | set(board)

    return list(combinations(
        [c for c in DECK if c not in blocked],
        2,
    ))


def exact_equity(hero, board, ranges):
    """Exact enumeration for small validation scenarios."""
    blocked = set(hero) | set(board)
    total = 0.0
    count = 0

    for holdings in product(*ranges):
        dealt = [
            card
            for hand in holdings
            for card in hand
        ]

        if len(dealt) != len(set(dealt)):
            continue

        if blocked.intersection(dealt):
            continue

        used = blocked | set(dealt)

        available = [
            card for card in DECK
            if card not in used
        ]

        for extra in combinations(
            available, 5 - len(board)
        ):
            full_board = list(board) + list(extra)

            total += showdown_share(
                hero, full_board, holdings
            )

            count += 1

    if count == 0:
        raise ValueError("No compatible deals.")

    return total / count


def build_cases():
    hero = ["As", "Ad"]
    river = ["2c", "7h", "9s", "Jd", "3c"]
    turn = river[:-1]

    royal_hero = ["2c", "3d"]
    royal_board = ["As", "Ks", "Qs", "Js", "Ts"]

    overlap_hero = ["Qs", "Qd"]
    overlap_board = ["2c", "7h", "9s", "Jd", "3c"]

    range_a = [
        ("As", "Ad"),
        ("Ah", "Ac"),
        ("Ks", "Kd"),
        ("Ts", "Td"),
    ]

    range_b = [
        ("As", "Ad"),
        ("As", "Ac"),
        ("Ad", "Ah"),
        ("Kh", "Kc"),
        ("8s", "8d"),
    ]

    narrow_range = list(combinations(
        ["As", "Ad", "Ah", "Ac"], 2
    ))

    return [
        {
            "name": "heads_up_river",
            "hero": hero,
            "board": river,
            "ranges": [uniform_range(hero, river)],
            "exact": None,
        },
        {
            "name": "heads_up_turn",
            "hero": hero,
            "board": turn,
            "ranges": [uniform_range(hero, turn)],
            "exact": None,
        },
        {
            "name": "three_way_split",
            "hero": royal_hero,
            "board": royal_board,
            "ranges": [
                uniform_range(royal_hero, royal_board)
            ] * 2,
            "exact": 1 / 3,
        },
        {
            "name": "overlapping_ranges",
            "hero": overlap_hero,
            "board": overlap_board,
            "ranges": [range_a, range_b],
            "exact": None,
        },
        {
            "name": "narrow_ranges",
            "hero": overlap_hero,
            "board": overlap_board,
            "ranges": [narrow_range, narrow_range],
            "exact": None,
        },
    ]


def run_benchmark():
    RESULTS.mkdir(exist_ok=True)

    bots = {
        "original": load_bot(
            "original",
            ROOT / "archive" / "competition_bot.py",
        ),
        "revised": load_bot(
            "revised",
            ROOT / "src" / "bot.py",
        ),
    }

    budgets = (100, 250, 650, 1050)
    seeds = range(20)

    records = []
    cases = build_cases()

    for case in cases:
        exact = case["exact"]

        if exact is None:
            exact = exact_equity(
                case["hero"],
                case["board"],
                case["ranges"],
            )

        print(
            f"\n{case['name']}: "
            f"exact equity={exact:.6f}"
        )

        for name, bot in bots.items():
            for budget in budgets:
                for seed in seeds:
                    bot._RNG.seed(seed)

                    start = time.perf_counter()

                    estimate = bot._equity_vs_ranges(
                        case["hero"],
                        case["board"],
                        case["ranges"],
                        start + 60,
                        max_sims=budget,
                    )

                    elapsed = time.perf_counter() - start

                    records.append({
                        "scenario": case["name"],
                        "method": name,
                        "requested_budget": budget,
                        "seed": seed,
                        "exact_equity": exact,
                        "estimated_equity": estimate,
                        "signed_error": estimate - exact,
                        "absolute_error": abs(
                            estimate - exact
                        ),
                        "runtime_ms": elapsed * 1000,
                    })

    with (
        RESULTS / "equity_benchmark.csv"
    ).open("w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=records[0].keys(),
        )

        writer.writeheader()
        writer.writerows(records)

    summary = []

    for case in cases:
        for method in bots:
            for budget in budgets:
                rows = [
                    r for r in records
                    if r["scenario"] == case["name"]
                    and r["method"] == method
                    and r["requested_budget"] == budget
                ]

                errors = np.asarray([
                    r["signed_error"] for r in rows
                ])

                runtimes = np.asarray([
                    r["runtime_ms"] for r in rows
                ])

                summary.append({
                    "scenario": case["name"],
                    "method": method,
                    "budget": budget,
                    "bias": errors.mean(),
                    "mae": np.abs(errors).mean(),
                    "rmse": np.sqrt(
                        np.square(errors).mean()
                    ),
                    "median_runtime_ms": np.median(runtimes),
                    "p95_runtime_ms": np.percentile(
                        runtimes, 95
                    ),
                })

    with (
        RESULTS / "equity_summary.csv"
    ).open("w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=summary[0].keys(),
        )

        writer.writeheader()
        writer.writerows(summary)

    for case in cases:
        print(f"\n{case['name']}")

        for row in summary:
            if (
                row["scenario"] == case["name"]
                and row["budget"] == 650
            ):
                print(
                    f"{row['method']:>8}: "
                    f"MAE={100*row['mae']:.3f} pp | "
                    f"Bias={100*row['bias']:.3f} pp | "
                    f"Median runtime="
                    f"{row['median_runtime_ms']:.2f} ms"
                )

    plot_results(summary, cases, budgets)


def plot_results(summary, cases, budgets):
    fig, axes = plt.subplots(
        2, len(cases),
        figsize=(17, 6.5),
    )

    for i, case in enumerate(cases):
        for method in ("original", "revised"):
            rows = [
                row for row in summary
                if row["scenario"] == case["name"]
                and row["method"] == method
            ]

            rows.sort(key=lambda row: row["budget"])

            axes[0, i].plot(
                budgets,
                [100 * row["mae"] for row in rows],
                marker="o",
                label=method,
            )

            axes[1, i].plot(
                budgets,
                [
                    row["median_runtime_ms"]
                    for row in rows
                ],
                marker="o",
                label=method,
            )

        axes[0, i].set_title(
            case["name"].replace("_", " ")
        )

        axes[1, i].set_xlabel("Requested simulations")

        axes[0, i].grid(alpha=0.2)
        axes[1, i].grid(alpha=0.2)

    axes[0, 0].set_ylabel("MAE (percentage points)")
    axes[1, 0].set_ylabel("Median runtime (ms)")
    axes[0, -1].legend()

    fig.tight_layout()

    fig.savefig(
        RESULTS / "equity_benchmark.png",
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
