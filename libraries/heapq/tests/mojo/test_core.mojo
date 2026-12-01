"""Native correctness tests for the supported Heapq API."""

from std.collections import List
from std.testing import TestSuite, assert_equal, assert_raises

from mojo_heapq import heapify, heappop, heappush, heappushpop, heapreplace


def assert_heap(heap: List[Int64]):
    for index in range(1, len(heap)):
        var parent = (index - 1) // 2
        assert heap[parent] <= heap[index]


def count_value(values: List[Int64], target: Int64) -> Int:
    var count = 0
    for value in values:
        if value == target:
            count += 1
    return count


def assert_same_multiset(left: List[Int64], right: List[Int64]) raises:
    assert_equal(len(left), len(right))
    for value in left:
        assert_equal(count_value(left, value), count_value(right, value))


def assert_values(actual: List[Int64], expected: List[Int64]) raises:
    assert_equal(len(actual), len(expected))
    for index in range(len(actual)):
        assert_equal(actual[index], expected[index])


def assert_heapify_preserves(mut values: List[Int64]) raises:
    var before = List[Int64]()
    for value in values:
        before.append(value)
    heapify(values)
    assert_heap(values)
    assert_same_multiset(before, values)


def test_heapify_empty_and_singleton() raises:
    var empty = List[Int64]()
    heapify(empty)
    assert_equal(len(empty), 0)

    var singleton = List[Int64]()
    singleton.append(-7)
    heapify(singleton)
    assert_equal(singleton[0], -7)
    assert_heap(singleton)


def test_heapify_shapes_and_preserves_values() raises:
    var values = List[Int64]()
    values.append(9)
    values.append(7)
    values.append(8)
    values.append(1)
    values.append(2)
    values.append(3)
    values.append(4)
    values.append(2)
    var before = List[Int64]()
    for value in values:
        before.append(value)

    heapify(values)

    assert_heap(values)
    assert_same_multiset(before, values)


def test_heapify_duplicate_negative_and_boundary_values() raises:
    var values = List[Int64]()
    values.append(Int64.MAX)
    values.append(Int64.MIN)
    values.append(0)
    values.append(-1)
    values.append(Int64.MAX)
    values.append(Int64.MIN)
    values.append(0)
    var before = List[Int64]()
    for value in values:
        before.append(value)

    heapify(values)

    assert_heap(values)
    assert_same_multiset(before, values)
    assert_equal(values[0], Int64.MIN)


def test_heappush_empty_duplicates_and_ordering() raises:
    var heap = List[Int64]()
    heappush(heap, 4)
    heappush(heap, -2)
    heappush(heap, 4)
    heappush(heap, 0)
    heappush(heap, Int64.MIN)
    heappush(heap, Int64.MAX)

    assert_heap(heap)
    assert_equal(heap[0], Int64.MIN)
    assert_equal(count_value(heap, 4), 2)
    assert_equal(count_value(heap, Int64.MAX), 1)


def test_heappop_empty_raises() raises:
    var heap = List[Int64]()
    with assert_raises(contains="heap is empty"):
        _ = heappop(heap)
    assert_equal(len(heap), 0)


def test_heappop_singleton_and_two_elements() raises:
    var singleton = List[Int64]()
    singleton.append(11)
    assert_equal(heappop(singleton), 11)
    assert_equal(len(singleton), 0)

    var pair = List[Int64]()
    pair.append(7)
    pair.append(-3)
    heapify(pair)
    assert_equal(heappop(pair), -3)
    assert_equal(len(pair), 1)
    assert_equal(pair[0], 7)
    assert_heap(pair)


def test_heappop_repeatedly_returns_sorted_values() raises:
    var heap = List[Int64]()
    heap.append(4)
    heap.append(1)
    heap.append(3)
    heap.append(1)
    heap.append(9)
    heap.append(-2)
    heap.append(0)
    heapify(heap)

    var expected = List[Int64]()
    expected.append(-2)
    expected.append(0)
    expected.append(1)
    expected.append(1)
    expected.append(3)
    expected.append(4)
    expected.append(9)
    for value in expected:
        assert_equal(heappop(heap), value)
        assert_heap(heap)
    assert_equal(len(heap), 0)


def test_heappushpop_empty_and_no_replacement_cases() raises:
    var empty = List[Int64]()
    assert_equal(heappushpop(empty, 5), 5)
    assert_equal(len(empty), 0)

    var heap = List[Int64]()
    heap.append(1)
    heap.append(3)
    heap.append(5)
    heapify(heap)
    var before = List[Int64]()
    for value in heap:
        before.append(value)

    assert_equal(heappushpop(heap, -1), -1)
    assert_values(heap, before)
    assert_equal(heappushpop(heap, 1), 1)
    assert_values(heap, before)
    assert_heap(heap)


def test_heappushpop_replaces_root_only_for_larger_item() raises:
    var heap = List[Int64]()
    heap.append(1)
    heap.append(3)
    heap.append(5)
    heapify(heap)

    assert_equal(heappushpop(heap, 4), 1)
    assert_heap(heap)
    assert_equal(heap[0], 3)
    assert_equal(count_value(heap, 4), 1)
    assert_equal(count_value(heap, 1), 0)


