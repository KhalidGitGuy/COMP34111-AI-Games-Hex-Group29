class TreeNode:
    def __init__(self, data, children=[], parent=None):
        self._data = data
        # array of nodes children
        self._children = children
        self._parent = parent
        
    @property
    def data(self): return self._data
    
    @data.setter
    def data(self, new_data): self._data = new_data
    
    @property
    def children(self) -> list: return self._children
    def add_child(self, child):
        if child not in self._children: self._children.append(child)
            
    @property
    def parent(self): return self._parent
        
class MCTSNode(TreeNode):
    def __init__(self, data, children=[], parent=None):
        super().__init__(data=data, children=children, parent=parent)
        self._times_visited = 0
        self._wins = 0
        
    @property
    def visits(self) -> int: return self._times_visited
    def visit(self): self._times_visited += 1
        
    @property
    def wins(self) -> int: return self._wins
    def add_win(self, score: int): self._wins += score