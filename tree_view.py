"""Draw the first levels of the BFS search tree."""
from search import Node, expand


def bfs_levels(p, depth):
    root = Node(p.start)
    levels = [[root]]
    seen = {p.start}
    for _ in range(depth):
        next_level = []
        for node in levels[-1]:
            if p.is_goal(node.state):
                continue
            for child in expand(p, node):
                if child.state not in seen:
                    seen.add(child.state)
                    next_level.append(child)
        if not next_level:
            break
        levels.append(next_level)
    return levels


def draw_tree(p, ax, depth=3, max_per_level=14):
    levels = bfs_levels(p, depth)
    ax.clear()
    ax.axis("off")
    pos = {}                                         # node -> (x, y)
    for d, level in enumerate(levels):
        shown = level[:max_per_level]
        y = 1 - 0.9 * d / max(len(levels) - 1, 1)
        for i, node in enumerate(shown):
            pos[id(node)] = ((i + 1) / (len(shown) + 1), y)
        ax.text(0.0, y, f"Level {d}", fontsize=9, color="gray")
        if len(level) > max_per_level:
            ax.text(0.97, y - 0.05, f"+{len(level) - max_per_level} more", ha="right", fontsize=8, color="gray")
    for level in levels[1:]:                         # edges
        for node in level[:max_per_level]:
            if id(node.parent) in pos:
                x1, y1 = pos[id(node.parent)]
                x2, y2 = pos[id(node)]
                ax.plot([x1, x2], [y1, y2], color="gray", linewidth=0.8)
    for level in levels:                             # nodes
        for node in level[:max_per_level]:
            x, y = pos[id(node)]
            color = "#b7e4c7" if p.is_goal(node.state) else "#e8f1fa"
            ax.text(x, y, str(node.state).replace(" ", ""), ha="center", va="center", fontsize=8,
                    bbox=dict(boxstyle="round", facecolor=color))
    ax.set_xlim(-0.03, 1.02)
    ax.set_ylim(-0.1, 1.08)
    ax.set_title(f"BFS tree - jugs {p.caps}, target {p.target} (green = goal)")
