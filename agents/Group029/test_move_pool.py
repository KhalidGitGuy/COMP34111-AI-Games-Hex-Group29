import random
import unittest

from agents.Group029.move_pool import MovePool
from src.Move import Move


class TestMovePool(unittest.TestCase):

    def setUp(self):
        self.moves = [
            Move(x, y)
            for x in range(11)
            for y in range(11)
        ]

        self.pool = MovePool(self.moves)

    def test_initial_size(self):
        self.assertEqual(len(self.pool), 121)

    def test_membership(self):
        self.assertIn(Move(5, 5), self.pool)
        self.assertNotIn(Move(12, 12), self.pool)

    def test_remove_first(self):
        self.pool.remove(self.moves[0])

        self.assertEqual(len(self.pool), 120)
        self.assertNotIn(self.moves[0], self.pool)

    def test_remove_middle(self):
        self.pool.remove(Move(5, 5))

        self.assertEqual(len(self.pool), 120)
        self.assertNotIn(Move(5, 5), self.pool)

    def test_remove_last(self):
        self.pool.remove(self.moves[-1])

        self.assertEqual(len(self.pool), 120)
        self.assertNotIn(self.moves[-1], self.pool)

    def test_duplicate_removal(self):
        move = Move(5, 5)
        self.pool.remove(move)

        with self.assertRaises(KeyError):
            self.pool.remove(move)

    def test_empty_pool(self):
        pool = MovePool([])

        self.assertFalse(pool)
        self.assertEqual(len(pool), 0)

    def test_random_removals(self):
        for seed in range(100):
            rng = random.Random(seed)

            pool = MovePool(self.moves)
            expected = set(self.moves)

            while pool:
                move = rng.choice(pool.moves)

                pool.remove(move)
                expected.remove(move)

                self.assertEqual(
                    set(pool.moves), expected
                )

                self.assertEqual(
                    len(pool), len(expected)
                )

                self.assertNotIn(move, pool)

                for index, remaining in enumerate(pool.moves):
                    self.assertEqual(
                        pool.positions[
                            (remaining.x, remaining.y)
                        ],
                        index
                    )

            self.assertEqual(pool.positions, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
