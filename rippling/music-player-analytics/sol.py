from itertools import groupby, islice
from collections import OrderedDict
from sortedcontainers import SortedDict

type SongId = int
type UserId = int


class MusicPlayerAnalyticsError(Exception): ...


class UserNotFound(MusicPlayerAnalyticsError): ...


class SongNotFound(MusicPlayerAnalyticsError): ...


class Song:
    def __init__(self, id: SongId, title: str) -> None:
        self._title = title
        self._id = id
        self._listeners: int = 0

    def add_user(self, id: UserId) -> None:
        self._listeners += 1

    def listeners(self) -> int:
        return self._listeners


class User:
    def __init__(self, user_id: UserId) -> None:
        self._playback_seq_number = 0
        self._user_id = user_id
        self._played_songs: OrderedDict[SongId, int] = OrderedDict()
        # sorteddict does not have native type args, you need more packages
        self._fav_songs_order = SortedDict()
        self._fav_songs = set()

    def play_song(self, song_id: SongId) -> bool:
        added = song_id in self._played_songs

        old_playback_seq_number = self._played_songs.get(song_id)

        # handling played order
        self._playback_seq_number += 1
        self._played_songs[song_id] = self._playback_seq_number
        self._played_songs.move_to_end(song_id)  # end is most recent

        # handling favs
        if song_id in self._fav_songs:
            # this is fine even when old_playback_seq_number is None
            self._fav_songs_order.pop(old_playback_seq_number, None)
            self._fav_songs_order[self._playback_seq_number] = song_id

        return not added

    def star_song(self, song_id: int) -> None:
        self._fav_songs.add(song_id)

        play_order = self._played_songs.get(song_id)
        if play_order != None:
            self._fav_songs_order[play_order] = song_id

    def unstar_song(self, song_id: int) -> None:
        self._fav_songs.remove(song_id)

        play_order = self._played_songs.get(song_id)
        if play_order != None:
            self._fav_songs_order.pop(play_order)

    def get_last_k_songs(self, k: int) -> list[SongId]:
        # islice = is iterator slice, it's lazy
        # slice would've mateiralised this

        # also, [:] based slicing does not work for dict
        return list(islice(reversed(self._played_songs), k))

    def get_last_k_fav_songs(self, k: int) -> list[SongId]:
        # note that iteration is by keys by default, so .values() is needed
        # since as opposed to ordered dict my song ids here are values
        # the valeus or items does not affect the iteraction order as it's still
        # determined by keys

        # apparently this is bad for ... reasons -> reversed iteration on values
        # is log, quuirk of sorteddict
        # just always work with keys and get values as needed
        # return list(islice(reversed(self._fav_songs_order.values()), k))

        return [
            self._fav_songs_order[key]
            for key in islice(reversed(self._fav_songs_order), k)
        ]


class MusicPlayerAnalytics:
    def __init__(self) -> None:
        self._songs: dict[SongId, Song] = {}
        self._users: dict[UserId, User] = {}

    def add_song(self, song_title: str) -> SongId:
        id = len(self._songs) + 1
        self._songs[id] = Song(id, song_title)
        return id

    def _ensure_user(self, user_id: UserId) -> None:
        # self._users.setdefault(user_id, User(user_id))
        # ^ this would construct a user each time which is bad
        # just do a check and insert then
        if user_id not in self._users:
            self._users[user_id] = User(user_id)

    def play_song(self, song_id: SongId, user_id: UserId) -> None:
        if song_id not in self._songs:
            raise SongNotFound(f"Song {song_id}")
        self._ensure_user(user_id)

        # added = is this a new listener for the song?
        added = self._users[user_id].play_song(song_id)
        if added:
            # add this to the unique listeners for the song
            self._songs[song_id].add_user(user_id)

    def print_analytics(self) -> None:
        plays = [(song.listeners(), song._title) for song in self._songs.values()]
        plays.sort(key=lambda x: (-x[0], x[1]))

        # NOTE: this groupby needs the key to be correct
        for listeners, songs in groupby(plays, key=lambda x: x[0]):
            print(f"{listeners} plays for {",".join(s[1] for s in songs)}")

    def get_last_k_songs(self, user_id: UserId, k: int) -> list[SongId]:
        if user_id not in self._users:
            raise UserNotFound(f"User {user_id}")
        if k < 0:
            raise ValueError(f"k = {k} cannot be negative")
        return self._users[user_id].get_last_k_songs(k)

    def get_last_k_fav_songs(self, user_id: UserId, k: int) -> list[SongId]:
        if user_id not in self._users:
            raise UserNotFound(f"User {user_id}")
        if k < 0:
            raise ValueError(f"k = {k} cannot be negative")
        return self._users[user_id].get_last_k_fav_songs(k)

    def star_song(self, user_id: UserId, song_id: SongId) -> None:
        if user_id not in self._users:
            raise UserNotFound(f"User {user_id}")
        if song_id not in self._songs:
            raise SongNotFound(f"Song {song_id}")

        self._users[user_id].star_song(song_id)

    def unstar_song(self, user_id: UserId, song_id: SongId) -> None:
        if user_id not in self._users:
            raise UserNotFound(f"User {user_id}")
        if song_id not in self._songs:
            raise SongNotFound(f"Song {song_id}")

        self._users[user_id].unstar_song(song_id)
