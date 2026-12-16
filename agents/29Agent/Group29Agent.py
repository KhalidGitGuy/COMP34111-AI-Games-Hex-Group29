
import sys
from pathlib import Path

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcts import MCTS


class Group29Agent(AgentBase):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 1000
        self.use_heuristics = True
        self.prune_limit = 20
        self.use_tactics = True

    def make_move(
        self,
        turn: int,
        board: Board,
        opp_move: Move | None
    ) -> Move:

        search = MCTS(
            game=board,
            colour=self.colour,
            iter=self.iterations,
            use_heuristics=self.use_heuristics,
            prune_limit=self.prune_limit,
            use_tactics=self.use_tactics
        )

        return search.run()


class BaselineAgent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.use_heuristics = False
        self.prune_limit = None
        self.use_tactics = False


class HeuristicAgent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.use_heuristics = True
        self.prune_limit = None
        self.use_tactics = False


class Prune10Agent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 10
        self.use_tactics = False


class Prune20Agent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 20
        self.use_tactics = False


class Prune30Agent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 30
        self.use_tactics = False


class Prune40Agent(Group29Agent):

    def __init__(self, colour: Colour):
        super().__init__(colour)

        self.iterations = 500
        self.prune_limit = 40
        self.use_tactics = False


class TacticalAgent(Group29Agent):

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
