# Water Jug Problem Solver

Run (needs Python 3 + matplotlib):
    python main.py              GUI
    python main.py --console    console version
    python main.py --compare    comparison tables + comparison_chart.png (10 instances)
    python test_search.py       tests for the problem, algorithms, heuristics
    python test_gui.py          tests for the GUI (no window opened)

Files
    problem.py          state, successor function, quick solvability test
    heuristics.py       h1 (admissible) and h2 (not admissible)
    search.py           BFS, DFS, IDS, UCS, A*  (written from scratch)
    heuristic_check.py  checks admissible / consistent by program
    tree_view.py        draws the first levels of the BFS tree
    compare.py          table + chart over 10 instances
    gui.py              the GUI (matplotlib widgets)
    console_app.py      console version
    main.py             entry point
