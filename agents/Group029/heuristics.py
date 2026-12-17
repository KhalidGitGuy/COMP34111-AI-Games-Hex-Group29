
import random
from functools import lru_cache
from itertools import combinations

from src.Board import Board
from src.Colour import Colour
from src.Move import Move
from src.Tile import Tile


DIRECTIONS = tuple(
    zip(Tile.I_DISPLACEMENTS, Tile.J_DISPLACEMENTS)
)


@lru_cache(maxsize=None)
def neighbours(size, x, y):
    return frozenset(
        (x + dx, y + dy)
        for dx, dy in DIRECTIONS
        if 0 <= x + dx < size
        and 0 <= y + dy < size
    )


@lru_cache(maxsize=None)
def centre_scores(size):
    centre = (size - 1) / 2
    denominator = max(1, size - 1)

    return {
        (x, y): 1.0 - (
            abs(x - centre) + abs(y - centre)
        ) / denominator
        for x in range(size)
        for y in range(size)
    }


@lru_cache(maxsize=None)
def bridge_patterns(size):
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
    endpoints = {}
    connectors = {}

    for pattern in bridge_patterns(size):
        a, b, c, d = pattern

        endpoints.setdefault(a, []).append(pattern)
        endpoints.setdefault(b, []).append(pattern)

        connectors.setdefault(c, []).append(pattern)
        connectors.setdefault(d, []).append(pattern)

    return endpoints, connectors


@lru_cache(maxsize=None)
def cached_move(x, y):
    """Reuse immutable Move objects."""

    return Move(x, y)


@lru_cache(maxsize=None)
def fast_geometry(size):
    """Precompute geometry using flattened cell indices."""

    neighbour_table = tuple(
        tuple(
            nx * size + ny
            for nx, ny in neighbours(size, x, y)
        )
        for x in range(size)
        for y in range(size)
    )

    centres = centre_scores(size)

    centre_table = tuple(
        centres[(x, y)]
        for x in range(size)
        for y in range(size)
    )

    patterns = []

    for a, b, c, d in bridge_patterns(size):

        ai = a[0] * size + a[1]
        bi = b[0] * size + b[1]
        ci = c[0] * size + c[1]
        di = d[0] * size + d[1]

        patterns.append((ai, bi, ci, di))


    return (
        neighbour_table,
        centre_table,
        tuple(patterns)
    )


def find_bridges(board, colour):
    tiles = board.tiles

    return [
        (a, b, c, d)
        for a, b, c, d in bridge_patterns(board.size)
        if tiles[a[0]][a[1]].colour == colour
        and tiles[b[0]][b[1]].colour == colour
        and tiles[c[0]][c[1]].colour is None
        and tiles[d[0]][d[1]].colour is None
    ]


def bridge_repairs(board, colour, last_move=None):
    """Identify legal repairs for attacked bridges."""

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

        if tiles[a[0]][a[1]].colour != colour:
            continue

        if tiles[b[0]][b[1]].colour != colour:
            continue

        c_colour = tiles[c[0]][c[1]].colour
        d_colour = tiles[d[0]][d[1]].colour

        if c_colour == opponent and d_colour is None:
            repairs.add(d)

        elif d_colour == opponent and c_colour is None:
            repairs.add(c)

    return [
        cached_move(x, y)
        for x, y in sorted(repairs)
    ]


def bridge_creation_score(board, move, colour):
    x, y = move.x, move.y
    size = board.size
    tiles = board.tiles

    if not (0 <= x < size and 0 <= y < size):
        return 0

    if tiles[x][y].colour is not None:
        return 0

    endpoints, _ = bridge_index(size)
    position = (x, y)
    score = 0

    for a, b, c, d in endpoints.get(position, ()):

        other = b if a == position else a

        if tiles[other[0]][other[1]].colour != colour:
            continue

        if tiles[c[0]][c[1]].colour is not None:
            continue

        if tiles[d[0]][d[1]].colour is None:
            score += 1

    return score


def move_score(board, move, colour):
    """Full heuristic score for an individual move."""

    x, y = move.x, move.y
    size = board.size
    tiles = board.tiles

    if not (0 <= x < size and 0 <= y < size):
        return float("-inf")

    if tiles[x][y].colour is not None:
        return float("-inf")

    friendly = 0
    enemy = 0

    for nx, ny in neighbours(size, x, y):

        tile_colour = tiles[nx][ny].colour

        if tile_colour == colour:
            friendly += 1

        elif tile_colour is not None:
            enemy += 1

    bridges = bridge_creation_score(
        board, move, colour
    )

    return (
        4.0 * bridges
        + 2.0 * friendly
        + 0.5 * enemy
        + centre_scores(size)[(x, y)]
    )


def fast_rollout_score(board, move, colour):
    """Lightweight heuristic for simulations."""

    x, y = move.x, move.y
    tiles = board.tiles

    score = centre_scores(board.size)[(x, y)]

    for nx, ny in neighbours(board.size, x, y):

        tile_colour = tiles[nx][ny].colour

        if tile_colour == colour:
            score += 2.0

        elif tile_colour is not None:
            score += 0.5

    return score


