"""Plots of instances and solutions (matplotlib).

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .instance import BOSPHORUS_X  # noqa: E402


def plot_instance(inst, path, routes=None, title=None):
    fig, ax = plt.subplots(figsize=(7, 7))
    xs = [p[0] for p in inst.coords[1:]]
    ys = [p[1] for p in inst.coords[1:]]
    if inst.edge_type == "MEDIDRONE":
        ax.axvline(BOSPHORUS_X, color="tab:blue", lw=3, alpha=0.3, label="Bosphorus (x = 500)")
        ax.text(250, 1010, "European side", ha="center")
        ax.text(750, 1010, "Asian side", ha="center")
    if routes:
        cmap = plt.get_cmap("tab20")
        for r, route in enumerate(routes):
            pts = [inst.coords[0]] + [inst.coords[c] for c in route] + [inst.coords[0]]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", lw=1.3, color=cmap(r % 20))
    ax.scatter(xs, ys, s=[6 + 2 * q for q in inst.demands[1:]], c="k", zorder=3,
               label="customer (size ~ demand)")
    ax.scatter(*inst.coords[0], marker="s", s=120, c="red", zorder=4, label="depot")
    ax.set_title(title or f"{inst.name} (n={inst.n}, Q={inst.capacity}, K={inst.num_vehicles})")
    ax.set_aspect("equal")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_convergence(curves, bks, title, path):
    """curves: {algorithm: [list of (time, best_cost) per seed]}. Step plot per seed."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    colors = {"GA": "tab:blue", "TS": "tab:orange"}
    for algo, runs in curves.items():
        for k, pts in enumerate(runs):
            if not pts:
                continue
            ts, cs = zip(*pts)
            ax.step(ts, cs, where="post", color=colors.get(algo, "gray"), alpha=0.5, lw=1,
                    label=f"{algo} ({len(runs)} seeds)" if k == 0 else None)
    if bks:
        ax.axhline(bks, color="k", ls="--", lw=1, label=f"BKS = {bks:g}")
    ax.set_xlabel("time (s)")
    ax.set_ylabel("best feasible cost")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_gap_boxplot(data, path):
    """data: list of (label, list_of_gaps)."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.boxplot([g for _, g in data])
    ax.set_xticks(range(1, len(data) + 1), [lab for lab, _ in data], rotation=30, ha="right")
    ax.set_ylabel("gap to BKS (%)")
    ax.set_title("Gap distribution over 10 seeds (feasible runs)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_loglog(rows, path, slope_fn):
    ns = [r["n"] for r in rows]
    series = [("ga_child_s", "GA: one child"), ("split_s", "Split, fleet limit K"),
              ("split_unlimited_s", "Split, unlimited fleet"),
              ("ts_iter_s", "TS: one iteration"), ("delta_move_s", "one move, delta"),
              ("full_move_s", "one move, full re-evaluation")]
    fig, ax = plt.subplots(figsize=(7, 5))
    for key, label in series:
        ys = [r[key] for r in rows]
        ax.loglog(ns, ys, "o-", label=f"{label} (slope {slope_fn(ns, ys):.2f})")
    ax.set_xlabel("number of customers n")
    ax.set_ylabel("time (s)")
    ax.set_title("Measured time vs. n (log-log)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_param_study(summary, study, subtitle, xlabel, path):
    """summary: list of (params, mean_gap, std_gap, n_feasible)."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if study == "tenure":
        labels = [f"{p['tenure'][0]}-{p['tenure'][1]}" for p, *_ in summary]
    else:
        labels = [f"{p['pop_size']} / {p['pm']} / {'CW' if p.get('seed_with_cw', True) else 'rnd'}"
                  for p, *_ in summary]
    means = [m if m is not None else float("nan") for _, m, _, _ in summary]
    stds = [s for _, _, s, _ in summary]
    ax.bar(range(len(summary)), means, yerr=stds, capsize=4, color="tab:gray")
    ax.set_xticks(range(len(summary)), labels, rotation=30, ha="right")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("mean gap to BKS (%)")
    ax.set_title(f"Parameter study: {study} ({subtitle})")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
