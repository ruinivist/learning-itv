# Article Voting System

Design an in-memory voting system for a platform where users can
upvote or downvote articles.

## Part 1 — Article Management and Voting

Implement the following APIs:

```python
add_article(title: str) -> int
upvote(user_id: int, article_id: int)
downvote(user_id: int, article_id: int)
```

### Requirements

- Each article is assigned a unique ID.
- Each user can have at most one active vote per article.
- An upvote contributes +1 to the article's score.
- A downvote contributes -1 to the article's score.
- Repeating the same vote does not change the score.
- Users can reverse their existing votes.

## Part 2 — Vote Flip History

Implement the following additional API:

> this is "across" all users

```python
get_last_k_flips(k: int)
```

### Requirements

- A flip occurs when a user changes an upvote to a downvote
  or vice versa.
- An initial vote does not constitute a flip.
- Return the last `k` flip events in reverse chronological order.
- Each event must identify the user, article, and vote direction.

## Part 3 — Article Rankings

Implement the following additional APIs:

```python
get_top_k_articles(k: int)
get_last_vote(user_id: int, article_id: int)
```

### Requirements

- Return the top `k` articles ranked by their net score.
- Article rankings must reflect the latest voting activity.
- Return the current vote of a user for a specified article,
  or None if the user has not voted.
- Optimize voting, ranking, and history retrieval operations.

## Constraints

- The system is entirely in-memory.
- Assume valid inputs.
- You may choose the class structure and output representation.
- Thread safety and persistence are not required.

# Solutions

- a DLL is ideal for O(k) top k articles
  - you can use such DLL whenever you KNOW that the shift is "constant" or localised ( neighboring node or two, not arbitrary jumps across the list )
  - impl tip
    - add the new nodes first, delete at last for empty nodes
    - always keep a 0 node, even when empty. It gives you grounding middle point for new articles which could be in the middle of the list ( +ve or -ve votes )
  - dll impl tips
    - connect TO node
    - connect WITH node
    - also do the next, prev attaching in the same assignment, so you don't have to worry about overwrites
      - it snapshots the right side but then the lhs is handled sequentially
    - don't reuse sentinel with the 0 score node, keep separate
