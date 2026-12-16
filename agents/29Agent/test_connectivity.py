
import random
import unittest

from connectivity import HexConnectivity
from src.Board import Board
from src.Colour import Colour


class TestConnectivity(unittest.TestCase):

    def test_empty_board(self):
        board = Board(11)
        conn = HexConnectivity(board)

        self.assertFalse(conn.has_won(Colour.RED))
        self.assertFalse(conn.has_won(Colour.BLUE))

    def test_red_win(self):
        board = Board(11)
        conn = HexConnectivity(board)

        for x in range(11):
            conn.add_move(x, 5, Colour.RED)

        self.assertTrue(conn.has_won(Colour.RED))
        self.assertFalse(conn.has_won(Colour.BLUE))

    def test_blue_win(self):
        board = Board(11)
        conn = HexConnectivity(board)

        for y in range(11):
            conn.add_move(5, y, Colour.BLUE)

        self.assertTrue(conn.has_won(Colour.BLUE))
        self.assertFalse(conn.has_won(Colour.RED))

    def test_incomplete_connection(self):
        board = Board(11)
        conn = HexConnectivity(board)

        for x in range(10):
            conn.add_move(x, 5, Colour.RED)

        self.assertFalse(conn.has_won(Colour.RED))

    def test_existing_board(self):
        board = Board(11)

        for x in range(11):
            board.set_tile_colour(x, 5, Colour.RED)

        conn = HexConnectivity(board)

        self.assertTrue(conn.has_won(Colour.RED))

    def test_duplicate_move(self):
        conn = HexConnectivity(Board(11))

        conn.add_move(5, 5, Colour.RED)

        with self.assertRaises(ValueError):
            conn.add_move(5, 5, Colour.BLUE)

    def test_single_cell_board(self):
        for colour in (Colour.RED, Colour.BLUE):
            conn = HexConnectivity(Board(1))
            conn.add_move(0, 0, colour)

            self.assertTrue(conn.has_won(colour))
            self.assertFalse(
                conn.has_won(Colour.opposite(colour))
            )

    def test_random_games_against_dfs(self):

        for seed in range(100):

            rng = random.Random(seed)
            board = Board(11)
            conn = HexConnectivity(board)

            moves = [
                (x, y)
                for x in range(11)
                for y in range(11)
            ]

            rng.shuffle(moves)
            colour = Colour.RED

            for x, y in moves:

                board.set_tile_colour(x, y, colour)
                conn.add_move(x, y, colour)

                for player in (Colour.RED, Colour.BLUE):

                    expected = board.has_ended(player)
                    actual = conn.has_won(player)

                    self.assertEqual(
                        expected,
                        actual,
                        f"Mismatch: seed={seed}, "
                        f"move=({x}, {y}), "
                        f"colour={player}"
                    )

                if conn.has_won(colour):
                    break

                colour = Colour.opposite(colour)


if __name__ == "__main__":
    unittest.main(verbosity=2)
