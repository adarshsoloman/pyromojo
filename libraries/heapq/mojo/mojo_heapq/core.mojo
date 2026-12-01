"""Native Mojo min-heap operations over mutable ``List[Int64]`` values."""

from std.collections import List


def _sift_up(mut heap: List[Int64], index: Int):
    """Move the item at ``index`` toward the root until ordered."""
    var item = heap[index]
    var position = index
    while position > 0:
        var parent = (position - 1) // 2
        var parent_item = heap[parent]
        if item >= parent_item:
            break
        heap[position] = parent_item
        position = parent
    heap[position] = item


def _sift_down(mut heap: List[Int64], start: Int):
    """Restore the min-heap invariant below ``start`` using early stop."""
    var end = len(heap)
    var item = heap[start]
    var position = start
    while position < end // 2:
        var left = 2 * position + 1
        var right = left + 1
        var child = left
        if right < end and not (heap[left] < heap[right]):
            child = right

        var child_item = heap[child]
        if child_item >= item:
            break
        heap[position] = child_item
        position = child
    heap[position] = item


def heapify(mut heap: List[Int64]):
    """Transform ``heap`` into a min-heap in place in O(n) time."""
    var index = len(heap) // 2
    while index > 0:
        index -= 1
        _sift_down(heap, index)


def heappush(mut heap: List[Int64], item: Int64):
    """Push ``item`` onto the min-heap in O(log n) amortized time."""
    heap.append(item)
    _sift_up(heap, len(heap) - 1)


def heappop(mut heap: List[Int64]) raises -> Int64:
    """Remove and return the smallest item, or raise ``Error`` if empty."""
    if len(heap) == 0:
        raise Error("heap is empty")

    var root = heap[0]
    var last = heap.pop()
    if len(heap) > 0:
        heap[0] = last
        _sift_down(heap, 0)
    return root


def heappushpop(mut heap: List[Int64], item: Int64) -> Int64:
    """Push ``item`` and pop the minimum, avoiding mutation when possible."""
    if len(heap) > 0 and heap[0] < item:
        var root = heap[0]
        heap[0] = item
        _sift_down(heap, 0)
        return root
    return item


def heapreplace(mut heap: List[Int64], item: Int64) raises -> Int64:
    """Pop and return the current minimum, replacing it with ``item``."""
    if len(heap) == 0:
        raise Error("heap is empty")

    var root = heap[0]
    heap[0] = item
    _sift_down(heap, 0)
    return root
