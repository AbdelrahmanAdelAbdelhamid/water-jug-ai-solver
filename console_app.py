"""Console version (no GUI)."""
from problem import Problem, maybe_solvable
from search import run_all
from compare import table_text


def read_numbers(message):
    while True:
        try:
            numbers = [int(x) for x in input(message).replace(" ", "").split(",") if x]
            if numbers and all(n > 0 for n in numbers):
                return numbers
        except ValueError:
            pass
        print("Invalid input, try again.")


def main():
    caps = read_numbers("Jug capacities separated by commas (2 or 3 jugs, e.g. 4,3): ")
    target = read_numbers("Target amount: ")[0]
    if not maybe_solvable(caps, target):
        print("No solution.")
        return
    results = run_all(Problem(caps, target))
    if results is None:
        print("No solution.")
        return
    for name, r in results.items():
        print(f"\n{name}: {r.steps} steps, cost {r.cost} L")
        for i, (action, state, _) in enumerate(r.path):
            print(f"  {i}. {action:<12} -> {state}")
    print("\nComparison table")
    print(table_text(results))
