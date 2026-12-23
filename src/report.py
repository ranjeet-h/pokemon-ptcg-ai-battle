"""Turn the saved results into the README's tables and charts.

    python -m src.report
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/figures"


def load(name: str):
    path = ROOT / "results" / name
    return json.loads(path.read_text()) if path.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


def ladder_table(data: dict) -> str:
    """Rows are the newer version, columns the older one it played."""
    names = [v["name"] for v in data["config"]["versions"]]
    cell = {(r["a"], r["b"]): r for r in data["results"]}
    lines = ["| version | " + " | ".join(f"vs {n.split()[0]}" for n in names[:-1]) + " |",
             "|---" * len(names) + "|"]
    for new in names[1:]:
        row = [new]
        for old in names[:-1]:
            r = cell.get((new, old))
            if r is None:
                row.append("")
            else:
                mark = "" if r["significant_after_holm"] else " (n.s.)"
                row.append(f"{pct(r['win_rate'])} [{pct(r['ci95'][0])}, {pct(r['ci95'][1])}]{mark}")
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def errorbar(ax, x, rows, **kw):
    y = [100 * r["win_rate"] for r in rows]
    err = [[100 * (r["win_rate"] - r["ci95"][0]) for r in rows],
           [100 * (r["ci95"][1] - r["win_rate"]) for r in rows]]
    ax.errorbar(x, y, yerr=err, capsize=4, marker="o", **kw)


def ladder_chart(data: dict) -> None:
    """Every version against fixed yardsticks, so the steps can be compared."""
    names = [v["name"] for v in data["config"]["versions"]]
    cell = {(r["a"], r["b"]): r for r in data["results"]}
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    for anchor in (names[1], names[2], names[4]):
        xs = [n for n in names if (n, anchor) in cell]
        errorbar(ax, [names.index(n) for n in xs], [cell[(n, anchor)] for n in xs], label=f"vs {anchor}")
    ax.axhline(50, color="grey", lw=0.8, ls=":")
    ax.set_xticks(range(len(names)), names, rotation=25, ha="right")
    ax.set_ylabel("win rate (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Bot ladder: win rate with 95% intervals")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "ladder.png", dpi=150)
    plt.close(fig)


def compute_chart(data: list[dict]) -> None:
    """Win rate against thinking time, one line for each way of ending a look-ahead."""
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for suffix, name, colour in [("to end", "play each sample to the end", "tab:blue"),
                                 ("one turn", "stop after the opponent's turn", "tab:orange")]:
        rows = sorted((r for r in data if r["label"].endswith(suffix)), key=lambda r: r["seconds_per_game"][0])
        errorbar(ax, [r["seconds_per_game"][0] for r in rows], rows, color=colour, label=name)
        for r in rows:
            ax.annotate(r["label"].split()[0], (r["seconds_per_game"][0], 100 * r["win_rate"]),
                        textcoords="offset points", xytext=(5, -11), fontsize=8)
    ax.axhline(50, color="grey", lw=0.8, ls=":")
    ax.set_xscale("log")
    ax.set_xlabel("thinking time per game (s, log scale); point labels are samples per decision")
    ax.set_ylabel(f"win rate vs {data[0]['b_name']} (%)")
    ax.set_title("What more thinking time buys")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "compute.png", dpi=150)
    plt.close(fig)


def ablation_table(data: list[dict]) -> str:
    lines = [f"| setting | win rate vs {data[0]['b_name']} | games | s/game |", "|---|---|---|---|"]
    for r in data:
        lines.append(f"| {r['label']} | {pct(r['win_rate'])} [{pct(r['ci95'][0])}, {pct(r['ci95'][1])}] "
                     f"| {r['games']} | {r['seconds_per_game'][0]:.1f} |")
    return "\n".join(lines)


def failures_table(data: dict) -> str:
    """How the final bot's wins and losses differ, and where its search overrules the heuristic."""
    total = data["all"]
    wins, losses = total["breakdown"]["wins"], total["breakdown"]["losses"]

    def share(part: dict, reason: str) -> str:
        return f"{100 * part['how_it_ended'].get(reason, 0):.0f}%"

    lines = ["| | wins | losses |", "|---|---|---|",
             f"| games | {wins['games']} | {losses['games']} |"]
    for reason in ("opponent took all prizes", "no Pokemon left in play", "ran out of cards to draw"):
        label = "a side took all its prizes" if reason == "opponent took all prizes" else reason
        lines.append(f"| ended: {label.replace('Pokemon', 'creature')} | {share(wins, reason)} | {share(losses, reason)} |")
    lines += [f"| median length (turns) | {wins['median_turns']} | {losses['median_turns']} |",
              f"| over within 6 turns | {100 * wins['short_games']:.0f}% | {100 * losses['short_games']:.0f}% |",
              f"| prizes taken by the final bot | {wins['mean_prizes_taken_a']:.1f} | {losses['mean_prizes_taken_a']:.1f} |",
              f"| prizes taken by the opponent | {wins['mean_prizes_taken_b']:.1f} | {losses['mean_prizes_taken_b']:.1f} |",
              "", "| unseen deck | win rate of the final bot |", "|---|---|"]
    for name, r in data["decks"].items():
        lines.append(f"| {name} | {pct(r['win_rate'])} [{pct(r['ci95'][0])}, {pct(r['ci95'][1])}] |")
    lines += ["", (f"Going first: {pct(total['win_rate_going_first'])}%. Going second: "
              f"{pct(total['win_rate_going_second'])}%."), ""]
    stats = total["search_a"]
    moves = sorted(((v, k) for k, v in stats.items() if "->" in k), reverse=True)[:6]
    names = {"ATTACH": "attach energy", "PLAY": "play a card", "END": "end the turn", "CARD": "pick a card",
             "ATTACK": "attack", "ABILITY": "use an ability", "RETREAT": "retreat"}
    lines += [(f"The search overruled the heuristic in {100 * stats['changed'] / stats['searched']:.0f}% of "
              f"{stats['searched']:,} searched decisions. The most common changes:"), "",
              "| heuristic wanted to | search chose to | times |", "|---|---|---|"]
    for count, key in moves:
        was, now = key.split("->")
        was_text, now_text = names.get(was, was), names.get(now, now)
        if was == now:
            now_text = f"{now_text} (a different one)"
        lines.append(f"| {was_text} | {now_text} | {count:,} |")
    return "\n".join(lines)


