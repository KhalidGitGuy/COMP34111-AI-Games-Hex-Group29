from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move
from .mcts import MCTS

class MyAgent(AgentBase):

    def __init__(self, colour):
        super().__init__(colour)

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        mcts = MCTS(game=board, colour=self.colour, iter=500)
        return mcts.run()