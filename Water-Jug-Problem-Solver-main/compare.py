"""Comparison table + chart of the 5 algorithms over 10 instances."""
from problem import Problem, maybe_solvable
from search import run_all, ALGORITHMS

INSTANCES = [   # (capacities, target)
    ((4, 3), 2), ((5, 3), 4), ((7, 5), 6), ((8, 5), 3), ((9, 4), 6),
    ((3, 5, 8), 4), ((4, 7, 10), 5), ((5, 8, 13), 6), ((6, 9, 11), 7), ((7, 11, 15), 5),
]


def table_text(results):
    """results = dict name -> Result. Returns a text table."""
    lines = [f"{'Algo':<6}{'Steps':<7}{'Cost(L)':<9}{'Expanded':<10}{'Time(ms)':<10}Note"]
    for r in results.values():
        if r.found:
            lines.append(f"{r.name:<6}{r.steps:<7}{r.cost:<9}{r.expanded:<10}{r.time * 1000:<10.3f}{r.note}")
        else:
            lines.append(f"{r.name:<6}{'-':<7}{'-':<9}{r.expanded:<10}{r.time * 1000:<10.3f}{r.note}")
    return "\n".join(lines)


def run_instances():
    """Run all algorithms on the 10 instances. Returns list of (label, results)."""
    rows = []
    for caps, target in INSTANCES:
        if not maybe_solvable(caps, target):
            continue
        results = run_all(Problem(caps, target))
        if results:
            rows.append((f"{caps}\nT={target}", results))
    return rows


def make_chart(rows, filename="comparison_chart.png"):
    import matplotlib.pyplot as plt
    names = list(ALGORITHMS)
    metrics = [("expanded", "Expanded nodes (log scale)"), ("time", "Time in ms (log scale)"),
               ("cost", "Solution cost (liters)"), ("steps", "Solution length (steps)")]
    fig, axes = plt.subplots(2, 2, figsize=(14, 8))
    width = 0.16
    for ax, (key, title) in zip(axes.flat, metrics):
        for k, name in enumerate(names):
            values = []
            for _, results in rows:
                r = results[name]
                v = getattr(r, key) if r.found else 0
                values.append(v * 1000 if key == "time" else v)
            xs = [i + (k - 2) * width for i in range(len(rows))]
            ax.bar(xs, values, width, label=name)
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels([label for label, _ in rows], fontsize=7)
        ax.set_title(title)
        if key in ("expanded", "time"):
            ax.set_yscale("log")
    axes[0][0].legend()
    fig.suptitle("BFS, DFS, IDS, UCS and A* on 10 instances")
    fig.tight_layout()
    fig.savefig(filename, dpi=120)
    return fig


def compare_all(filename="comparison_chart.png"):
    rows = run_instances()
    for label, results in rows:
        print("\nInstance:", label.replace("\n", " "))
        print(table_text(results))
    make_chart(rows, filename)
    print("\nChart saved to", filename)
