from math import sqrt
from math import log
from math import inf
import random

from node import MCTSNode

class MCTS:
    def __init__(self, game, exploration=sqrt(2)):
        # game object to search through
        self.game = game
        # exploration constant
        self.c = exploration
        # initialise a tree to search from a root node
        self.root = MCTSNode(game)
        
    def run(self):
        selected = self.select()
        self.expand(selected)
        expanded_node = self.get_best_child(selected)
        score = self.simulate(expanded_node)
        self.backpropagate(node=expanded_node, score=score)
        return self.best_node()
        
    def uct(self, node, total_visits=0):
        """
        UCT Algorithm by combining exploitation and exploration
        Args:
            node (MCTSNode): Node to check UCT value
            total_visits (int): Total visits to the parent node
        Returns:
            float: calculated UCT value
        """
        # unvisited node returns infinite
        if node.get_wins() == 0:
            return inf
        # calculate exploitation and exploration values
        exploit = node.get_wins() / node.get_visits()
        explore = self.c * sqrt(log(total_visits) / node.get_visits())
        return exploit + explore
    
    def get_best_child(self, node):
        """
        Get the best child from a node
        Args:
            node (MCTSNode): Parent node

        Returns:
            MCTSNode: The best child of this parent node
        """
        children = node.get_children()
        return max(children, key=self.uct(node))
        
    def select(self):
        """
        Selection stage of MCTS using UCT (Upper Confidence Bound for Trees) 
        as  a selection rule
        """
        # recursive search the tree 
        def search(node=self.root):
            # check if node expanded
            if node.get_nodes() != []:
                return search(self.get_best_child(node))
            else:
                return node
        # search starting from the root
        return search()
        
    def expand(self, node):
        # content of the node should be the game state
        # TODO placeholder: should get legal moves from that game state
        moves_from_node = node.get_data().get_legal_moves()
        node.set_children(moves_from_node)
        
    def simulate(self, node):
        """
        Rollout from the specified node
        Args:
            node (MCTSNode): Node to rollout from
        """
        current_node = node
        # repeat until end of game
        # TODO win function should return none or winner
        
        # NOTE iterative version if needed
        # while not(current_node.get_data().win()):
        #     # iterate through random nodes until the end
        #     # TODO should pick a random move and make that move to get next state
        #     possible_moves = current_node.get_data().get_legal_moves()
        #     next_node = current_node.get_data().make_move()
        #     current_node = next_node
            
        def rollout(node):
            """
            Recursively rollout from a given node
            Args:
                node (MCTSNode): Node to start rollout from

            Returns:
                int: Value of the simulated game (1: win, -1: loss)
            """
            if node.get_data().win():
                return current_node.get_data().win()
            else:
                # TODO should make a random move to get next state
                possible_moves = node.get_data().get_legal_moves()
                move = random.choice(possible_moves)
                return rollout(current_node.get_data().make_move(move))
            
        return rollout(node)
        
    def backpropagate(self, node, score):
        """
        Recursive function to backpropogate through the tree
        Args:
            node (MCTSNode): Current node to update statistics
            score (int): Game outcome to update node value
        """
        node.visit()
        node.add_win(score)
        # recursive propagate through tree to root
        if node.get_parent():
            self.backpropagate(node.get_parent(), score=score)
            
    def best_node(self):
        """
        Get the optimal node using UCT select
        Returns:
            MCTSNode: The child with the highest UCT value
        """
        return self.get_best_child(self.root)
        