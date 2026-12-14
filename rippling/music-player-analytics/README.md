# Music Player Analytics System

Design an in-memory analytics system for a music streaming service
like Spotify.

The system maintains a catalogue of songs and tracks listening
activity across users. The company wants to measure song popularity
based on unique listeners rather than the total number of plays.

## Part 1 — Song Play Analytics

Implement the `SongAnalytics` class with the following APIs:

```python
add_song(song_title: str) -> int

play_song(song_id: int, user_id: int)

print_analytics()
```

### Requirements

- Each song is assigned a unique, auto-incrementing ID starting from 1.
- `add_song()` returns the assigned song ID.
- `play_song()` records a user playing a particular song.
- A user can play the same song multiple times.
- Each user contributes only once to a song's unique listener count.
- `print_analytics()` prints all songs and their unique listener counts
  in descending order of popularity.
- In case of a tie, sort songs alphabetically by title.
- Handle invalid song IDs.

### Example

```python
add_song("Song A")  # Returns 1
add_song("Song B")  # Returns 2
add_song("Song C")  # Returns 3

play_song(1, 101)
play_song(1, 102)
play_song(2, 101)
play_song(3, 103)
play_song(3, 103)

print_analytics()
```

Expected output:

```
Song A (2 unique listeners)
Song B (1 unique listeners)
Song C (1 unique listeners)
```

## Part 2 — Recently Played Songs

Extend the system to retrieve the three most recently played
distinct songs for a given user.

Implement:

```python
get_last_three_songs(user_id: int) -> list[int]
```

### Requirements

- Return song IDs in reverse chronological order.
- A song must not appear more than once in the result.
- Replaying a song makes it the most recently played song.
- If the user has played fewer than three distinct songs,
  return all available songs.

### Example

```python
play_song(1, 101)
play_song(2, 101)
play_song(3, 101)
play_song(1, 101)

get_last_three_songs(101)  # [1, 3, 2]
```

## Part 3 — Generalized Recently Played Songs

Extend the previous functionality to support an arbitrary number
of recently played distinct songs.

Implement:

```python
get_last_k_songs(user_id: int, k: int) -> list[int]
```

### Requirements

- Return at most `k` distinct songs.
- Preserve reverse chronological order.
- Optimize retrieval and playback operations.

## Part 4 — Favourite Songs

Allow users to mark and unmark songs as favourites and retrieve
their recently played favourite songs.

Implement:

```python
star_song(user_id: int, song_id: int)

unstar_song(user_id: int, song_id: int)

get_last_k_favourite_songs(user_id: int, k: int) -> list[int]
```

### Requirements

- Favourite songs are maintained independently for each user.
- Starring or unstarring a song does not constitute a play event.
- Return up to `k` distinct recently played songs that are
  currently marked as favourites by the user.
- Preserve reverse chronological playback order.

## Alternative Follow-up — Top K Songs

Extend the analytics functionality to display only the top `k`
songs ranked by unique listener count.

```python
print_analytics(k: int)
```

Optimize the implementation to avoid sorting the entire song
catalogue on every analytics request.

# Solution

- python is at a disadvantage here as it does not have sorted containers ( you need a map here )
  - alternative is to implement a doubly linked list, which is the BEST solution and gets you O(1), better than a log(n) for map
  - or agree to use sortedcontainers
- OrderedDict uses insertion order
- fav is the tricky part, I was thinking of making a duplicated ordered dict but starring should not change the recency order so I would have to be able to insert it somewhere in the middle
  - "monotonically increasing seq number" -> the idea is to use this as a logical timestamp, it's a great way to establish chronological ordering without having to reorder everything ( only the "timestamp" of one will change )
- sorted containers
  - sorteddict -> `std::map`, except lookups are O(1)
    - `OrderedDict` prefer this when LRU semantics ( aka no middle insertions ), has O(1) move to end as opposed to log(n) in the case of sorteddict
  - sortedset -> same as gnu's `ordered_set`
  - sortedlist -> same as ^ but it's `ordered_multiset`

- nits
  - argument order, keep it consistent
  - what about repeated valiation?
    - put even the getters as private function helpers that throw the relevant error
    - please don't reach for decorators or anything more smart than this
    - so for users something like `self._get_user(user_id)` and this is what will raise the `UserNotFound`
