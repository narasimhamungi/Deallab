"""Build the one-page overview (docs/overview.pdf, docs/overview.png).

Every figure is read from docs/results/jnj_abiomed_run.txt, the committed output of
scripts/run_jnj_abiomed.py on the real deal file. The buyer forecast behind that run needs
SEC EDGAR, so the page reads the saved run rather than re-running it.
"""

from __future__ import annotations

import re
from pathlib import Path

from _page import BLUE, GOOD, INK, INK2, ORANGE, M, Page, label_bars

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "docs" / "results" / "jnj_abiomed_run.txt"
REPO_URL = "github.com/narasimhamungi/jnj-abiomed-merger-model"


def mm(text: str, label: str) -> float:
    return float(re.search(re.escape(label) + r"\s+\$\s+(-?[\d,]+)mm", text).group(1).replace(",", ""))


def main() -> None:
    t = RUN.read_text(encoding="utf-8-sig")
    lens = re.findall(r"Year (\d): adjusted ([+-][\d.]+)% .*?, GAAP ([+-][\d.]+)%", t)
    years = [int(y) for y, _, _ in lens]
    adj = [float(a) for _, a, _ in lens]
    gaap = [float(g) for _, _, g in lens]
    fin = re.findall(r"^  (All cash on hand|Half cash, half new debt|All new debt)\s+([+-][\d.]+)%\s+([+-][\d.]+)%"
                     r"\s+([+-][\d.]+)%\s+([\d,]+)mm", t, re.MULTILINE)
    guide = re.findall(r"-- (All cash on hand|Half cash, half new debt|All new debt) \[adjusted\] -- (WITHIN|OUTSIDE)"
                       r" GUIDANCE\n.*\n\s+Modelled: ([+-][\d.]+)%\n\s+Gap:\s+([+-][\d.]+)%", t)
    floor = min(float(m) - float(g) for _, _, m, g in guide)
    ppa = {k: mm(t, k) for k in ("Consideration transferred", "Less: target book equity",
                                 "Less: identifiable intangibles at FV", "Plus: deferred tax liability on step-up",
                                 "= Goodwill")}
    disclosed_gw = mm(t, "J&J's disclosed goodwill")
    gw_gap = float(re.search(r"Gap\s+\$\s+-?[\d,]+mm\s+\(([+-][\d.]+)%\)", t).group(1))
    price, standalone = mm(t, "Price paid (incl. contingent at FV)"), mm(t, "Target standalone value")
    syn = -mm(t, "Less PV of identified synergies")
    unexplained = mm(t, "= UNEXPLAINED PREMIUM")
    unexp_pct = float(re.search(r"UNEXPLAINED PREMIUM\s+\$\s+[\d,]+mm \(\+([\d.]+)% of price\)", t).group(1))
    irr = float(re.search(r"IRR\s+([\d.]+)%", t).group(1))

    p = Page("J&J's acquisition of Abiomed: merger model",
             "Rebuilds J&J's 2022 purchase of Abiomed from both companies' filings: sources and uses, purchase "
             "price allocation, five years of pro-forma EPS on adjusted and GAAP bases, a financing sensitivity "
             "for the undisclosed funding mix, and checks against J&J's own goodwill and EPS guidance.")
    y = p.flow(["Deal terms + CVR\n(8-K, tender)", "J&J forecast\n(10-K via Trellis)", "Sources & uses",
                "Purchase price\nallocation", "Pro-forma EPS,\n5 years", "Checks vs J&J's\ngoodwill, guidance"],
               p.y0 + 2)
    y = p.tiles([(f"{adj[0]:+.2f}%", "year-1 adjusted EPS,\nall cash (guided: slightly\ndilutive to neutral)"),
                 (f"{gaap[0]:+.2f}%", "year-1 GAAP EPS;\nthe gap is purchase accounting"),
                 (f"{gw_gap:+.1f}%", "derived goodwill vs\nJ&J's disclosed $11.1bn"),
                 (f"{unexp_pct:.0f}%", "of the price not explained\nby identified synergies")], y + 5, h=21)

    ax = p.chart(M, y + 12, 84, 44, "EPS accretion / dilution, all cash, %")
    ax.axhline(0, color=INK2, lw=0.6)
    ax.plot(years, adj, color=BLUE, marker="o", ms=4, lw=2, label="adjusted")
    ax.plot(years, gaap, color=ORANGE, marker="o", ms=4, lw=2, label="GAAP")
    for xs, ys, col in ((years, adj, BLUE), (years, gaap, ORANGE)):
        ax.text(xs[0] - 0.15, ys[0], f"{ys[0]:+.2f}", ha="right", va="center", fontsize=6, color=INK)
        ax.text(xs[-1] + 0.15, ys[-1], f"{ys[-1]:+.2f}", ha="left", va="center", fontsize=6, color=INK)
    ax.set_xticks(years, [f"Y{y}" for y in years])
    ax.set_xlim(years[0] - 0.7, years[-1] + 0.7)
    ax.legend(frameon=False, fontsize=6.3, loc="lower right")

    ax2 = p.chart(M + 104, y + 12, 78, 44, "Year-1 adjusted EPS by funding mix, %", grid="x")
    names = {"All cash on hand": "all cash", "Half cash, half new debt": "half debt", "All new debt": "all debt"}
    vals = [float(r[1]) for r in fin]
    inside = {n: w == "WITHIN" for n, w, _, _ in guide}
    b = ax2.barh([names[r[0]] for r in fin], vals, height=0.5,
                 color=[GOOD if inside[r[0]] else ORANGE for r in fin])
    for bar, v, r in zip(b, vals, fin):
        ax2.text(min(vals) * 2.25, bar.get_y() + bar.get_height() / 2,
                 f"{v:+.2f}%\nbreakeven synergy {r[4]}mm", ha="left", va="center", fontsize=5.9)
    ax2.axvline(floor, color=INK2, lw=0.8, ls="--")
    ax2.text(floor, -0.6, f"guidance floor {floor:+.1f}%", ha="center", fontsize=6, color=INK2)
    ax2.axvline(0, color=INK2, lw=0.6)
    ax2.set_xlim(min(vals) * 2.3, 0.2)
    ax2.set_ylim(2.5, -0.9)
    ax2.tick_params(axis="y", length=0)

    y2 = y + 12 + 44 + 16
    ax3 = p.chart(M, y2, 84, 40, "Purchase price allocation, $mm")
    steps = [("Paid", ppa["Consideration transferred"]), ("Book\nequity", ppa["Less: target book equity"]),
             ("Intangibles", ppa["Less: identifiable intangibles at FV"]),
             ("Deferred\ntax", ppa["Plus: deferred tax liability on step-up"])]
    run = 0.0
    for i, (lab, v) in enumerate(steps):
        bottom = 0 if i == 0 else (run + v if v < 0 else run)
        ax3.bar(i, abs(v), bottom=bottom, color=BLUE if i == 0 else (ORANGE if v < 0 else "#9cc4f2"), width=0.6)
        ax3.text(i, bottom + abs(v) + 250, f"{v:+,.0f}" if i else f"{v:,.0f}", ha="center", fontsize=6)
        run = v if i == 0 else run + v
    gb = ax3.bar(len(steps), ppa["= Goodwill"], color=BLUE, width=0.6)
    label_bars(ax3, gb, fmt="{:,.0f}", size=6)
    ax3.plot([len(steps) + 0.6, len(steps) + 1.2], [disclosed_gw] * 2, color=INK, lw=1.4)
    ax3.text(len(steps) + 0.9, disclosed_gw + 250, f"{disclosed_gw:,.0f}\ndisclosed", ha="center", fontsize=5.8)
    ax3.set_xticks(range(len(steps) + 1), [s for s, _ in steps] + ["Goodwill"], fontsize=6.1)
    ax3.set_xlim(-0.6, len(steps) + 1.4)
    ax3.set_ylim(0, ppa["Consideration transferred"] * 1.15)
    ax3.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")

    ax4 = p.chart(M + 114, y2, 68, 40, "What the premium buys, $mm", grid="x")
    items = [("Price paid", price), ("Standalone value", standalone), ("PV of synergies", syn),
             ("Unexplained", unexplained)]
    b4 = ax4.barh([i for i, _ in items], [v for _, v in items], height=0.5,
                  color=[BLUE, BLUE, GOOD, ORANGE])
    label_bars(ax4, b4, fmt="{:,.0f}", horizontal=True, size=6)
    ax4.set_xlim(0, price * 1.25)
    ax4.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax4.set_xticks([0, 5000, 10000, 15000, 20000])
    ax4.set_ylim(3.5, -0.6)
    ax4.tick_params(axis="y", length=0)

    y3 = y2 + 40 + 12
    y3 = p.bullets([
        ("Year-one adjusted EPS falls inside J&J's guidance only if the deal was paid from cash on hand; with new "
        "debt it lands below the guided floor. The funding mix was never disclosed, so it is shown as a range."),
        (f"Adjusted EPS is never accretive in the five years ({adj[-1]:+.2f}% by year 5). GAAP is dilutive every "
        "year because of intangible amortisation from the step-up."),
        (f"Goodwill is computed as a residual, not read from J&J's books, and lands {abs(gw_gap):.1f}% below the "
        "disclosed figure; the reconciling items are listed in the run output."),
        (f"A notional exit at the entry multiple gives a {irr:.1f}% IRR, but the economic case rests on the "
        f"${unexplained / 1000:,.1f}bn premium that no identified synergy explains."),
    ], y3, width=128, size=7)
    p.footer("Figures read from docs/results/jnj_abiomed_run.txt (output of scripts/run_jnj_abiomed.py on the sourced "
             "deal file; J&J forecast from SEC EDGAR via Trellis). Synergies, discount rates and the CVR weight are "
             f"stated assumptions. Built by scripts/build_overview.py. {REPO_URL}", y3)
    p.save(ROOT / "docs")


if __name__ == "__main__":
    main()
