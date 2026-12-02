class SluggishArray:
    def __init__(self, arr, parent=None, fn=None):
        self._arr = arr
        self._parent = parent
        self._fn = fn

    def map(self, fn):
        return SluggishArray(self._arr, self, fn)

    def _apply(self, x):
        if self._parent is None:
            return x

        assert self._fn != None
        return self._fn(self._parent._apply(x))

    def get_index_of(self, val):
        return next((i for i, x in enumerate(self._arr) if self._apply(x) == val), -1)


arr = SluggishArray([10, 20, 30, 40, 50])

print(arr.map(lambda x: x * 2).get_index_of(40))
print(arr.map(lambda x: x * 2).map(lambda x: x + 10).get_index_of(70))
