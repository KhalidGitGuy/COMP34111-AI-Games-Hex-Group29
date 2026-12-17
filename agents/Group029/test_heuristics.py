import unittest

from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group029.heuristics import (
    find_bridges,
    bridge_repairs,
    bridge_creation_score,
    prioritise_moves,
    rollout_move
)


class TestHeuristics(unittest.TestCase):

    def setUp(self):
        self.board = Board(11)
        self.colour = Colour.RED

        self.board.set_tile_colour(4, 4, self.colour)
        self.board.set_tile_colour(5, 5, self.colour)

    def test_bridge_detection(self):
        bridges = find_bridges(self.board, self.colour)

        self.assertEqual(len(bridges), 1)

    def test_bridge_repair(self):
        self.board.set_tile_colour(4, 5, Colour.BLUE)

        repairs = bridge_repairs(self.board, self.colour)

        self.assertIn(Move(5, 4), repairs)

    def test_fast_bridge_repair(self):
        self.board.set_tile_colour(4, 5, Colour.BLUE)

        repairs = bridge_repairs(
            self.board, self.colour, Move(4, 5)
        )

        self.assertIn(Move(5, 4), repairs)

    def test_destroyed_bridge(self):
        self.board.set_tile_colour(4, 5, Colour.BLUE)
        self.board.set_tile_colour(5, 4, Colour.BLUE)

        self.assertEqual(
            bridge_repairs(self.board, self.colour), []
        )

    def test_bridge_creation(self):
        self.board.set_tile_colour(5, 5, None)

        score = bridge_creation_score(
            self.board, Move(5, 5), self.colour
        )

        self.assertGreaterEqual(score, 1)

    def test_move_prioritisation(self):
        self.board.set_tile_colour(4, 5, Colour.BLUE)

        moves = [Move(0, 0), Move(5, 4), Move(10, 10)]

        ranked = prioritise_moves(
            self.board, moves, self.colour
        )

        self.assertEqual(ranked[0], Move(5, 4))

    def test_rollout_repair(self):
        self.board.set_tile_colour(4, 5, Colour.BLUE)

        moves = [Move(0, 0), Move(5, 4)]

        selected = rollout_move(
            self.board, moves, self.colour, Move(4, 5)
        )

        self.assertEqual(selected, Move(5, 4))

    def test_rollout_legal_move(self):
        moves = [Move(0, 0), Move(1, 1), Move(2, 2)]

        for _ in range(100):
            selected = rollout_move(
                self.board, moves, self.colour
            )

            self.assertIn(selected, moves)

    def test_empty_moves(self):
        self.assertIsNone(
            rollout_move(self.board, [], self.colour)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
