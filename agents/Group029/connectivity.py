
from functools import lru_cache

from src.Colour import Colour
from src.Tile import Tile


@lru_cache(maxsize=None)
def neighbour_indices(size):
    """Precompute neighbouring cell indices."""

    directions = tuple(
        zip(
            Tile.I_DISPLACEMENTS,
            Tile.J_DISPLACEMENTS
        )
    )

    return tuple(
        tuple(
            (x + dx) * size + (y + dy)
            for dx, dy in directions
            if 0 <= x + dx < size
            and 0 <= y + dy < size
        )
        for x in range(size)
        for y in range(size)
    )


class UnionFind:
    """Disjoint set with path compression and union by size."""

    def __init__(self, size):
        self.parent = list(range(size))
        self.weight = [1] * size

    def copy(self):
        clone = object.__new__(UnionFind)
        clone.parent = self.parent.copy()
        clone.weight = self.weight.copy()
        return clone

    def find(self, node):
        parent = self.parent

        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]

        return node

    def union(self, a, b):
        root_a = self.find(a)
        root_b = self.find(b)

        if root_a == root_b:
            return

        if self.weight[root_a] < self.weight[root_b]:
            root_a, root_b = root_b, root_a

        self.parent[root_b] = root_a
        self.weight[root_a] += self.weight[root_b]

    def connected(self, a, b):
        return self.find(a) == self.find(b)


class HexConnectivity:
    """Incremental winner detection for Hex simulations."""

    def __init__(self, board):
        self.size = board.size
        self.count = self.size * self.size

        # Virtual nodes representing opposite edges.
        self.start = self.count
        self.end = self.count + 1

        self.red = UnionFind(self.count + 2)
        self.blue = UnionFind(self.count + 2)

        self.cells = [None] * self.count
        self.neighbours = neighbour_indices(self.size)

        # Initialise from the existing board position.
        for x in range(self.size):
            for y in range(self.size):
                colour = board.tiles[x][y].colour

                if colour is not None:
                    self.add_move(x, y, colour)

    def copy(self):
        clone = object.__new__(HexConnectivity)
        clone.__dict__ = self.__dict__.copy()
        clone.cells = self.cells.copy()
        clone.red = self.red.copy()
        clone.blue = self.blue.copy()
        return clone

    def add_move(self, x, y, colour):
        size = self.size
        if not (0 <= x < size and 0 <= y < size):
            raise ValueError("Invalid coordinates")
        self.add_index(x * size + y, colour)

    def add_index(self, index, colour):
        """Update connectivity after placing a stone."""

        size = self.size
        if not 0 <= index < self.count:
            raise ValueError("Invalid coordinates")

        if colour not in (Colour.RED, Colour.BLUE):
            raise ValueError("Invalid colour")

        if self.cells[index] is not None:
            raise ValueError("Cell already occupied")

        self.cells[index] = colour

        x, y = divmod(index, size)
        if colour == Colour.RED:
            uf = self.red

            if x == 0:
                uf.union(index, self.start)

            if x == size - 1:
                uf.union(index, self.end)

        else:
            uf = self.blue

            if y == 0:
                uf.union(index, self.start)

            if y == size - 1:
                uf.union(index, self.end)

        # Connect neighbouring stones of the same colour.
        for neighbour in self.neighbours[index]:
            if self.cells[neighbour] == colour:
                uf.union(index, neighbour)

    def has_won(self, colour):
        """Check whether a player has connected both edges."""

        if colour == Colour.RED:
            return self.red.connected(
                self.start, self.end
            )

        if colour == Colour.BLUE:
            return self.blue.connected(
                self.start, self.end
            )

        raise ValueError("Invalid colour")

    def would_win(self, x, y, colour):
        """Check whether a legal move would immediately win."""

        size = self.size

        if not (0 <= x < size and 0 <= y < size):
            return False

        index = x * size + y

        if self.cells[index] is not None:
            return False

        if colour == Colour.RED:
            uf = self.red
            touches_start = x == 0
            touches_end = x == size - 1

        elif colour == Colour.BLUE:
            uf = self.blue
            touches_start = y == 0
            touches_end = y == size - 1

        else:
            raise ValueError("Invalid colour")

        start_root = uf.find(self.start)
        end_root = uf.find(self.end)

        # The player already has a winning connection.
        if start_root == end_root:
            return True

        # Check neighbouring friendly components.
        for neighbour in self.neighbours[index]:

            if self.cells[neighbour] != colour:
                continue

            root = uf.find(neighbour)

            if root == start_root:
                touches_start = True

            if root == end_root:
                touches_end = True

            if touches_start and touches_end:
                return True

        return touches_start and touches_end

    def winning_pairs(self, moves, colour):
        uf = self.red if colour == Colour.RED else self.blue
        start, end = uf.find(self.start), uf.find(self.end)
        if start == end:
            return {}

        starts = {}
        ends = {}
        by_component = {}
        for move in moves:
            i = move.x * self.size + move.y
            axis = move.x if colour == Colour.RED else move.y
            roots = {uf.find(j) for j in self.neighbours[i]
                     if self.cells[j] == colour}
            near_start = axis == 0 or start in roots
            near_end = axis == self.size - 1 or end in roots
            if near_start and not near_end:
                starts[i] = (move, roots)
            elif near_end and not near_start:
                ends[i] = move
                for root in roots:
                    by_component.setdefault(root, set()).add(i)

        pairs = {}
        for i, (first, roots) in starts.items():
            partners = ends.keys() & self.neighbours[i]
            for root in roots:
                partners.update(by_component.get(root, ()))
            for j in partners:
                second = ends[j]
                pairs.setdefault(first, set()).add(second)
                pairs.setdefault(second, set()).add(first)
        return pairs

