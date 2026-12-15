from math import sqrt
from math import log
from math import inf
import random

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
        colour: The var representing the player MCTS is playing from enum
        iter: Max iterations MCTS to run 
        max_depth: Maximum recursion to simulate for
        c_rave (int): Number of UCT explorations before stopping RAVE evaluating
        
        r_nodes (list): List of simulated nodes to update RAVE stats
        
        """
    def __init__(self, game: Board, colour,
                 exploration: float=sqrt(2), iter: int=1000, max_depth: int=1000,
                 stop_rave: int= 200):
        self.game = game
        self.c = exploration
        self.root = MCTSNode(data=None, children=[])
        self.colour = colour
        self.iter = iter
        self.max_depth = max_depth
        self.c_rave = stop_rave
        
        self.r_nodes = []
        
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
                for j in range(self.game.size): self.game.set_tile_colour(i,j,None)
            self.r_nodes = []
        return self.best_move()
    
    def uct(self, node: MCTSNode, total_visits: int=0) -> float:
        """
        UCT Algorithm by combining exploitation and exploration
        Calculate RAVE value if applicable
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
        value = explore+exploit
        
        if node.visits < self.c_rave:
            if node.r_visits == 0: return inf
            else: rave = node._r_wins / node._r_visits
            a = max(0, (1-(node.visits/self.c_rave)))
            value = a*rave + (1-a)*(value)
            
        return value
    
    def get_empty_mv(self) -> list[Move]:
        """Return the uncoloured tiles on the board"""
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
        self.r_nodes.append(node)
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
        # update RAVE stats of siblings
        for n in node.children:
            if n in self.r_nodes:
                n.add_r_win(score)
                n.r_visit()
        # recursive propagate through tree to root
        if node.parent: self.backpropagate(node.parent, score=score)
            