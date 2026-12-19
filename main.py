"""Water Jug Problem Solver.

python main.py            -> GUI
python main.py --console  -> console version
python main.py --compare  -> comparison tables + chart over 10 instances
"""
import sys

if "--console" in sys.argv:
    import console_app
    console_app.main()
elif "--compare" in sys.argv:
    import compare
    compare.compare_all()
else:
    import gui
    gui.run_gui()
