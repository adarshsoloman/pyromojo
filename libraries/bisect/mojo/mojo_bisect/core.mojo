"""Binary-search and sorted-list insertion operations for ``List[T]``."""

from std.collections import List


def _validate_bounds(length: Int, lo: Int, hi: Int) raises:
    if lo < 0:
        raise Error("lo must be non-negative")
    if hi < 0:
        raise Error("hi must be non-negative")
    if lo > hi:
        raise Error("lo must not exceed hi")
    if lo > length:
        raise Error("lo must not exceed list length")
    if hi > length:
        raise Error("hi must not exceed list length")


def _bisect_left[T: Comparable](a: List[T], x: T, lo: Int, hi: Int) raises -> Int:
    _validate_bounds(len(a), lo, hi)
    var lower = lo
    var upper = hi
    while lower < upper:
        var mid = lower + (upper - lower) // 2
        if a[mid] < x:
            lower = mid + 1
        else:
            upper = mid
    return lower


def _bisect_right[T: Comparable](a: List[T], x: T, lo: Int, hi: Int) raises -> Int:
    _validate_bounds(len(a), lo, hi)
    var lower = lo
    var upper = hi
    while lower < upper:
        var mid = lower + (upper - lower) // 2
        if x < a[mid]:
            upper = mid
        else:
            lower = mid + 1
    return lower


def _insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int, hi: Int) raises:
    var index = _bisect_left(a, x, lo, hi)
    a.insert(index, x^)


def _insort_right[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int, hi: Int) raises:
    var index = _bisect_right(a, x, lo, hi)
    a.insert(index, x^)


def bisect_left[T: Comparable](a: List[T], x: T) raises -> Int:
    """Return the left insertion point in the full list."""
    return _bisect_left(a, x, 0, len(a))


def bisect_left[T: Comparable](a: List[T], x: T, lo: Int) raises -> Int:
    """Return the left insertion point from ``lo`` through the list end."""
    return _bisect_left(a, x, lo, len(a))


def bisect_left[T: Comparable](a: List[T], x: T, lo: Int, hi: Int, /) raises -> Int:
    """Return the left insertion point in the validated half-open range."""
    return _bisect_left(a, x, lo, hi)


def bisect_left[T: Comparable](a: List[T], x: T, lo: Int = 0, *, hi: Int) raises -> Int:
    """Return the left insertion point with an explicitly named ``hi``."""
    return _bisect_left(a, x, lo, hi)


def bisect_right[T: Comparable](a: List[T], x: T) raises -> Int:
    """Return the right insertion point in the full list."""
    return _bisect_right(a, x, 0, len(a))


def bisect_right[T: Comparable](a: List[T], x: T, lo: Int) raises -> Int:
    """Return the right insertion point from ``lo`` through the list end."""
    return _bisect_right(a, x, lo, len(a))


def bisect_right[T: Comparable](a: List[T], x: T, lo: Int, hi: Int, /) raises -> Int:
    """Return the right insertion point in the validated half-open range."""
    return _bisect_right(a, x, lo, hi)


def bisect_right[T: Comparable](a: List[T], x: T, lo: Int = 0, *, hi: Int) raises -> Int:
    """Return the right insertion point with an explicitly named ``hi``."""
    return _bisect_right(a, x, lo, hi)


def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T) raises:
    """Insert ``x`` before existing equal values in the full list."""
    _insort_left(a, x^, 0, len(a))


def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int) raises:
    """Insert ``x`` before equals, searching from ``lo`` to list end."""
    _insort_left(a, x^, lo, len(a))


def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int, hi: Int, /) raises:
    """Insert ``x`` before equals using the validated half-open range."""
    _insort_left(a, x^, lo, hi)


def insort_left[T: Comparable & Movable & Deinitable](
    mut a: List[T], var x: T, lo: Int = 0, *, hi: Int
) raises:
    """Insert ``x`` before equals with an explicitly named ``hi``."""
    _insort_left(a, x^, lo, hi)


def insort_right[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T) raises:
    """Insert ``x`` after existing equal values in the full list."""
    _insort_right(a, x^, 0, len(a))


def insort_right[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int) raises:
    """Insert ``x`` after equals, searching from ``lo`` to list end."""
    _insort_right(a, x^, lo, len(a))


def insort_right[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int, hi: Int, /) raises:
    """Insert ``x`` after equals using the validated half-open range."""
    _insort_right(a, x^, lo, hi)


def insort_right[T: Comparable & Movable & Deinitable](
    mut a: List[T], var x: T, lo: Int = 0, *, hi: Int
) raises:
    """Insert ``x`` after equals with an explicitly named ``hi``."""
    _insort_right(a, x^, lo, hi)
