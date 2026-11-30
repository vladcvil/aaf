from typing import List, Optional, Iterator, Tuple


class _AVLNode:
    __slots__ = ("key", "row_indices", "left", "right", "height")

    def __init__(self, key: str, row_idx: int):
        self.key: str = key
        self.row_indices: List[int] = [row_idx]
        self.left: Optional["_AVLNode"] = None
        self.right: Optional["_AVLNode"] = None
        self.height: int = 1


class AVLIndex:
    """Відсортований індекс на основі AVL-дерева: key (str) -> список індексів рядків."""

    def __init__(self):
        self.root: Optional[_AVLNode] = None

    def insert(self, key: str, row_idx: int) -> None:
        self.root = self._insert(self.root, key, row_idx)

    def find_less_than(self, value: str) -> List[int]:
        result: List[int] = []
        self._range_lt(self.root, value, result)
        return result

    def iter_groups(self) -> Iterator[Tuple[str, List[int]]]:
        yield from self._inorder(self.root)

    # --- Внутрішні методи AVL ---

    @staticmethod
    def _height(node: Optional[_AVLNode]) -> int:
        return node.height if node else 0

    def _balance_factor(self, node: _AVLNode) -> int:
        return self._height(node.left) - self._height(node.right)

    def _update_height(self, node: _AVLNode) -> None:
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _rotate_right(self, y: _AVLNode) -> _AVLNode:
        x = y.left
        t2 = x.right
        x.right = y
        y.left = t2
        self._update_height(y)
        self._update_height(x)
        return x

    def _rotate_left(self, x: _AVLNode) -> _AVLNode:
        y = x.right
        t2 = y.left
        y.left = x
        x.right = t2
        self._update_height(x)
        self._update_height(y)
        return y

    def _insert(self, node: Optional[_AVLNode], key: str, row_idx: int) -> _AVLNode:
        if node is None:
            return _AVLNode(key, row_idx)

        if key == node.key:
            node.row_indices.append(row_idx)
            return node

        if key < node.key:
            node.left = self._insert(node.left, key, row_idx)
        else:
            node.right = self._insert(node.right, key, row_idx)

        self._update_height(node)
        balance = self._balance_factor(node)

        # Left-Left / Left-Right
        if balance > 1:
            if self._balance_factor(node.left) < 0:
                node.left = self._rotate_left(node.left)
            return self._rotate_right(node)

        # Right-Right / Right-Left
        if balance < -1:
            if self._balance_factor(node.right) > 0:
                node.right = self._rotate_right(node.right)
            return self._rotate_left(node)

        return node

    def _collect_all(self, node: Optional[_AVLNode], out: List[int]) -> None:
        if node is None:
            return
        self._collect_all(node.left, out)
        out.extend(node.row_indices)
        self._collect_all(node.right, out)

    def _range_lt(self, node: Optional[_AVLNode], value: str, out: List[int]) -> None:
        if node is None:
            return

        if node.key < value:
            self._collect_all(node.left, out)
            out.extend(node.row_indices)
            self._range_lt(node.right, value, out)
        else:
            self._range_lt(node.left, value, out)

    def _inorder(self, node: Optional[_AVLNode]) -> Iterator[Tuple[str, List[int]]]:
        if node is None:
            return
        yield from self._inorder(node.left)
        yield (node.key, node.row_indices)
        yield from self._inorder(node.right)
