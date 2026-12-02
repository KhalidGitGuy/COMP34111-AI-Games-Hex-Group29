class TreeNode:
    def __init__(self, data, children=[], parent=None):
        self.data = data
        # array of nodes children
        self.children = children
        self.parent = parent
        
    @property
    def data(self):
        return self.data
    
    @property
    def children(self) -> list:
        return self.children
    def add_child(self, child):
        if child not in self.children:
            self.children.append(child)
            
    @property
    def parent(self):
        return self.parent
        
class MCTSNode(TreeNode):
    def __init__(self, data, children=[]):
        super().__init__(self, data=data, children=children)
        self.times_visited = 0
        self.wins = 0
        
    @property
    def visits(self) -> int:
        return self.times_visited
    def visit(self):
        self.times_visited += 1
        
    @property
    def wins(self) -> int:
        return self.wins
    def add_win(self, score: int):
        self.wins += score