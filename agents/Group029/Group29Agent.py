from math import sqrt
from time import perf_counter

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group029.mcts import MCTS


class Group29Agent(AgentBase):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.time_left = 280.0
        self.iterations = 1250
        self.exploration = 0.7
        self.stop_rave = 400
        self.use_heuristics = True
        self.prune_limit = 24
        self.use_tactics = True

    def make_move(
        self,
        turn: int,
        board: Board,
        opp_move: Move | None
    ) -> Move:

        started = perf_counter()
        try:
            empty = sum(t.colour is None for row in board.tiles for t in row)
            if (turn == 2 and self.colour == Colour.BLUE
                    and empty == board.size ** 2 - 1
                    and opp_move is not None and not opp_move.is_swap()
                    and 0 <= opp_move.x < board.size and 0 <= opp_move.y < board.size
                    and board.tiles[opp_move.x][opp_move.y].colour == Colour.RED):
                centre = (board.size - 1) / 2
                dx, dy = opp_move.x - centre, opp_move.y - centre
                if max(abs(dx), abs(dy), abs(dx + dy)) <= board.size // 6:
                    return Move(-1, -1)

            turns_left = max(1, (empty + 1) // 2)
            allowance = min(10.0, self.time_left / turns_left)
            search = MCTS(
                game=board,
                colour=self.colour,
                iter=self.iterations,
                exploration=self.exploration,
                stop_rave=self.stop_rave,
                use_heuristics=self.use_heuristics,
                prune_limit=self.prune_limit,
                use_tactics=self.use_tactics,
                pie_opening=(turn == 1 and self.colour == Colour.RED
                             and empty == board.size ** 2)
            )
            return search.run(deadline=started + allowance)
        finally:
            elapsed = perf_counter() - started
            self.time_left = max(0.0, self.time_left - elapsed)


class _BenchmarkAgent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.exploration = sqrt(2)
        self.stop_rave = 200


class BaselineAgent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.use_heuristics = False
        self.prune_limit = None
        self.use_tactics = False


class HeuristicAgent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.use_heuristics = True
        self.prune_limit = None
        self.use_tactics = False


class Prune10Agent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 10
        self.use_tactics = False


class Prune20Agent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 20
        self.use_tactics = False


class Prune30Agent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 30
        self.use_tactics = False


class Prune40Agent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 40
        self.use_tactics = False


class TacticalAgent(_BenchmarkAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.use_heuristics = True
        self.prune_limit = 20
        self.use_tactics = True


class Tactical1000Agent(TacticalAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 1000


class Tactical2000Agent(TacticalAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 2000


class Tactical3000Agent(TacticalAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 3000


class Tactical5000Agent(TacticalAgent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 5000
