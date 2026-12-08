"""Inclusive and exclusive quantile cut points."""

from std.collections import List

from mojo_statistics.central_tendency import _copy_sorted
from mojo_statistics.numeric import _int64_to_float



def _quantiles_float(sorted: List[Float64], n: Int, inclusive: Bool) -> List[Float64]:
    var result = List[Float64]()
    for i in range(1, n):
        var index: Int
        var delta: Int
        var left: Float64
        var right: Float64
        if inclusive:
            var scaled = i * (len(sorted) - 1)
            index = scaled // n
            delta = scaled - index * n
            left = sorted[index]
            right = sorted[index + 1]
        else:
            var scaled = i * (len(sorted) + 1)
            index = scaled // n
            if index < 1:
                index = 1
            if index > len(sorted) - 1:
                index = len(sorted) - 1
            delta = scaled - index * n
            left = sorted[index - 1]
            right = sorted[index]
        result.append((left * Float64(n - delta) + right * Float64(delta)) / Float64(n))
    return result^


def quantiles(
    data: List[Int64], n: Int = 4, method: String = "exclusive"
) raises -> List[Float64]:
    """Return interpolated quantile cut points for Int64 data."""
    if n < 1:
        raise Error("n must be at least 1")
    if len(data) < 2:
        raise Error("must have at least two data points")
    var inclusive = False
    if method == "inclusive":
        inclusive = True
    elif method != "exclusive":
        raise Error("method must be 'exclusive' or 'inclusive'")
    var sorted_ints = _copy_sorted(data)
    var sorted = List[Float64]()
    for value in sorted_ints:
        sorted.append(_int64_to_float(value))
    return _quantiles_float(sorted, n, inclusive)


def quantiles(
    data: List[Float64], n: Int = 4, method: String = "exclusive"
) raises -> List[Float64]:
    """Return interpolated quantile cut points for Float64 data."""
    if n < 1:
        raise Error("n must be at least 1")
    if len(data) < 2:
        raise Error("must have at least two data points")
    var inclusive = False
    if method == "inclusive":
        inclusive = True
    elif method != "exclusive":
        raise Error("method must be 'exclusive' or 'inclusive'")
    var sorted = _copy_sorted(data)
    return _quantiles_float(sorted, n, inclusive)
