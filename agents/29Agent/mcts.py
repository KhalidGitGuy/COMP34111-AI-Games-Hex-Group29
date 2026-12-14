from math import sqrt
from math import log
from math import inf
import random
from copy import deepcopy

from node import MCTSNode

from src.Board import Board
from src.Move import Move
from src.Colour import Colour

class MCTS:
    """Contains functionality to run through MCTS
    
    Attributes:
        game: Contains functionality for the given game e.g. Board
        c (float): Exploration constant for UCT
        root (MCTSNode): Empty node representing no moves made,
            each node contains a move on the board
        colour: The var representing the player MCTS is playing for e.g. 1, 0
        iter: Max iterations MCTS to run 
        max_depth: Maximum recursion to simulate for
        
        """
    def __init__(self, game: Board, colour,
                 exploration: float=sqrt(2), iter: int=1000, max_depth: int=100):
        # game object to search through
        self.game = game
        # exploration constant
        self.c = exploration
        # initialise a tree to search from a root node
        self.root = MCTSNode(data=None, children=[])
        # side the MCTS is value maximising
        self.colour = colour
        # num times algorithm to iterate
        self.iter = iter
        # max depth to recursion
        self.max_depth = max_depth
        
    def run(self) -> Move:
        """
        Runs the MCTS algorithm and returns the best node
        Returns:
            Move: The best move from the root to move to
        """
        for _ in range(self.iter):
            selected, col = self.select(self.root, self.colour)
            if self.expand(selected, col):
                sim_node = self.get_best_child(selected)
                col = Colour.opposite(col)
            else: sim_node = selected
            score = self.simulate(sim_node, col)
            self.backpropagate(node=sim_node, score=score)
            for i in range(self.game.size):
                for j in range(self.game.size):
                    self.game.set_tile_colour(i,j,None)
        return self.best_move()
    
    def uct(self, node: MCTSNode, total_visits: int=0) -> float:
        """
        UCT Algorithm by combining exploitation and exploration
        Args:
            node (MCTSNode): Node to check UCT value
            total_visits (int): Total visits to the parent node
        Returns:
            float: calculated UCT value
        """
        # unvisited node returns infinite
        if node.visits == 0: return inf
        
        exploit = node._wins / node.visits
        explore = self.c * sqrt(log(total_visits) / node.visits)
        return exploit + explore
    
    def get_empty_mv(self) -> list[Move]:
        e = []
        for row in self.game.tiles: e.extend([Move(t.x,t.y) for t in row if t.colour==None])
        return e
        
    def get_best_child(self, node: MCTSNode) -> MCTSNode:
        """
        Get the node with the highest UCT value
        Args:
            node (MCTSNode): Parent node

        Returns:
            MCTSNode: The best child of this parent node
        """
        return max(node.children,
                   key=lambda x: self.uct(x, total_visits=x.visits))
        
    def best_move(self) -> Move:
        """
        Get the optimal move using UCT select
        Returns:
            Move: The move leading to the highest UCT value
        """
        return self.get_best_child(self.root).data
        
    def select(self, node: MCTSNode, col):
        """
        Recursively select using UCT (Upper Confidence Bound for Trees) 
        as the selection rule
        Returns:
            MCTSNode: The selected node chosen under UCT
        """
        # check if node expanded
        if len(node.children) > 0:
            best_child = self.get_best_child(node)
            self.game.set_tile_colour(best_child.data.x, best_child.data.y, col)
            return self.select(best_child, Colour.opposite(col))
        else: return node, Colour.opposite(col)
        
    def expand(self, node: MCTSNode, col) -> bool:
        """
        Add this node's children from the game to the search tree
        Args:
            node (MCTSNode): Node to expand
        """
        if node.data:
            self.game.set_tile_colour(node.data.x,node.data.y,col)
        mvs = self.get_empty_mv()
        if self.game.has_ended(self.colour) or self.game.has_ended(Colour.opposite(self.colour)) or len(mvs) == 0: return False
        # should get legal moves from a game state
        for mv in mvs: node.add_child(MCTSNode(data=mv,
                                               children=[],
                                               parent=node))
        return True
        
    def simulate(self, node: MCTSNode, col, depth=0) -> int:
        """
        Recursively rollout from a given node
        Args:
            node (MCTSNode): Node to start rollout from
            col: Colour the simulation is playing for
            depth (int): Current recursion depth

        Returns:
            int: Value of the simulated game (1: win, -1: loss)
        """
        self.game.set_tile_colour(node.data.x, node.data.y, col)
        if depth == self.max_depth: return 0
        if self.game.has_ended(self.colour): return 1
        elif self.game.has_ended(Colour.opposite(self.colour)): return -1
        else:
            possible_moves = self.get_empty_mv()
            if len(possible_moves) == 0: return 0
            sim_mv = random.choice(possible_moves)
            return self.simulate(MCTSNode(sim_mv), Colour.opposite(col), depth+1)
            
    def backpropagate(self, node: MCTSNode, score: int):
        """
        Recursive function to backpropogate through the tree
        Args:
            node (MCTSNode): Current node to update statistics
            score (int): Game outcome to update node value
        """
        node.visit()
        node.add_win(score)
        # recursive propagate through tree to root
        if node.parent: self.backpropagate(node.parent, score=score)
            
        