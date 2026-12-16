
from math import sqrt, log, inf
from copy import deepcopy
import random

from node import MCTSNode
from heuristics import rollout_move, prioritise_moves
from connectivity import HexConnectivity
from move_pool import MovePool

from src.Board import Board
from src.Move import Move
from src.Colour import Colour


class MCTS:
    """Optimised Monte Carlo Tree Search with RAVE,
    Hex heuristics, tactical detection, Union-Find
    and fast move removal."""

    def __init__(
        self,
        game: Board,
        colour,
        exploration: float = sqrt(2),
        iter: int = 1000,
        max_depth: int = 1000,
        stop_rave: int = 200,
        use_heuristics: bool = True,
        prune_limit: int | None = None,
        use_tactics: bool = False
    ):
        self.game = game
        self.c = exploration
        self.root = MCTSNode(data=None, children=[])
        self.colour = colour
        self.iter = iter
        self.max_depth = max_depth
        self.c_rave = stop_rave

        self.use_heuristics = use_heuristics
        self.prune_limit = prune_limit
        self.use_tactics = use_tactics

        self.r_nodes = []
        self.played_moves = []

    def tactical_move(self, moves) -> Move | None:
        """Detect immediate wins and forced defensive moves."""

        connectivity = HexConnectivity(self.game)
        opponent = Colour.opposite(self.colour)

        # Priority 1: Win immediately whenever possible.
        for move in moves:
            if connectivity.would_win(
                move.x, move.y, self.colour
            ):
                return move

        # Priority 2: Detect immediate opponent victories.
        threats = [
            move
            for move in moves
            if connectivity.would_win(
                move.x, move.y, opponent
            )
        ]

        # A single immediate threat must be blocked.
        if len(threats) == 1:
            return threats[0]

        # Multiple immediate threats cannot all be
        # blocked with one ordinary move.
        # Allow MCTS to evaluate the position.
        return None

    def run(self) -> Move:
        """Run MCTS without modifying the original board."""

        original_game = self.game
        self.game = deepcopy(original_game)

        initial_board = [
            [tile.colour for tile in row]
            for row in self.game.tiles
        ]

        self.root = MCTSNode(data=None, children=[])

        try:
            legal_moves = self.get_empty_mv()

            if not legal_moves:
                raise ValueError("No legal moves available")

            if (
                self.game.has_ended(self.colour)
                or self.game.has_ended(
                    Colour.opposite(self.colour)
                )
            ):
                raise ValueError("Game has already ended")

            # Root-level tactical detection.
            # Avoid expensive search when the move is forced.
            if self.use_tactics:
                forced_move = self.tactical_move(legal_moves)

                if forced_move is not None:
                    return forced_move

            if len(legal_moves) == 1:
                return legal_moves[0]

            for _ in range(max(1, self.iter)):
                self.r_nodes = []
                self.played_moves = []

                selected, col = self.select(
                    self.root, self.colour
                )

                if self.expand(selected, col):
                    sim_node = self.get_best_child(
                        selected, col
                    )

                    move = sim_node.data

                    self.game.set_tile_colour(
                        move.x, move.y, col
                    )

                    self.played_moves.append((move, col))

                    score = self.simulate(
                        sim_node,
                        Colour.opposite(col)
                    )

                else:
                    sim_node = selected
                    score = self.simulate(sim_node, col)

                self.backpropagate(sim_node, score)

                # Restore the original board position.
                for x in range(self.game.size):
                    for y in range(self.game.size):
                        self.game.set_tile_colour(
                            x, y, initial_board[x][y]
                        )

            return self.best_move()

        finally:
            self.game = original_game

    def uct(
        self,
        node: MCTSNode,
        total_visits: int = 1,
        col=None
    ) -> float:
        """Calculate UCT with optional RAVE blending."""

        if node.visits == 0:
            return inf

        if col is None:
            col = self.colour

        sign = 1 if col == self.colour else -1

        exploit = sign * node.wins / node.visits

        explore = self.c * sqrt(
            log(max(1, total_visits)) / node.visits
        )

        if (
            self.c_rave > 0
            and node.visits < self.c_rave
            and node.r_visits > 0
        ):
            rave = sign * node.r_wins / node.r_visits

            alpha = max(
                0.0,
                1.0 - node.visits / self.c_rave
            )

            exploit = (
                alpha * rave
                + (1.0 - alpha) * exploit
            )

        return exploit + explore

    def get_empty_mv(self) -> list[Move]:
        """Return all legal empty board positions."""

        return [
            Move(tile.x, tile.y)
            for row in self.game.tiles
            for tile in row
            if tile.colour is None
        ]

    def get_best_child(
        self,
        node: MCTSNode,
        col=None
    ) -> MCTSNode:
        """Select the child with the highest UCT value."""

        if col is None:
            col = self.colour

        return max(
            node.children,
            key=lambda child: self.uct(
                child,
                total_visits=node.visits,
                col=col
            )
        )

    def best_move(self) -> Move:
        """Return the most visited move at the root."""

        if not self.root.children:
            moves = self.get_empty_mv()

            if not moves:
                raise ValueError("No legal moves available")

            return random.choice(moves)

        best = max(
            self.root.children,
            key=lambda child: (
                child.visits,
                child.wins / max(1, child.visits)
            )
        )

        return best.data

    def select(self, node: MCTSNode, col):
        """Traverse the tree using UCT and RAVE."""

        while node.children:
            child = self.get_best_child(node, col)

            move = child.data

            self.game.set_tile_colour(
                move.x, move.y, col
            )

            self.played_moves.append((move, col))

            node = child
            col = Colour.opposite(col)

        return node, col

    def expand(self, node: MCTSNode, col) -> bool:
        """Expand promising legal moves."""

        if (
            self.game.has_ended(self.colour)
            or self.game.has_ended(
                Colour.opposite(self.colour)
            )
        ):
            return False

        moves = self.get_empty_mv()

        if not moves:
            return False

        # Heuristic-guided move ordering.
        if self.use_heuristics:
            moves = prioritise_moves(
                self.game,
                moves,
                col
            )

            # Optional move pruning.
            if (
                self.prune_limit is not None
                and self.prune_limit > 0
                and len(moves) > self.prune_limit
            ):
                moves = moves[:self.prune_limit]

        else:
            random.shuffle(moves)

        for move in moves:
            node.add_child(
                MCTSNode(
                    data=move,
                    children=[],
                    parent=node
                )
            )

        return True

    def simulate(
        self,
        node: MCTSNode,
        col,
        depth=0
    ) -> int:
        """Optimised rollout using Union-Find
        and constant-time legal move removal."""

        connectivity = HexConnectivity(self.game)

        if connectivity.has_won(self.colour):
            return 1

        if connectivity.has_won(
            Colour.opposite(self.colour)
        ):
            return -1

        # Initialise the fast legal move pool.
        pool = MovePool(self.get_empty_mv())

        last_move = (
            self.played_moves[-1][0]
            if self.played_moves
            else None
        )

        while pool and depth < self.max_depth:

            if self.use_heuristics:
                sim_mv = rollout_move(
                    self.game,
                    pool.moves,
                    col,
                    last_move
                )

                # Constant-time membership check.
                if sim_mv not in pool:
                    sim_mv = random.choice(pool.moves)

            else:
                sim_mv = random.choice(pool.moves)

            # Apply the selected move.
            self.game.set_tile_colour(
                sim_mv.x,
                sim_mv.y,
                col
            )

            # Incrementally update connectivity.
            connectivity.add_move(
                sim_mv.x,
                sim_mv.y,
                col
            )

            # Record moves for AMAF/RAVE.
            self.played_moves.append((sim_mv, col))

            # Constant-time swap-and-pop removal.
            pool.remove(sim_mv)

            # Fast winner detection.
            if connectivity.has_won(col):
                return 1 if col == self.colour else -1

            last_move = sim_mv
            col = Colour.opposite(col)
            depth += 1

        return 0

    def backpropagate(
        self,
        node: MCTSNode,
        score: int
    ):
        """Update standard MCTS and RAVE statistics."""

        path = []
        current = node

        while current is not None:
            path.append(current)
            current = current.parent

        path.reverse()

        for depth, current in enumerate(path):
            current.visit()
            current.add_win(score)

            next_colour = (
                self.colour
                if depth % 2 == 0
                else Colour.opposite(self.colour)
            )

            if not current.children:
                continue

            if self.c_rave <= 0:
                continue

            # AMAF/RAVE: consider moves played later
            # in this simulation by the same player.
            later_moves = {
                move
                for move, colour
                in self.played_moves[depth:]
                if colour == next_colour
            }

            for child in current.children:
                if child.data in later_moves:
                    child.add_r_win(score)
                    child.r_visit()
