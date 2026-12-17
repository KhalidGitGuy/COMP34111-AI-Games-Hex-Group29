from functools import lru_cache
from math import sqrt, log, inf
from copy import deepcopy
from time import perf_counter
import random

from agents.Group029.node import MCTSNode
from agents.Group029.heuristics import (
    cached_move, indexed_rollout_move, prioritise_moves, rollout_geometry
)
from agents.Group029.connectivity import HexConnectivity

from src.Board import Board
from src.Move import Move
from src.Colour import Colour


@lru_cache(maxsize=None)
def _board_moves(size):
    return tuple(cached_move(x, y) for x in range(size) for y in range(size))


class MCTS:
    """MCTS with RAVE, Hex heuristics, tactical detection, 
    Union-Find, and fast move removal."""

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
        use_tactics: bool = False,
        pie_opening: bool = False
    ):
        self.game = game
        self.c = exploration
        self.root = MCTSNode(data=None)
        self.colour = colour
        self.iter = iter
        self.max_depth = max_depth
        self.c_rave = stop_rave

        self.use_heuristics = use_heuristics
        self.prune_limit = prune_limit
        self.use_tactics = use_tactics

        self.pie_opening = pie_opening
        self.played_moves = []

    def tactical_candidates(self, moves, colour, connectivity=None):
        opponent = Colour.opposite(colour)
        if self.game.size ** 2 - len(moves) < self.game.size - 2:
            return moves

        conn = connectivity if connectivity is not None else HexConnectivity(self.game)
        size = conn.size
        cells = conn.cells
        counts = {
            Colour.RED: sum(
                Colour.RED in cells[start:start + size]
                for start in range(0, len(cells), size)
            ),
            Colour.BLUE: sum(
                Colour.BLUE in cells[start::size] for start in range(size)
            )
        }
        if counts[colour] >= self.game.size - 1:
            for move in moves:
                if conn.would_win(move.x, move.y, colour):
                    return [move]

        if counts[opponent] >= self.game.size - 1:
            threats = [m for m in moves if conn.would_win(m.x, m.y, opponent)]
            if len(threats) == 1:
                return threats
            if threats:
                return moves

        if counts[colour] >= self.game.size - 2:
            own = conn.winning_pairs(moves, colour)
            for move in moves:
                if len(own.get(move, ())) >= 2:
                    return [move]

        if counts[opponent] >= self.game.size - 2:
            replies = conn.winning_pairs(moves, opponent)
            safe = None
            for move, targets in replies.items():
                if len(targets) < 2:
                    continue
                blocks = {move}
                if len(targets) == 2:
                    blocks.update(targets)
                safe = blocks if safe is None else safe & blocks
            if safe:
                return [m for m in moves if m in safe]

        return moves

    def tactical_move(self, moves) -> Move | None:
        """Detect immediate wins and forced defensive moves."""
        candidates = self.tactical_candidates(moves, self.colour)
        return candidates[0] if len(candidates) == 1 else None

    def run(self, deadline=None) -> Move:
        """Run MCTS without modifying the original board."""

        original_game = self.game
        self.game = deepcopy(original_game)

        self.root = MCTSNode(data=None)

        try:
            legal_moves = self.get_empty_mv()

            if not legal_moves:
                raise ValueError("No legal moves available")

            original_connectivity = HexConnectivity(self.game)
            if (original_connectivity.has_won(self.colour)
                    or original_connectivity.has_won(Colour.opposite(self.colour))):
                raise ValueError("Game has already ended")

            # Root-level tactical detection.
            # Avoid expensive search when the move is forced.
            if self.use_tactics:
                legal_moves = self.tactical_candidates(
                    legal_moves, self.colour, original_connectivity
                )

            if len(legal_moves) == 1:
                return legal_moves[0]

            for _ in range(max(1, self.iter)):
                if deadline is not None and perf_counter() >= deadline:
                    break
                self.played_moves = []
                connectivity = original_connectivity.copy()

                selected, col = self.select(self.root, self.colour, connectivity)

                candidates = legal_moves if selected is self.root else None
                if self.expand(selected, col, candidates, connectivity):
                    sim_node = self.get_best_child(
                        selected, col
                    )

                    move = sim_node.data

                    self.game.set_tile_colour(move.x, move.y, col)
                    connectivity.add_move(move.x, move.y, col)
                    self.played_moves.append((move, col))

                    tree_moves = len(self.played_moves)
                    score = self.simulate(Colour.opposite(col), connectivity=connectivity)

                else:
                    sim_node = selected
                    tree_moves = len(self.played_moves)
                    score = self.simulate(col, connectivity=connectivity)

                self.backpropagate(sim_node, score)

                # Restore the original board position.
                for move, _ in self.played_moves[:tree_moves]:
                    self.game.set_tile_colour(move.x, move.y, None)

            if not self.root.children:
                return legal_moves[0]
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

        colour = self.colour if col is None else col
        sign = 1 if colour == self.colour else -1
        pie = self.pie_opening and node.parent is self.root
        return self._uct_score(node, log(max(1, total_visits)), sign, pie)

    def _uct_score(self, node, log_visits, sign, pie):
        visits = node.visits
        if visits == 0:
            return inf

        exploit = sign * node.wins / visits
        explore = self.c * sqrt(log_visits / visits)

        if (
            visits < self.c_rave
            and node.r_visits > 0
        ):
            rave = sign * node.r_wins / node.r_visits

            alpha = 1.0 - visits / self.c_rave

            exploit = (
                alpha * rave
                + (1.0 - alpha) * exploit
            )

        if pie:
            exploit = -abs(exploit)
        return exploit + explore

    def get_empty_mv(self) -> list[Move]:
        """Return all legal empty board positions."""

        return [
            cached_move(tile.x, tile.y)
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

        log_visits = log(max(1, node.visits))
        sign = 1 if col == self.colour else -1
        pie = self.pie_opening and node is self.root
        best, best_score = None, -inf
        for child in node.children:
            if child.visits == 0:
                return child
            score = self._uct_score(child, log_visits, sign, pie)
            if best is None or score > best_score:
                best, best_score = child, score
        if best is None:
            raise ValueError("No children to select")
        return best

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
                (-abs(child.wins) if self.pie_opening else child.wins)
                / max(1, child.visits)
            )
        )

        return best.data

    def select(self, node: MCTSNode, col, connectivity=None):
        """Traverse the tree using UCT and RAVE."""

        while node.children:
            child = self.get_best_child(node, col)

            move = child.data

            self.game.set_tile_colour(
                move.x, move.y, col
            )

            if connectivity is not None:
                connectivity.add_move(move.x, move.y, col)
            self.played_moves.append((move, col))

            node = child
            col = Colour.opposite(col)

        return node, col

    def expand(self, node: MCTSNode, col, candidates=None, connectivity=None) -> bool:
        """Expand promising legal moves."""

        conn = connectivity if connectivity is not None else HexConnectivity(self.game)
        if conn.has_won(self.colour) or conn.has_won(Colour.opposite(self.colour)):
            return False

        moves = candidates
        if moves is None:
            moves = [move for move, cell in zip(_board_moves(conn.size), conn.cells)
                     if cell is None]
            if self.use_tactics and moves:
                moves = self.tactical_candidates(moves, col, conn)

        if not moves:
            return False

        # Heuristic-guided move ordering.
        if self.use_heuristics and len(moves) > 1:
            moves = prioritise_moves(
                self.game,
                moves,
                col
            )

            # Optional move pruning.
            if (
                self.prune_limit is not None
                and self.prune_limit > 0
                and not (self.pie_opening and node is self.root)
                and len(moves) > self.prune_limit
            ):
                moves = moves[:self.prune_limit]

        else:
            random.shuffle(moves)

        for move in moves:
            node.children.append(MCTSNode(data=move, parent=node))

        return True

    def simulate(self, col, depth=0, *, connectivity=None) -> int:
        """Optimised rollout using Union-Find
        and constant-time legal move removal."""

        update_board = connectivity is None
        if update_board:
            connectivity = HexConnectivity(self.game)

        if connectivity.has_won(self.colour):
            return 1
        if connectivity.has_won(Colour.opposite(self.colour)):
            return -1

        size = connectivity.size
        cells = connectivity.cells
        moves = _board_moves(size)
        geometry = rollout_geometry(size) if self.use_heuristics else None

        # Initialise the fast legal move pool.
        pool = [index for index, cell in enumerate(cells) if cell is None]
        positions = [0] * len(cells)
        for position, index in enumerate(pool):
            positions[index] = position

        previous = None
        if self.played_moves:
            move, _ = self.played_moves[-1]
            previous = move.x * size + move.y

        red, blue = Colour.RED, Colour.BLUE
        while pool and depth < self.max_depth:
            if geometry is None:
                index = random.choice(pool)
            else:
                index = indexed_rollout_move(cells, pool, col, previous, geometry)

            move = moves[index]
            if update_board:
                self.game.set_tile_colour(move.x, move.y, col)

            # Incrementally update connectivity.
            connectivity.add_index(index, col)

            # Record moves for AMAF/RAVE.
            self.played_moves.append((move, col))

            # Fast winner detection.
            if connectivity.has_won(col):
                return 1 if col == self.colour else -1

            # Constant-time swap-and-pop removal.
            position = positions[index]
            last = pool.pop()
            if position < len(pool):
                pool[position] = last
                positions[last] = position

            previous = index
            col = blue if col == red else red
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

        size = self.game.size
        played_colours = None
        if self.c_rave > 0:
            played_colours = [None] * (size * size)
            for move, colour in self.played_moves:
                played_colours[move.x * size + move.y] = colour

        opponent = Colour.opposite(self.colour)
        for depth, current in enumerate(path):
            current.visit()
            current.add_win(score)

            if played_colours is None:
                continue

            next_colour = self.colour if depth % 2 == 0 else opponent
            for child in current.children:
                move = child.data
                if played_colours[move.x * size + move.y] == next_colour:
                    child.add_r_win(score)
                    child.r_visit()
