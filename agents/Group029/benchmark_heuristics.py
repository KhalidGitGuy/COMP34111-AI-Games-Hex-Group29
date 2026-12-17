if __name__ == "__main__" and not __package__:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import random
from time import perf_counter
from statistics import mean

from agents.Group029.mcts import MCTS
from src.Board import Board
from src.Colour import Colour


def benchmark(iterations, enabled, prune_limit=None, *, tactics=False):
    times = []

    for seed in range(5):
        random.seed(seed)

        board = Board(11)
        board.set_tile_colour(5, 5, Colour.BLUE)

        bot = MCTS(
            board,
            Colour.RED,
            iter=iterations,
            use_heuristics=enabled,
            prune_limit=prune_limit,
            use_tactics=tactics
        )

        start = perf_counter()
        move = bot.run()
        elapsed = perf_counter() - start

        assert board.tiles[move.x][move.y].colour is None

        times.append(elapsed)

    return mean(times)


if __name__ == "__main__":

    for iterations in [100, 500, 1000]:

        print(f"\nIterations: {iterations}")

        baseline = benchmark(iterations, False)
        heuristic = benchmark(iterations, True)
        pruned = benchmark(iterations, True, 20)

        tactical = benchmark(iterations, True, 20, tactics=True)
        print(f"With tactics: {tactical:.4f}s")
        print(f"Baseline MCTS: {baseline:.4f}s")
        print(f"With heuristics: {heuristic:.4f}s")
        print(f"Heuristics + pruning: {pruned:.4f}s")

        print(
            f"Pruned speedup: "
            f"{baseline / pruned:.2f}x"
        )

    print("\nBenchmark completed.")
