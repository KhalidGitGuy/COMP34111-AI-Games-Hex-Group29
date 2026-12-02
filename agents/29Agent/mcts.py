from math import sqrt
from math import log
from math import inf
import random

from node import MCTSNode

class MCTS:
    def __init__(self, game, exploration: float=sqrt(2)):
        # game object to search through
        self.game = game
        # exploration constant
        self.c = exploration
        # initialise a tree to search from a root node
        self.root = MCTSNode(game)
        
    def run(self) -> MCTSNode:
        """
        Runs the MCTS algorithm and returns the best node
        Returns:
            MCTSNode: The best child of the root to move to
        """
        # TODO should iterate a certain number of times under a limit
        selected = self.select(self.root)
        self.expand(selected)
        expanded_node = self.get_best_child(selected)
        score = self.simulate(expanded_node)
        self.backpropagate(node=expanded_node, score=score)
        return self.best_node()
        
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
        if node.wins == 0:
            return inf
        
        exploit = node.wins / node.visits
        explore = self.c * sqrt(log(total_visits) / node.visits)
        return exploit + explore
    
    def get_best_child(self, node: MCTSNode) -> MCTSNode:
        """
        Get the node with the highest UCT value
        Args:
            node (MCTSNode): Parent node

        Returns:
            MCTSNode: The best child of this parent node
        """
        return max(node.children,
                   key=self.uct(node,
                                total_visits=node.visits))
        
    def best_node(self) -> MCTSNode:
        """
        Get the optimal child using UCT select
        Returns:
            MCTSNode: The child with the highest UCT value
        """
        return self.get_best_child(self.root)
        
    def select(self, node: MCTSNode) -> MCTSNode:
        """
        Recursively select using UCT (Upper Confidence Bound for Trees) 
        as the selection rule
        Returns:
            MCTSNode: The selected node chosen under UCT
        """
        # check if node expanded
        if node.children != []:
            return self.select(self.get_best_child(node))
        else:
            return node
        
    def expand(self, node: MCTSNode):
        """
        Add this node's children from the game to the search tree
        Args:
            node (MCTSNode): Node to expand
        """
        # TODO placeholder: should get legal moves from a game state
        for move in (node.data.get_legal_moves()):
            node.add_child(move)
        
    def simulate(self, node: MCTSNode) -> int:
        """
        Recursively rollout from a given node
        Args:
            node (MCTSNode): Node to start rollout from

        Returns:
            int: Value of the simulated game (1: win, -1: loss)
        """
        # TODO check which player wins, otherwise None
        if node.data.win():
            return node.data.win()
        else:
            # TODO should make a random move to get next state
            possible_moves = node.data.get_legal_moves()
            # returns for a drawn game, should not be possible if working correct
            if len(possible_moves) == 0:
                return 0
            move = random.choice(possible_moves)
            return self.simulate(node.data.make_move(move))
            
        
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
        if node.parent:
            self.backpropagate(node.parent, score=score)
            
        