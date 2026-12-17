class TreeNode:
    __slots__ = "_data", "_children", "_parent"
    
    def __init__(self, data, children=None, parent=None):
        self._data = data
        # array of nodes children
        self._children = [] if children is None else children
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
    __slots__ = "_times_visited", "_wins", "_r_visits", "_r_wins"
    
    def __init__(self, data, children=None, parent=None):
        super().__init__(data=data, children=children, parent=parent)
        self._times_visited = 0
        self._wins = 0
        self._r_visits = 0
        self._r_wins = 0
        
    @property
    def visits(self) -> int: return self._times_visited
    def visit(self): self._times_visited += 1
        
    @property
    def wins(self) -> int: return self._wins
    def add_win(self, score: int): self._wins += score
    
    @property
    def r_wins(self) -> int: return self._r_wins
    def add_r_win(self, score: int): self._r_wins += score
    
    @property
    def r_visits(self) -> int: return self._r_visits
    def r_visit(self): self._r_visits += 1