def prioritise_moves(board, moves, colour):
    """Batch-score moves using a single board snapshot."""

    size = board.size
    count = size * size

    (
        neighbour_table,
        centre_table,
        patterns
    ) = fast_geometry(size)

    # Read board colours only once per expansion.
    cells = [
        tile.colour
        for row in board.tiles
        for tile in row
    ]

    opponent = Colour.opposite(colour)

    bridge_scores = [0] * count
    repairs = set()

    # Evaluate all bridge patterns in one pass.
    for a, b, c, d in patterns:

        a_colour = cells[a]
        b_colour = cells[b]

        if a_colour == colour:

            if b_colour is None:

                if cells[c] is None and cells[d] is None:
                    bridge_scores[b] += 1

            elif b_colour == colour:

                c_colour = cells[c]
                d_colour = cells[d]

                if c_colour == opponent and d_colour is None:
                    repairs.add(d)

                elif d_colour == opponent and c_colour is None:
                    repairs.add(c)

        elif a_colour is None and b_colour == colour:

            if cells[c] is None and cells[d] is None:
                bridge_scores[a] += 1

    scored_moves = []

    for move in moves:

        x, y = move.x, move.y

        if not (0 <= x < size and 0 <= y < size):
            scored_moves.append(
                (False, float("-inf"), move)
            )
            continue

        index = x * size + y

        if cells[index] is not None:
            scored_moves.append(
                (False, float("-inf"), move)
            )
            continue

        friendly = 0
        enemy = 0

        for neighbour in neighbour_table[index]:

            tile_colour = cells[neighbour]

            if tile_colour == colour:
                friendly += 1

            elif tile_colour is not None:
                enemy += 1

        score = (
            4.0 * bridge_scores[index]
            + 2.0 * friendly
            + 0.5 * enemy
            + centre_table[index]
        )

        scored_moves.append(
            (index in repairs, score, move)
        )

    # Stable ordering preserves the original tie behaviour.
    scored_moves.sort(
        key=lambda item: (item[0], item[1]),
        reverse=True
    )

    return [
        item[2]
        for item in scored_moves
    ]


def rollout_move(
    board,
    moves,
    colour,
    last_move=None,
    sample_size=2,
    *,
    pool=None
):
    """Fast rollout with tactical bridge protection."""

    count = len(moves)

    if count == 0:
        return None

    if count == 1:
        return moves[0]

    repairs = bridge_repairs(
        board, colour, last_move
    )

    if repairs:

        available = moves if pool is None else pool
        legal_repairs = [
            move for move in repairs
            if move in available
        ]

        if legal_repairs:
            return random.choice(legal_repairs)

    # Preserve 50% random exploration.
    if random.random() < 0.50:
        return random.choice(moves)

    sample_count = min(
        max(1, sample_size),
        count
    )

    # Avoid the general sampling overhead when
    # selecting the usual two distinct candidates.
    if sample_count == 2:

        first_index = random.randrange(count)
        second_index = random.randrange(count - 1)

        if second_index >= first_index:
            second_index += 1

        first = moves[first_index]
        second = moves[second_index]

        first_score = fast_rollout_score(
            board, first, colour
        )

        second_score = fast_rollout_score(
            board, second, colour
        )

        if second_score > first_score:
            return second

        return first

    candidates = random.sample(
        moves,
        sample_count
    )

    return max(
        candidates,
        key=lambda move: fast_rollout_score(
            board, move, colour
        )
    )


@lru_cache(maxsize=None)
def rollout_geometry(size):
    neighbours, centres, patterns = fast_geometry(size)
    repairs = [[] for _ in range(size * size)]
    for first, second, left, right in patterns:
        repairs[left].append((first, second, right))
        repairs[right].append((first, second, left))
    return neighbours, centres, tuple(tuple(row) for row in repairs)


def indexed_rollout_move(cells, moves, colour, previous, geometry):
    count = len(moves)
    if count == 1:
        return moves[0]

    neighbours, centres, repairs = geometry
    if previous is not None:
        replies = {
            reply for first, second, reply in repairs[previous]
            if cells[first] == colour and cells[second] == colour
            and cells[reply] is None
        }
    else:
        replies = set()
        for attacked, attacked_colour in enumerate(cells):
            if attacked_colour is None or attacked_colour == colour:
                continue
            for first, second, reply in repairs[attacked]:
                if (cells[first] == colour and cells[second] == colour
                        and cells[reply] is None):
                    replies.add(reply)

    if replies:
        return random.choice(sorted(replies))

    if random.random() < 0.50:
        return random.choice(moves)

    first = random.randrange(count)
    second = random.randrange(count - 1)
    if second >= first:
        second += 1

    first_move, second_move = moves[first], moves[second]
    first_score = _indexed_score(cells, first_move, colour, neighbours, centres)
    second_score = _indexed_score(cells, second_move, colour, neighbours, centres)
    return second_move if second_score > first_score else first_move


def _indexed_score(cells, index, colour, neighbours, centres):
    score = centres[index]
    for neighbour in neighbours[index]:
        value = cells[neighbour]
        if value == colour:
            score += 2.0
        elif value is not None:
            score += 0.5
    return score
