
import random
from functools import lru_cache
from itertools import combinations

from src.Board import Board
from src.Colour import Colour
from src.Move import Move
from src.Tile import Tile


DIRECTIONS = tuple(zip(
    Tile.I_DISPLACEMENTS,
    Tile.J_DISPLACEMENTS
))


@lru_cache(maxsize=None)
def neighbours(size, x, y):
    """Return valid neighbouring cells."""
    return frozenset(
        (x + dx, y + dy)
        for dx, dy in DIRECTIONS
        if 0 <= x + dx < size
        and 0 <= y + dy < size
    )


@lru_cache(maxsize=None)
def bridge_patterns(size):
    """Precompute possible bridge configurations."""
    patterns = set()

    for x in range(size):
        for y in range(size):
            adjacent = sorted(neighbours(size, x, y))

            for a, b in combinations(adjacent, 2):
                if b in neighbours(size, *a):
                    continue

                shared = (
                    neighbours(size, *a)
                    & neighbours(size, *b)
                )

                if len(shared) == 2:
                    patterns.add(
                        (a, b, *sorted(shared))
                    )

    return tuple(sorted(patterns))


@lru_cache(maxsize=None)
def bridge_index(size):
    """Index bridges by endpoints and connecting cells."""
    endpoints = {}
    connectors = {}

    for pattern in bridge_patterns(size):
        a, b, c, d = pattern

        endpoints.setdefault(a, []).append(pattern)
        endpoints.setdefault(b, []).append(pattern)

        connectors.setdefault(c, []).append(pattern)
        connectors.setdefault(d, []).append(pattern)

    return endpoints, connectors


def find_bridges(board: Board, colour: Colour):
    """Identify intact friendly bridges."""
    tiles = board.tiles
    bridges = []

    for a, b, c, d in bridge_patterns(board.size):
        if (
            tiles[a[0]][a[1]].colour == colour
            and tiles[b[0]][b[1]].colour == colour
            and tiles[c[0]][c[1]].colour is None
            and tiles[d[0]][d[1]].colour is None
        ):
            bridges.append((a, b, c, d))

    return bridges


def bridge_repairs(board: Board, colour: Colour,
                   last_move=None):
    """Find available moves that repair attacked bridges."""
    tiles = board.tiles
    opponent = Colour.opposite(colour)
    repairs = set()

    if last_move is not None:
        _, connectors = bridge_index(board.size)
        patterns = connectors.get(
            (last_move.x, last_move.y), ()
        )
    else:
        patterns = bridge_patterns(board.size)

    for a, b, c, d in patterns:
        if (
            tiles[a[0]][a[1]].colour != colour
            or tiles[b[0]][b[1]].colour != colour
        ):
            continue

        c_colour = tiles[c[0]][c[1]].colour
        d_colour = tiles[d[0]][d[1]].colour

        if c_colour == opponent and d_colour is None:
            repairs.add(Move(*d))

        elif d_colour == opponent and c_colour is None:
            repairs.add(Move(*c))

    return sorted(repairs, key=lambda m: (m.x, m.y))


def bridge_creation_score(board: Board,
                          move: Move,
                          colour: Colour):
    """Count intact bridges created by a candidate move."""
    x, y = move.x, move.y
    size = board.size
    tiles = board.tiles

    if not (0 <= x < size and 0 <= y < size):
        return 0

    if tiles[x][y].colour is not None:
        return 0

    endpoints, _ = bridge_index(size)
    score = 0

    for a, b, c, d in endpoints.get((x, y), ()):
        other = b if a == (x, y) else a

        if (
            tiles[other[0]][other[1]].colour == colour
            and tiles[c[0]][c[1]].colour is None
            and tiles[d[0]][d[1]].colour is None
        ):
            score += 1

    return score


def move_score(board: Board, move: Move,
               colour: Colour):
    """Evaluate a move using lightweight local features."""
    x, y = move.x, move.y
    size = board.size
    tiles = board.tiles

    if not (0 <= x < size and 0 <= y < size):
        return float("-inf")

    if tiles[x][y].colour is not None:
        return float("-inf")

    opponent = Colour.opposite(colour)
    friendly = 0
    enemy = 0

    for nx, ny in neighbours(size, x, y):
        tile_colour = tiles[nx][ny].colour

        if tile_colour == colour:
            friendly += 1
        elif tile_colour == opponent:
            enemy += 1

    bridges = bridge_creation_score(
        board, move, colour
    )

    centre = (size - 1) / 2

    centre_score = (
        1.0
        - (abs(x - centre) + abs(y - centre))
        / max(1, size - 1)
    )

    return (
        4.0 * bridges
        + 2.0 * friendly
        + 0.5 * enemy
        + centre_score
    )


def prioritise_moves(board: Board, moves,
                     colour: Colour):
    """Order legal moves without permanently removing any."""
    repairs = set(bridge_repairs(board, colour))

    return sorted(
        moves,
        key=lambda move: (
            move in repairs,
            move_score(board, move, colour)
        ),
        reverse=True
    )


def rollout_move(board: Board, moves,
                 colour: Colour, last_move=None,
                 sample_size=4):
    """Select a lightweight heuristic-guided rollout move."""
    if not moves:
        return None

    repairs = bridge_repairs(
        board, colour, last_move
    )

    if repairs:
        legal_repairs = [
            move for move in repairs
            if move in moves
        ]

        if legal_repairs:
            return random.choice(legal_repairs)

    # Preserve some randomness during simulations.
    if random.random() < 0.20:
        return random.choice(moves)

    # Evaluate a small sample instead of every legal move.
    candidates = random.sample(
        moves,
        min(max(1, sample_size), len(moves))
    )

    return max(
        candidates,
        key=lambda move: move_score(
            board, move, colour
        )
    )
