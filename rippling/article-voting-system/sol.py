from dataclasses import dataclass, field
from itertools import islice


# this can recurse forever given that im in a circular dll, as it can chase
# next forever, we don't need to use == checks here but good to have always
# for such dlls
@dataclass(eq=False)
class Node:
    score: int
    prev: Node | None = None
    next: Node | None = None
    # NOTE: for mutable ones, you NEED a default factory, it'll throw
    articles: set[int] = field(default_factory=set)


# A FIX FOR THE TYPE IGNORES EVERYWHERE
# @dataclass(eq=False)
# class Node:
#     score: int
#     prev: Node = field(init=False, repr=False)
#     next: Node = field(init=False, repr=False)
#     articles: set[int] = field(default_factory=set)
#
#     def __post_init__(self):
#         self.prev = self.next = self


class DLL:
    def __init__(self):
        root = Node(score=0)
        root.next, root.prev = root, root
        self._root = root

        self._zero_score_node = self.insert_after(root, Node(score=0))

    def insert_after(self, node: Node, new_node: Node):
        # connect TO new node
        new_node.prev, new_node.next = node, node.next

        # connect WITH new node
        # NOTE: don't use node.next, node.next.prev => assignment is done left to right
        node.next.prev, node.next = new_node, new_node  # type: ignore

        return new_node

    def insert_before(self, node: Node, new_node: Node):
        return self.insert_after(node.prev, new_node)  # type: ignore

    def delete(self, node: Node):
        # detach TO node isn't needed
        node.prev.next, node.next.prev = node.next, node.prev  # type: ignore


@dataclass(slots=True)
class Article:
    title: str
    id: int
    _scores: dict[int, int] = field(default_factory=dict)
    total_score: int = 0

    # returns old score
    def _set_score(self, user_id: int, score: int) -> tuple[int, int, int]:
        old = self._scores.get(user_id, 0)
        self._scores[user_id] = score
        old_total_score = self.total_score
        self.total_score += score - old
        return old, old_total_score, self.total_score

    def upvote(self, user_id: int):
        return self._set_score(user_id, 1)

    def downvote(self, user_id: int):
        return self._set_score(user_id, -1)

    def score(self, user_id) -> int:
        return self._scores.get(user_id, 0)


class ArticleManagerError(Exception): ...


class ArticleNotFound(ArticleManagerError): ...


class ArticleManager:
    def __init__(self) -> None:
        self._articles: dict[int, Article] = {}
        # ideally, i should type alias these, int x 4 is just too vague
        # article id, user id, old vote, new vote
        self._flips: list[tuple[int, int, int, int]] = []
        self._articles_dll = DLL()
        self._score_to_node: dict[int, Node] = {}
        self._score_to_node[0] = self._articles_dll._zero_score_node

    def _get_article(self, article_id: int) -> Article:
        article = self._articles.get(article_id)
        if not article:
            raise ArticleNotFound(f"Article Id {article_id}")
        return article

    def add_article(self, title: str) -> int:
        id = len(self._articles)
        self._articles[id] = Article(title, id)

        # im using dll internals directly... ig this is fine here
        self._articles_dll._zero_score_node.articles.add(id)
        return id

    def _add_vote(self, user_id, article_id, vote) -> None:
        article = self._get_article(article_id)
        # only the true branch runs
        old, old_total_score, new_total_score = (
            article.upvote(user_id) if vote == 1 else article.downvote(user_id)
        )

        # flip handling
        flipped_vote = -1 if vote == 1 else 1
        if old == flipped_vote:
            self._flips.append((article_id, user_id, old, vote))

        # top k handling
        if new_total_score != old_total_score:
            # 1. add new nodes
            old_node = self._score_to_node[old_total_score]

            # anchor = old_node
            # if old_total_score + vote in self._score_to_node:
            #     anchor = self._score_to_node[old_total_score + vote]

            # above is specific to the 2 delta max case
            # this below is more generic => walk in the direction of new score
            anchor, root = old_node, self._articles_dll._root
            delta = new_total_score - old_total_score
            while (n := anchor.next if delta > 0 else anchor.prev) is not root and (  # type: ignore
                n.score - new_total_score  # type: ignore
            ) * delta < 0:
                anchor = n

            if new_total_score not in self._score_to_node:
                new_node = Node(new_total_score)
                if vote == 1:
                    self._articles_dll.insert_after(anchor, new_node)  # type: ignore
                else:
                    self._articles_dll.insert_before(anchor, new_node)  # type: ignore
                self._score_to_node[new_total_score] = new_node

            self._score_to_node[new_total_score].articles.add(article_id)

            # 2. only then delete the old ones
            old_node.articles.remove(article_id)
            if old_node.score != 0 and not old_node.articles:
                self._articles_dll.delete(old_node)
                del self._score_to_node[old_node.score]

    def upvote(self, user_id: int, article_id: int) -> None:
        self._add_vote(user_id, article_id, 1)

    def downvote(self, user_id: int, article_id: int) -> None:
        self._add_vote(user_id, article_id, -1)

    def last_vote(self, user_id, article_id) -> int:
        return self._get_article(article_id).score(user_id)

    def last_k_flips(self, k) -> list:
        # NOTE: k = 0 WILL return the full list rather than empty but that's fine
        return self._flips[-k:]

    def top_k_articles(self, k: int) -> list[int]:
        cur = self._articles_dll._root.prev
        ret = []
        while cur != self._articles_dll._root and len(ret) < k:
            rem = k - len(ret)
            assert cur is not None
            take = min(rem, len(cur.articles))
            ret.extend(islice(cur.articles, take))
            cur = cur.prev

        return ret
