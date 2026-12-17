import random
import unittest

from agents.Group029.heuristics import (
    prioritise_moves,
    move_score,
    bridge_repairs
)

from src.Board import Board
from src.Colour import Colour
from src.Move import Move


def reference_prioritise(board, moves, colour):
    """Original move-ranking implementation."""

    repairs = set(bridge_repairs(board, colour))

    return sorted(
        moves,
        key=lambda move: (
            move in repairs,
            move_score(board, move, colour)
        ),
        reverse=True
    )


class TestHeuristicEquivalence(unittest.TestCase):

    def test_empty_board(self):
        board = Board(11)

        moves = [
            Move(x, y)
            for x in range(11)
            for y in range(11)
        ]

        for colour in (Colour.RED, Colour.BLUE):

            self.assertEqual(
                prioritise_moves(board, moves, colour),
                reference_prioritise(board, moves, colour)
            )

    def test_attacked_bridge(self):
        board = Board(11)

        board.set_tile_colour(4, 4, Colour.RED)
        board.set_tile_colour(5, 5, Colour.RED)
        board.set_tile_colour(4, 5, Colour.BLUE)

        moves = [
            Move(x, y)
            for x in range(11)
            for y in range(11)
            if board.tiles[x][y].colour is None
        ]

        actual = prioritise_moves(
            board, moves, Colour.RED
        )

        expected = reference_prioritise(
            board, moves, Colour.RED
        )

        self.assertEqual(actual, expected)
        self.assertEqual(actual[0], Move(5, 4))

    def test_random_boards(self):

        for size in (3, 5, 11):

            for seed in range(100):

                rng = random.Random(seed)
                board = Board(size)

                positions = [
                    (x, y)
                    for x in range(size)
                    for y in range(size)
                ]

                rng.shuffle(positions)

                occupied = rng.randrange(size * size)
                colour = Colour.RED

                for x, y in positions[:occupied]:

                    board.set_tile_colour(x, y, colour)
                    colour = Colour.opposite(colour)

                moves = [
                    Move(x, y)
                    for x, y in positions[occupied:]
                ]

                for player in (Colour.RED, Colour.BLUE):

                    with self.subTest(
                        size=size,
                        seed=seed,
                        player=player
                    ):

                        expected = reference_prioritise(
                            board, moves, player
                        )

                        actual = prioritise_moves(
                            board, moves, player
                        )

                        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
