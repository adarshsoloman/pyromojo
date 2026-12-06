"""Native correctness tests for the generic Bisect API."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_bisect import bisect_left, bisect_right, insort_left, insort_right


def assert_i64_values(actual: List[Int64], *expected: Int64) raises:
    assert_equal(len(actual), len(expected))
    for index in range(len(actual)):
        assert_equal(actual[index], expected[index])


struct Score(Comparable):
    var value: Int64

    def __init__(out self, value: Int64):
        self.value = value

    def __lt__(self, rhs: Self) -> Bool:
        return self.value < rhs.value

    def __eq__(self, rhs: Self) -> Bool:
        return self.value == rhs.value


def test_empty_singleton_and_two_element_searches() raises:
    var empty = List[Int64]()
    assert_equal(bisect_left(empty, 4), 0)
    assert_equal(bisect_right(empty, 4), 0)

    var singleton = List[Int64]()
    singleton.append(4)
    assert_equal(bisect_left(singleton, 3), 0)
    assert_equal(bisect_right(singleton, 3), 0)
    assert_equal(bisect_left(singleton, 4), 0)
    assert_equal(bisect_right(singleton, 4), 1)
    assert_equal(bisect_left(singleton, 5), 1)
    assert_equal(bisect_right(singleton, 5), 1)

    var pair = List[Int64]()
    pair.append(1)
    pair.append(3)
    assert_equal(bisect_left(pair, 0), 0)
    assert_equal(bisect_right(pair, 4), 2)
    assert_equal(bisect_left(pair, 2), 1)
    assert_equal(bisect_right(pair, 2), 1)


def test_sorted_values_and_duplicate_insertion_points() raises:
    var values = List[Int64]()
    values.append(-5)
    values.append(-2)
    values.append(0)
    values.append(2)
    values.append(2)
    values.append(2)
    values.append(7)

    assert_equal(bisect_left(values, -9), 0)
    assert_equal(bisect_right(values, 9), 7)
    assert_equal(bisect_left(values, 1), 3)
    assert_equal(bisect_right(values, 1), 3)
    assert_equal(bisect_left(values, 2), 3)
    assert_equal(bisect_right(values, 2), 6)


def test_all_equal_values_and_search_is_read_only() raises:
    var values = List[Int64]()
    values.append(6)
    values.append(6)
    values.append(6)
    values.append(6)

    assert_equal(bisect_left(values, 6), 0)
    assert_equal(bisect_right(values, 6), 4)
    assert_i64_values(values, 6, 6, 6, 6)


def test_restricted_and_empty_intervals() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(2)
    values.append(3)

    assert_equal(bisect_left(values, 2, 2, 4), 2)
    assert_equal(bisect_right(values, 2, 2, 4), 3)
    assert_equal(bisect_left(values, 2, 0, 2), 1)
    assert_equal(bisect_right(values, 2, 0, 2), 2)
    assert_equal(bisect_left(values, 2, 2, 2), 2)
    assert_equal(bisect_right(values, 2, 2, 2), 2)
    assert_equal(bisect_left(values, 2, 4, 4), 4)
    assert_equal(bisect_right(values, 2, 4, 4), 4)
    assert_equal(bisect_left(values, 2, 4), 4)
    assert_equal(bisect_right(values, 2, 4), 4)
    assert_equal(bisect_left(values, 2, hi=4), 1)
    assert_equal(bisect_right(values, 2, lo=2, hi=4), 3)


def test_invalid_search_bounds_raise_before_access() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(3)

    with assert_raises(contains="lo must be non-negative"):
        _ = bisect_left(values, 2, -1, 2)
    with assert_raises(contains="hi must be non-negative"):
        _ = bisect_right(values, 2, 0, -1)
    with assert_raises(contains="lo must not exceed hi"):
        _ = bisect_left(values, 2, 2, 1)
    with assert_raises(contains="hi must not exceed list length"):
        _ = bisect_right(values, 2, 0, 4)
    with assert_raises(contains="lo must not exceed list length"):
        _ = bisect_left(values, 2, 4, 4)

    var empty = List[Int64]()
    assert_equal(bisect_left(empty, 2, 0, 0), 0)
    assert_equal(bisect_right(empty, 2, 0, 0), 0)


def test_invalid_insort_bounds_leave_list_unchanged() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(3)

    with assert_raises(contains="lo must be non-negative"):
        insort_left(values, 2, -1, 2)
    assert_i64_values(values, 1, 2, 3)

    with assert_raises(contains="hi must be non-negative"):
        insort_right(values, 2, 0, -1)
    assert_i64_values(values, 1, 2, 3)

    with assert_raises(contains="lo must not exceed hi"):
        insort_left(values, 2, 2, 1)
    assert_i64_values(values, 1, 2, 3)

    with assert_raises(contains="hi must not exceed list length"):
        insort_right(values, 2, 0, 4)
    assert_i64_values(values, 1, 2, 3)

    with assert_raises(contains="lo must not exceed list length"):
        insort_left(values, 2, 4, 4)
    assert_i64_values(values, 1, 2, 3)

    var empty = List[Int64]()
    insort_left(empty, 2, 0, 0)
    assert_i64_values(empty, 2)


def test_insort_left_and_right_duplicate_placement() raises:
    var left = List[Int64]()
    left.append(1)
    left.append(2)
    left.append(2)
    left.append(3)
    insort_left(left, 2)
    assert_i64_values(left, 1, 2, 2, 2, 3)

    var right = List[Int64]()
    right.append(1)
    right.append(2)
    right.append(2)
    right.append(3)
    insort_right(right, 2)
    assert_i64_values(right, 1, 2, 2, 2, 3)
    assert_equal(bisect_left(right, 2), 1)
    assert_equal(bisect_right(right, 2), 4)


def test_insort_empty_beginning_middle_and_end() raises:
    var empty = List[Int64]()
    insort_left(empty, 2)
    assert_i64_values(empty, 2)

    var beginning = List[Int64]()
    beginning.append(2)
    beginning.append(3)
    insort_right(beginning, 1)
    assert_i64_values(beginning, 1, 2, 3)

    var middle = List[Int64]()
    middle.append(1)
    middle.append(3)
    insort_left(middle, 2)
    assert_i64_values(middle, 1, 2, 3)

    var end = List[Int64]()
    end.append(1)
    end.append(2)
    insort_right(end, 3)
    assert_i64_values(end, 1, 2, 3)

    var named_hi = List[Int64]()
    named_hi.append(1)
    named_hi.append(2)
    insort_left(named_hi, 2, hi=2)
    assert_i64_values(named_hi, 1, 2, 2)


def test_repeated_insertions_preserve_sorted_order() raises:
    var values = List[Int64]()
    insort_left(values, 3)
    insort_right(values, -2)
    insort_left(values, 3)
    insort_right(values, 0)
    insort_left(values, -2)
    assert_i64_values(values, -2, -2, 0, 3, 3)


def test_float64_search_and_insertion() raises:
    var values = List[Float64]()
    values.append(-1.5)
    values.append(2.25)
    assert_equal(bisect_left(values, 0.0), 1)
    assert_equal(bisect_right(values, 2.25), 2)

    insort_left(values, 2.25)
    assert_equal(len(values), 3)
    assert_equal(values[1], 2.25)
    assert_equal(values[2], 2.25)

    insort_right(values, 2.25)
    assert_equal(len(values), 4)
    assert_equal(bisect_left(values, 2.25), 1)
    assert_equal(bisect_right(values, 2.25), 4)


def test_string_search_and_insertion() raises:
    var values = List[String]()
    values.append("alpha")
    values.append("gamma")
    assert_equal(bisect_left(values, String("beta")), 1)
    insort_right(values, String("beta"))
    assert_equal(len(values), 3)
    assert_equal(values[1], String("beta"))
    assert_equal(values[2], String("gamma"))
    assert_equal(bisect_right(values, String("beta")), 2)

    insort_left(values, String("beta"))
    assert_equal(len(values), 4)
    assert_equal(bisect_left(values, String("beta")), 1)
    assert_equal(bisect_right(values, String("beta")), 3)


def test_custom_comparable_search_and_insertion() raises:
    var values = List[Score]()
    values.append(Score(1))
    values.append(Score(2))
    values.append(Score(2))
    values.append(Score(4))

    assert_equal(bisect_left(values, Score(2)), 1)
    assert_equal(bisect_right(values, Score(2)), 3)
    insort_left(values, Score(2))
    assert_equal(len(values), 5)
    assert_equal(values[1].value, 2)
    assert_equal(values[2].value, 2)
    assert_equal(values[3].value, 2)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
