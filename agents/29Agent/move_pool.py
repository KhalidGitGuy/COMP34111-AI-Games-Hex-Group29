
class MovePool:
    """Legal move pool with constant-time removal."""

    __slots__ = ("moves", "positions")

    def __init__(self, moves):
        self.moves = list(moves)

        self.positions = {
            (move.x, move.y): index
            for index, move in enumerate(self.moves)
        }

    def __len__(self):
        return len(self.moves)

    def __bool__(self):
        return bool(self.moves)

    def __contains__(self, move):
        if move is None:
            return False

        return (move.x, move.y) in self.positions

    def remove(self, move):
        """Remove a move using swap-and-pop."""

        key = (move.x, move.y)

        index = self.positions.pop(key)

        last_move = self.moves.pop()

        if index < len(self.moves):
            self.moves[index] = last_move

            self.positions[
                (last_move.x, last_move.y)
            ] = index
