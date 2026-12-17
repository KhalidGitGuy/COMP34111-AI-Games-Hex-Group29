import unittest

from agents.Group029.mcts import MCTS
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


class TestTactics(unittest.TestCase):

    def create_search(self, board, colour):
        return MCTS(
            game=board,
            colour=colour,
            iter=10,
            use_heuristics=True,
            prune_limit=20,
            use_tactics=True
        )

    def test_immediate_red_win(self):
        board = Board(11)

        for x in range(11):
            if x != 5:
                board.set_tile_colour(x, 5, Colour.RED)

        search = self.create_search(board, Colour.RED)

        self.assertEqual(search.run(), Move(5, 5))

    def test_immediate_blue_win(self):
        board = Board(11)

        for y in range(11):
            if y != 5:
                board.set_tile_colour(5, y, Colour.BLUE)

        search = self.create_search(board, Colour.BLUE)

        self.assertEqual(search.run(), Move(5, 5))

    def test_block_blue_threat(self):
        board = Board(11)

        for y in range(11):
            if y != 5:
                board.set_tile_colour(5, y, Colour.BLUE)

        search = self.create_search(board, Colour.RED)

        self.assertEqual(search.run(), Move(5, 5))

    def test_block_red_threat(self):
        board = Board(11)

        for x in range(11):
            if x != 5:
                board.set_tile_colour(x, 5, Colour.RED)

        search = self.create_search(board, Colour.BLUE)

        self.assertEqual(search.run(), Move(5, 5))

    def test_no_unnecessary_search(self):
        board = Board(11)

        for x in range(11):
            if x != 5:
                board.set_tile_colour(x, 5, Colour.RED)

        search = self.create_search(board, Colour.RED)

        search.run()

        self.assertEqual(search.root.visits, 0)

    def test_no_threat(self):
        board = Board(11)

        search = self.create_search(board, Colour.RED)

        self.assertIsNone(
            search.tactical_move(search.get_empty_mv())
        )

    def test_normal_search(self):
        board = Board(11)
        board.set_tile_colour(5, 5, Colour.BLUE)

        search = self.create_search(board, Colour.RED)

        move = search.run()

        self.assertIsNotNone(move)
        self.assertIsNone(
            board.tiles[move.x][move.y].colour
        )
        self.assertEqual(search.root.visits, 10)

    def test_board_preservation(self):
        board = Board(11)

        for x in range(11):
            if x != 5:
                board.set_tile_colour(x, 5, Colour.RED)

        before = board.to_protocol_string()

        search = self.create_search(board, Colour.RED)
        search.run()

        self.assertEqual(
            before,
            board.to_protocol_string()
        )
        self.assertIs(search.game, board)

    def test_tactics_disabled_by_default(self):
        board = Board(11)

        search = MCTS(
            game=board,
            colour=Colour.RED
        )

        self.assertFalse(search.use_tactics)

    def test_single_legal_move(self):
        board = Board(1)

        search = self.create_search(board, Colour.RED)

        self.assertEqual(search.run(), Move(0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
