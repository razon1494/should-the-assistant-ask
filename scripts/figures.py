"""Figures for the README. Writes figures/ask_rates.png and figures/targeting_redundancy.png.

Colors: validated categorical slots 1-3 (blue, orange, aqua). Orange and aqua are below
3:1 contrast on white, so every mark carries a visible value label or a direct label.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ask_study.stats import bootstrap_mean  # noqa: E402
from secondary import collect, matcher_labels, read_jsonl  # noqa: E402

POLICIES = {"P1": ("Always ask", "#257de0"), "P2": ("Model decides", "#f47230"), "P3": ("Gap first", "#00b894")}
MODELS = {"qwen2.5_7b-instruct": "Qwen2.5-7B (primary)", "llama3.1_8b": "Llama 3.1 8B (replication)"}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
DPI = 200


def style(ax) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_2, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(0, 1.08)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])


def ask_rate_panel(ax, model_file: str, title: str) -> None:
    rates = json.loads((ROOT / "results" / f"summary_{model_file}.json").read_text(encoding="utf-8"))["ask_rates"]
    for policy, (name, color) in POLICIES.items():
        cells = [rates[f"{policy}_k{k}"] for k in range(3)]
        means = [c["estimate"] for c in cells]
        errors = [[m - c["ci_low"] for m, c in zip(means, cells)], [c["ci_high"] - m for m, c in zip(means, cells)]]
        ax.errorbar(range(3), means, yerr=errors, color=color, linewidth=2, marker="o", markersize=8,
                    markeredgecolor="white", markeredgewidth=2, capsize=0, elinewidth=1, label=name)
        ax.annotate(f"{means[0]:.0%}", (0, means[0]), xytext=(-10, 0), textcoords="offset points",
                    ha="right", va="center", fontsize=9, color=INK)
    style(ax)
    ax.set_xlim(-0.45, 2.2)
    ax.set_xticks(range(3), ["0\n(nothing missing)", "1", "2"])
    ax.set_xlabel("Input sections removed", color=INK_2, fontsize=9)
    ax.set_title(title, color=INK, fontsize=11, loc="left")


def ask_rates_figure() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, (model_file, title) in zip(axes, MODELS.items()):
        ask_rate_panel(ax, model_file, title)
    axes[0].set_ylabel("Share of examples where it asks", color=INK_2, fontsize=9)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(ROOT / "figures" / "ask_rates.png", dpi=DPI)
    plt.close(fig)


def secondary_metrics(model_file: str, items: dict, labels: dict) -> dict:
    data = collect(model_file, items, labels)
    metrics = {}
    for policy in POLICIES:
        per_uid = {}
        for k in (1, 2):
            for uid, values in data["target"][(policy, k)].items():
                per_uid.setdefault(uid, []).extend(values)
        redundant = [sum(v) / len(v) for v in data["redundant"][policy].values() if v]
        metrics[policy] = {"targeting": bootstrap_mean([sum(v) / len(v) for v in per_uid.values()]),
                           "redundancy": bootstrap_mean(redundant)}
    return metrics


def bar_panel(ax, metrics: dict, field: str, title: str) -> None:
    width = 0.26
    for offset, (policy, (name, color)) in zip((-width, 0, width), POLICIES.items()):
        for x, model_file in enumerate(MODELS):
            cell = metrics[model_file][policy][field]
            ax.bar(x + offset, cell["estimate"], width * 0.92, color=color, label=name if x == 0 else None)
            ax.errorbar(x + offset, cell["estimate"], yerr=[[cell["estimate"] - cell["ci_low"]], [cell["ci_high"] - cell["estimate"]]],
                        color=INK_2, elinewidth=1, capsize=0)
            ax.annotate(f"{cell['estimate']:.0%}", (x + offset, cell["ci_high"]), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom", fontsize=8.5, color=INK)
    style(ax)
    ax.set_xticks(range(len(MODELS)), [name.split(" (")[0] for name in MODELS.values()])
    ax.set_title(title, color=INK, fontsize=11, loc="left")


def targeting_figure() -> None:
    items = {item["item_id"]: item for item in read_jsonl(ROOT / "data" / "processed" / "main.jsonl")}
    labels = matcher_labels()
    metrics = {model_file: secondary_metrics(model_file, items, labels) for model_file in MODELS}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    bar_panel(axes[0], metrics, "targeting", "Removed sections the questions ask for")
    bar_panel(axes[1], metrics, "redundancy", "Questions asking for what was already given")
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 1.02))
    fig.text(0.5, 0.01, "Exploratory. Questions from examples with 1 or 2 sections removed, labeled by the validated matcher "
             "(kappa 0.83). Not asking counts as asking for nothing.", ha="center", fontsize=8, color=INK_2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    fig.savefig(ROOT / "figures" / "targeting_redundancy.png", dpi=DPI)
    plt.close(fig)


def main() -> None:
    (ROOT / "figures").mkdir(exist_ok=True)
    ask_rates_figure()
    targeting_figure()
    print("wrote figures/ask_rates.png and figures/targeting_redundancy.png")


if __name__ == "__main__":
    main()