def test_heapreplace_empty_raises() raises:
    var heap = List[Int64]()
    with assert_raises(contains="heap is empty"):
        _ = heapreplace(heap, 4)
    assert_equal(len(heap), 0)


def test_heapreplace_singleton_smaller_equal_and_larger() raises:
    var singleton = List[Int64]()
    singleton.append(3)
    assert_equal(heapreplace(singleton, -4), 3)
    assert_equal(singleton[0], -4)
    assert_heap(singleton)
    assert_equal(heapreplace(singleton, -4), -4)
    assert_equal(singleton[0], -4)

    var heap = List[Int64]()
    heap.append(1)
    heap.append(3)
    heap.append(2)
    heapify(heap)
    assert_equal(heapreplace(heap, 9), 1)
    assert_heap(heap)
    assert_equal(heap[0], 2)
    assert_equal(count_value(heap, 9), 1)


def test_mixed_operations_preserve_heap_invariant() raises:
    var heap = List[Int64]()
    var source = List[Int64]()
    for index in range(128):
        var value = Int64((index * 37) % 53 - 26)
        source.append(value)
        heappush(heap, value)
        assert_heap(heap)

    assert_same_multiset(source, heap)
    for index in range(64):
        if index % 3 == 0:
            var popped = heappop(heap)
            assert popped >= Int64.MIN
        elif index % 3 == 1:
            _ = heappushpop(heap, Int64(index - 32))
        else:
            _ = heapreplace(heap, Int64(index - 32))
        assert_heap(heap)


def test_heapify_generated_values() raises:
    var values = List[Int64]()
    var before = List[Int64]()
    for index in range(256):
        var value = Int64((index * 37) % 101 - 50)
        values.append(value)
        before.append(value)

    heapify(values)

    assert_heap(values)
    assert_same_multiset(before, values)
    assert_equal(values[0], -50)


def test_heappop_int64_boundaries() raises:
    var heap = List[Int64]()
    heap.append(Int64.MAX)
    heap.append(Int64.MIN)
    heap.append(0)
    heap.append(-1)
    heap.append(1)
    heap.append(Int64.MIN)
    heap.append(Int64.MAX)
    heapify(heap)

    var expected = List[Int64]()
    expected.append(Int64.MIN)
    expected.append(Int64.MIN)
    expected.append(-1)
    expected.append(0)
    expected.append(1)
    expected.append(Int64.MAX)
    expected.append(Int64.MAX)
    for value in expected:
        assert_equal(heappop(heap), value)
        assert_heap(heap)
    assert_equal(len(heap), 0)


def test_heapify_small_shape_matrix() raises:
    var pair = List[Int64]()
    pair.append(2)
    pair.append(1)
    assert_heapify_preserves(pair)

    var ascending = List[Int64]()
    var descending = List[Int64]()
    var negatives = List[Int64]()
    var zero_heavy = List[Int64]()
    var all_equal = List[Int64]()
    for index in range(64):
        ascending.append(Int64(index))
        descending.append(Int64(63 - index))
        negatives.append(Int64(-index - 1))
        if index % 5 != 0:
            zero_heavy.append(0)
        else:
            zero_heavy.append(-1)
        all_equal.append(-3)
    assert_heapify_preserves(ascending)
    assert_heapify_preserves(descending)
    assert_heapify_preserves(negatives)
    assert_heapify_preserves(zero_heavy)
    assert_heapify_preserves(all_equal)

    var already_heap = List[Int64]()
    for index in range(64):
        already_heap.append(Int64(index))
    assert_heapify_preserves(already_heap)


def test_heapify_alternating_int64_extremes() raises:
    var values = List[Int64]()
    for index in range(32):
        if index % 2 == 0:
            values.append(Int64.MIN)
        else:
            values.append(Int64.MAX)
    assert_heapify_preserves(values)
    assert_equal(values[0], Int64.MIN)


def test_heappush_large_heap_and_length_changes() raises:
    var heap = List[Int64]()
    for index in range(1024, 0, -1):
        var previous_length = len(heap)
        heappush(heap, Int64(index))
        assert_equal(len(heap), previous_length + 1)
        assert_heap(heap)

    heappush(heap, Int64.MIN)
    heappush(heap, Int64.MAX)
    assert_equal(len(heap), 1026)
    assert_heap(heap)
    assert_equal(heappop(heap), Int64.MIN)
    for expected in range(1, 1025):
        assert_equal(heappop(heap), Int64(expected))
        assert_heap(heap)
    assert_equal(heappop(heap), Int64.MAX)
    assert_equal(len(heap), 0)


def test_heapreplace_length_and_boundary_values() raises:
    var heap = List[Int64]()
    heap.append(Int64.MIN + 1)
    heap.append(0)
    heap.append(Int64.MAX - 1)
    heapify(heap)
    var original_length = len(heap)

    assert_equal(heapreplace(heap, Int64.MIN), Int64.MIN + 1)
    assert_equal(len(heap), original_length)
    assert_equal(heap[0], Int64.MIN)
    assert_heap(heap)

    assert_equal(heapreplace(heap, Int64.MAX), Int64.MIN)
    assert_equal(len(heap), original_length)
    assert_heap(heap)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
