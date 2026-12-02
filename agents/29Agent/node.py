class TreeNode:
    def __init__(self, data, children=[], parent=None):
        self.data = data
        # array of nodes children
        self.children = children
        self.parent = parent
        
    def set_data(self, data):
        self.data = data
    def get_data(self):
        return self.data
    
    def set_children(self, data):
        self.children = data
    def get_children(self):
        return self.children
    def add_child(self, child):
        if child not in self.children:
            self.children.append(child)
            
    def get_parent(self):
        return self.parent
        
class MCTSNode(TreeNode):
    def __init__(self, data, children=[]):
        super().__init__(self, data=data, children=children)
        self.times_visited = 0
        self.wins = 0
        
    def get_visits(self):
        return self.times_visited
    def visit(self):
        self.times_visited += 1
    
    def get_wins(self):
        return self.wins
    def add_win(self, score):
        self.wins += score