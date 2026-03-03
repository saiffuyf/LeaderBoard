import threading
import random
from typing import List, Tuple, Optional


class _Node:
    __slots__ = ("key", "priority", "left", "right", "size")

    def __init__(self, key):
        self.key = key  # (-score, user_id)
        self.priority = random.random()  # random priority to balance tree
        self.left = None
        self.right = None
        self.size = 1  # each node initially counts as 1


# Treap Implementation
class _Treap:
    def __init__(self):
        self.root = None

    def _size(self, node):
        # safely return subtree size
        return node.size if node else 0

    def _update_size(self, node):
        # update size after any insert/delete/rotation
        if node:
            node.size = 1 + self._size(node.left) + self._size(node.right)

    def _rotate_right(self, p):
        # standard right rotation
        q = p.left
        p.left = q.right
        q.right = p
        self._update_size(p)
        self._update_size(q)
        return q

    def _rotate_left(self, p):
        # standard left rotation
        q = p.right
        p.right = q.left
        q.left = p
        self._update_size(p)
        self._update_size(q)
        return q

    def _insert(self, node, key):
        if not node:
            return _Node(key)

        # BST logic based on key
        if key < node.key:
            node.left = self._insert(node.left, key)

            # fix heap property if violated
            if node.left.priority < node.priority:
                node = self._rotate_right(node)
        else:
            node.right = self._insert(node.right, key)

            if node.right.priority < node.priority:
                node = self._rotate_left(node)

        self._update_size(node)
        return node

    def insert(self, key):
        # public insert
        self.root = self._insert(self.root, key)

    def _delete(self, node, key):
        if not node:
            return None

        # navigate like BST
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            # found node to delete

            # if single child, just return that
            if not node.left:
                return node.right
            if not node.right:
                return node.left

            # both children exist → rotate based on priority
            if node.left.priority < node.right.priority:
                node = self._rotate_right(node)
                node.right = self._delete(node.right, key)
            else:
                node = self._rotate_left(node)
                node.left = self._delete(node.left, key)

        self._update_size(node)
        return node

    def delete(self, key):
        self.root = self._delete(self.root, key)

    def _rank(self, node, key):
        if not node:
            return 0

        # move left if key smaller
        if key < node.key:
            return self._rank(node.left, key)

        # move right and count left subtree + current node
        elif key > node.key:
            return 1 + self._size(node.left) + self._rank(node.right, key)

        else:
            # exact match → rank is left subtree size
            return self._size(node.left)

    def rank(self, key):
        return self._rank(self.root, key)

    def _kth(self, node, k):
        if not node:
            return None

        left_size = self._size(node.left)

        # check which side kth lies
        if k < left_size:
            return self._kth(node.left, k)
        elif k > left_size:
            return self._kth(node.right, k - left_size - 1)
        else:
            return node  # found kth element

    def kth(self, k):
        return self._kth(self.root, k)

    def __len__(self):
        return self._size(self.root)


class Leaderboard:
    def __init__(self):
        self._scores = {}  # user_id -> score
        self._tree = _Treap()  # maintains sorted order
        self._lock = threading.RLock()  # for thread safety

    def update_score(self, user_id: str, delta: int) -> None:
        with self._lock:

            old_score = self._scores.get(user_id, 0)
            new_score = max(0, old_score + delta)  # prevent negative score

            old_key = (-old_score, user_id)
            new_key = (-new_score, user_id)

            # remove old entry from tree if exists
            if user_id in self._scores:
                self._tree.delete(old_key)

            # update dictionary
            self._scores[user_id] = new_score

            # insert updated score into treap
            self._tree.insert(new_key)

    def get_top_k(self, k: int) -> List[Tuple[str, int]]:
        with self._lock:
            result = []

            # since keys are (-score, user_id),
            # smallest key means highest score
            for i in range(min(k, len(self._tree))):
                node = self._tree.kth(i)
                if node:
                    score = -node.key[0]  # convert back to positive
                    user_id = node.key[1]
                    result.append((user_id, score))

            return result

    def get_rank(self, user_id: str) -> int:
        with self._lock:

            if user_id not in self._scores:
                return -1

            score = self._scores[user_id]
            key = (-score, user_id)

            # +1 because rank() returns 0-based index
            return self._tree.rank(key) + 1

    def get_players_in_range(self, rank_start: int, rank_end: int) -> List[Tuple[str, int]]:
        with self._lock:
            result = []

            # convert to 0-based indexing
            for i in range(rank_start - 1, min(rank_end, len(self._tree))):
                node = self._tree.kth(i)
                if node:
                    score = -node.key[0]
                    user_id = node.key[1]
                    result.append((user_id, score))

            return result


if __name__ == "__main__":
    lb = Leaderboard()

    lb.update_score("alice", 100)
    lb.update_score("bob", 200)
    lb.update_score("carol", 150)
    lb.update_score("alice", 80)  # alice total becomes 180

    print("Top 2:", lb.get_top_k(2))
    print("Rank of carol:", lb.get_rank("carol"))
    print("Players rank 1-2:", lb.get_players_in_range(1, 2))

    lb.update_score("bob", -500)  # score should not go below 0
    print("Rank of bob after deduction:", lb.get_rank("bob"))