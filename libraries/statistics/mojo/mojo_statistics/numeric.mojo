"""Private numerical helpers shared by the Statistics operations."""

from std.collections import List


def _int64_to_float(value: Int64) raises -> Float64:
    if value < -9007199254740992 or value > 9007199254740992:
        raise Error("Int64 value is outside the exact Float64 integer range")
    return Float64(value)


def _neumaier_sum(values: List[Float64]) -> Float64:
    var total = Float64(0)
    var correction = Float64(0)
    for value in values:
        var updated = total + value
        if abs(total) >= abs(value):
            correction += (total - updated) + value
        else:
            correction += (value - updated) + total
        total = updated
    return total + correction


def _neumaier_mean(values: List[Float64]) -> Float64:
    if len(values) == 0:
        return 0.0
    var all_equal = True
    for value in values:
        if value != values[0]:
            all_equal = False
            break
    if all_equal:
        return values[0]
    var scale = 1.0 / Float64(len(values))
    var total = Float64(0)
    var correction = Float64(0)
    for value in values:
        var term = value * scale
        var updated = total + term
        if abs(total) >= abs(term):
            correction += (total - updated) + term
        else:
            correction += (term - updated) + total
        total = updated
    return total + correction