def deck_table(data: dict) -> str:
    lines = ["| deck | mean win rate against the others | worst match-up |", "|---|---|---|"]
    for n in sorted(data["mean"], key=data["mean"].get, reverse=True):
        lines.append(f"| {n} | {pct(data['mean'][n])} | {pct(data['worst'][n])} |")
    return "\n".join(lines)


def deck_chart(histories: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.2))
    colours = plt.get_cmap("tab10")
    for h in histories:  # one colour for each energy type, dashed for the first round
        gens = [g for g in h["history"] if g["generation"] != "final"]
        ax.plot([g["generation"] for g in gens], [100 * g["best"] for g in gens], label=h["name"],
                color=colours(h["etype"] - 1), linestyle="--" if h["name"].endswith("r1") else "-")
    ax.set_xlabel("generation")
    ax.set_ylabel("best deck's score against the opponent decks (%)")
    ax.set_title("Deck evolution by self-play")
    ax.legend(frameon=False, ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "decks.png", dpi=150)
    plt.close(fig)


def inject(name: str, text: str) -> None:
    """Put ``text`` between the ``name`` markers in the README, so tables never drift from results."""
    path = ROOT / "README.md"
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    readme = path.read_text()
    if start in readme and end in readme:
        head, tail = readme.split(start)[0], readme.split(end)[1]
        path.write_text(f"{head}{start}\n{text}\n{end}{tail}")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    ladder = load("ladder.json")
    if ladder:
        ladder_chart(ladder)
        inject("ladder", ladder_table(ladder))
    tuning = load("ladder-tuning-decks.json")
    if tuning:
        rows = [f"| {r['a']} vs {r['b']} | {pct(r['win_rate'])} [{pct(r['ci95'][0])}, {pct(r['ci95'][1])}] |"
                for r in tuning["results"]]
        inject("tuning-decks", "\n".join(["| step | win rate |", "|---|---|", *rows]))
    compute = load("compute.json")
    if compute:
        compute_chart(compute)
    for name, make_table in [("ablations", ablation_table), ("deckmatch", deck_table),
                             ("failures", failures_table), ("deckmatch-final", deck_table)]:
        data = load(f"{name}.json")
        if data:
            inject(name, make_table(data))
    histories = [json.loads(p.read_text()) for p in sorted((ROOT / "results/decks").glob("*.json"))]
    if histories:
        deck_chart(histories)


if __name__ == "__main__":
    main()
