&lt;div align=&quot;center&quot;&gt;

# 💧 Water Jug AI Solver

**State-Space Search Benchmark & Interactive Fluid-Physics Visualizer**

[Python](https://www.google.com/search?q=https%3A%2F%2Fwww.python.org%2F)
[](#search-algorithms)
[](https://matplotlib.org/)
[](#live-gui-screenshots)
[](#project-architecture)

An end-to-end **Artificial Intelligence** solver for the classic **Water Jug Problem**, implementing **5 search algorithms from scratch** (`BFS`, `DFS`, `IDS`, `UCS`, `A*`), verifying **heuristic admissibility & consistency**, benchmarking performance across **10 test instances**, and visualizing every step in an **interactive animated web GUI** powered by real-time shallow-water physics and zero extra pip dependencies.

&lt;/div&gt;

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Live GUI Screenshots](#-live-gui-screenshots)
- [Key Features](#-key-features)
- [Search Algorithms](#-search-algorithms)
- [Heuristics & Verification](#-heuristics--verification)
- [Benchmark Results (10 Instances)](#-benchmark-results-10-instances)
- [Project Architecture](#-project-architecture)
- [Quick Start](#-quick-start)
- [Usage Modes](#-usage-modes)
- [Team](#-team)

---

## 🎯 Project Overview

The **Water Jug Problem** is formulated as a weighted **state-space search** task:

- **State representation:** A tuple representing the current water level in each jug, e.g., `(0, 0)` or `(7, 11, 5)` (supports **2 or 3 jugs**).
- **Available actions:**
  - `Fill jug i` — fill jug `i` completely from the tap.
  - `Empty jug i` — drain jug `i` completely.
  - `Pour i -> j` — pour water from jug `i` into jug `j` until `i` is empty or `j` is full.
- **Step cost:** Actual **number of liters moved** (not just unit step count).
- **Goal test:** Any jug contains the target volume (`target in state`).
- **Fast mathematical pre-check (`maybe_solvable`):** Before searching, confirms that `target <= max(caps)` and `target % gcd(caps) == 0`.

---

## 🎨 Live GUI Screenshots

When running `python main.py`, **Water Jug AI Studio** opens automatically in your browser with real-time shallow-water spring physics, tanker-truck animations, sound effects, and 4 switchable themes (`Ocean`, `Aurora`, `Emerald`, `Sunset`).

&lt;div align=&quot;center&quot;&gt;

&lt;table&gt;
  &lt;tr&gt;
    &lt;td align=&quot;center&quot; width=&quot;50%&quot;&gt;
      &lt;strong&gt;1. Filling Jug 3 — &lt;code&gt;FULL 100%&lt;/code&gt; &amp;amp; Hover Readout&lt;/strong&gt;&lt;br /&gt;&lt;br /&gt;
      &lt;img src=&quot;docs/Screenshot%202026-12-19%20083933.png&quot; alt=&quot;Filling Jug 3 to 100%&quot; width=&quot;100%&quot; /&gt;
    &lt;/td&gt;
    &lt;td align=&quot;center&quot; width=&quot;50%&quot;&gt;
      &lt;strong&gt;2. Multi-Jug Transition View&lt;/strong&gt;&lt;br /&gt;&lt;br /&gt;
      &lt;img src=&quot;docs/Screenshot%202026-12-19%20083957.png&quot; alt=&quot;Multi-Jug Transition&quot; width=&quot;100%&quot; /&gt;
    &lt;/td&gt;
  &lt;/tr&gt;
  &lt;tr&gt;
    &lt;td align=&quot;center&quot; width=&quot;50%&quot;&gt;
      &lt;strong&gt;3. Goal Reached Celebration (Emerald Glow &amp;amp; Rays)&lt;/strong&gt;&lt;br /&gt;&lt;br /&gt;
      &lt;img src=&quot;docs/Screenshot%202026-12-19%20084007.png&quot; alt=&quot;Goal Reached Celebration&quot; width=&quot;100%&quot; /&gt;
    &lt;/td&gt;
    &lt;td align=&quot;center&quot; width=&quot;50%&quot;&gt;
      &lt;strong&gt;4. Emptying a Jug (2-Jug Instance &lt;code&gt;5,3 → 4&lt;/code&gt;)&lt;/strong&gt;&lt;br /&gt;&lt;br /&gt;
      &lt;img src=&quot;docs/Screenshot%202026-12-19%20084102.png&quot; alt=&quot;Emptying Jug 2&quot; width=&quot;100%&quot; /&gt;
    &lt;/td&gt;
  &lt;/tr&gt;
&lt;/table&gt;

&lt;/div&gt;

---

## ✨ Key Features

- **5 Search Algorithms from Scratch:** `BFS`, `DFS`, `IDS`, `UCS`, and `A*` implemented without external AI/graph libraries.
- **Programmatic Heuristic Verifier:** Exhaustively inspects all reachable states to prove whether a heuristic is **admissible** and **consistent**.
- **Automated 10-Instance Benchmark:** Evaluates every algorithm across 2-jug and 3-jug problems and saves a 4-panel comparison chart (`comparison_chart.png`).
- **BFS Search Tree Visualization:** Renders the first levels of the explored state-space tree via `tree_view.py`.
- **Upgraded Animated Web GUI (`gui.py`):** Launches locally via Python's built-in `http.server` with **no extra `pip install`**, featuring:
  - 60fps HTML5 Canvas shallow-water spring physics & rising bubbles
  - Animated **water-tanker trucks** with spinning wheels & hoses for `Fill` / `Empty`
  - 3-phase **jug-lifting & tilting** pour animation with parabolic water arc
  - Mouse-reactive water ripples, hover tooltips & click-to-splash effects
  - `FULL 100%` steam-burst valve FX & `GOAL` celebration spotlight rays & fireworks
  - 4 live color harmony themes & synthesized Web Audio water effects
  - Interactive modals for **BFS Search Tree**, **10-Instance Comparison** & **Heuristic Checks**
- **Multiple Interfaces:** Run as a Web GUI, Console CLI, or Benchmark Generator from a single entry point (`main.py`).

---

## 🧠 Search Algorithms

| Algorithm | Category | Selection Criterion | Optimality Guarantee | Trade-off |
| :--- | :--- | :--- | :--- | :--- |
| **BFS** | Uninformed | Shallowest depth first | Fewest **steps** | May use more liters than optimal; higher memory |
| **DFS** | Uninformed | Deepest node first | Not optimal | Low memory, but often produces very long, high-cost paths |
| **IDS** | Uninformed | Depth-limited DFS iteratively | Fewest **steps** | Low memory, but repeatedly re-expands nodes (slowest on large instances) |
| **UCS** | Uninformed | Lowest path cost `g(n)` (liters) | Lowest **cost (L)** | Guaranteed optimal liter cost; explores uniformly in all directions |
| **A\*** | Informed | Lowest `f(n) = g(n) + h(n)` | Lowest **cost (L)** (with admissible `h`) | Achieves UCS optimality with fewer expanded nodes when using `h1` |

---

## 🔬 Heuristics & Verification

Defined in `heuristics.py` and verified mathematically across every reachable state by `heuristic_check.py`:

| Heuristic | Formula | Admissible? | Consistent? | Purpose |
| :--- | :--- | :---: | :---: | :--- |
| **`h1`** | `min(abs(x - target) for x in state)` | ✅ Yes | ✅ Yes | Valid lower bound on liters needed to reach `target` |
| **`h2`** | `2 * min(abs(x - target) for x in state)` | ❌ No | ❌ No | Demonstrates why overestimating breaks admissibility guarantees |

---

## 📊 Benchmark Results (10 Instances)

The benchmark suite in `compare.py` runs all 5 algorithms across **10 test instances** (5 two-jug and 5 three-jug problems):

- **2-jug:** `(4, 3) → 2`, `(5, 3) → 4`, `(7, 5) → 6`, `(8, 5) → 3`, `(9, 4) → 6`
- **3-jug:** `(3, 5, 8) → 4`, `(4, 7, 10) → 5`, `(5, 8, 13) → 6`, `(6, 9, 11) → 7`, `(7, 11, 15) → 5`

&lt;div align=&quot;center&quot;&gt;
  &lt;img src=&quot;comparison_chart.png&quot; alt=&quot;BFS, DFS, IDS, UCS and A* comparison chart over 10 instances&quot; width=&quot;100%&quot; /&gt;
&lt;/div&gt;

### Key Takeaways from the Chart

- **Lowest Liter Cost:** `UCS` and `A*` (with `h1`) consistently achieve the optimal **solution cost (liters)**.
- **Search Efficiency:** On larger 3-jug instances, `IDS` expands orders of magnitude more nodes and takes significantly longer than the other algorithms.
- **Path Quality:** `DFS` produces dramatically higher solution cost and step count compared to `BFS`, `IDS`, `UCS`, and `A*`.
- **Best Overall:** **`A*` with `h1`** combines optimal liter cost with fewer expanded nodes than `UCS`.

---

## 🗂 Project Architecture

```text
water-jug-ai-solver/
├── main.py               # Entry point (--console, --compare, or GUI)
├── problem.py            # State tuple, successor actions, cost model & GCD check
├── heuristics.py         # A* heuristics: h1 (admissible) and h2 (non-admissible)
├── search.py             # From-scratch BFS, DFS, IDS, UCS, and A*
├── heuristic_check.py    # Reachable-state admissibility & consistency verifier
├── compare.py            # 10-instance benchmark runner, tables & chart generator
├── tree_view.py          # Draws the top levels of the BFS search tree
├── gui.py                # Self-contained animated web GUI (no extra installs)
├── console_app.py        # Terminal-only interactive solver
├── test_search.py        # Automated tests for problem, algorithms & heuristics
├── comparison_chart.png  # Generated 4-panel benchmark visualization
├── docs/                 # Live GUI screenshots
└── README.md             # Project documentation
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+**
- **matplotlib** (only external package used, for charts and BFS tree rendering)

### Installation

```bash
git clone https://github.com/AbdelrahmanAdelAbdelhamid/water-jug-ai-solver.git
cd water-jug-ai-solver
pip install matplotlib
```

---

## 💻 Usage Modes

| Command | Description |
| :--- | :--- |
| `python main.py` | Launch the interactive **Water Jug AI Studio** in your browser |
| `python main.py --console` | Run the lightweight **console (CLI)** version in the terminal |
| `python main.py --compare` | Run all 5 algorithms on 10 instances, print tables & save `comparison_chart.png` |
| `python test_search.py` | Run unit tests for problem definition, search algorithms & heuristics |

---

## 👥 Team

&lt;div align=&quot;center&quot;&gt;

&lt;table&gt;
  &lt;thead&gt;
    &lt;tr&gt;
      &lt;th align=&quot;center&quot;&gt;#&lt;/th&gt;
      &lt;th align=&quot;left&quot;&gt;Full Name&lt;/th&gt;
      &lt;th align=&quot;center&quot;&gt;Student ID&lt;/th&gt;
    &lt;/tr&gt;
  &lt;/thead&gt;
  &lt;tbody&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;1&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Hossam Ahmed Abdullah Abubakr&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100542&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;2&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Abdelrahman Adel Abdelhamid&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100484&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;3&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Sayed Ammar Sayed&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100489&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;4&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Anas Ismail Hassan&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100554&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;5&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Abdelrahman Sultan Adly&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100010&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
    &lt;tr&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;strong&gt;6&lt;/strong&gt;&lt;/td&gt;
      &lt;td&gt;Mohamed Saeed Mohamed Ali&lt;/td&gt;
      &lt;td align=&quot;center&quot;&gt;&lt;code&gt;240100247&lt;/code&gt;&lt;/td&gt;
    &lt;/tr&gt;
  &lt;/tbody&gt;
&lt;/table&gt;

&lt;/div&gt;

---

&lt;div align=&quot;center&quot;&gt;
  &lt;sub&gt;Built for Artificial Intelligence Coursework • Powered by Python&lt;/sub&gt;
&lt;/div&gt;