"""Means, medians, and frequency statistics."""

from std.collections import List
from std.math import exp, log

from mojo_statistics.numeric import _int64_to_float, _neumaier_mean, _neumaier_sum


def _as_floats(data: List[Int64]) raises -> List[Float64]:
    var result = List[Float64]()
    for value in data:
        result.append(_int64_to_float(value))
    return result^


def _accurate_exp(value: Float64) -> Float64:
    if value > 700.0 or value < -700.0:
        return exp(value)
    var quotient = value / 0.6931471805599453
    var exponent: Int
    if quotient >= 0:
        exponent = Int(quotient + 0.5)
    else:
        exponent = Int(quotient - 0.5)
    var reduced = value - Float64(exponent) * 0.6931471805599453
    var scale = Float64(1)
    if exponent >= 0:
        for _ in range(exponent):
            scale *= 2.0
    else:
        for _ in range(-exponent):
            scale /= 2.0
    return exp(reduced) * scale


def _copy_sorted(data: List[Int64]) -> List[Int64]:
    var result = List[Int64]()
    for value in data:
        result.append(value)
    sort(result)
    return result^


def _copy_sorted(data: List[Float64]) -> List[Float64]:
    var result = List[Float64]()
    for value in data:
        result.append(value)
    sort(result)
    return result^


def _copy_sorted(data: List[String]) -> List[String]:
    var result = List[String]()
    for value in data:
        result.append(value)
    sort(result)
    return result^


def mean(data: List[Int64]) raises -> Float64:
    """Return the arithmetic mean as Float64; reject inexact Int64 conversion."""
    if len(data) == 0:
        raise Error("mean requires at least one data point")
    return _neumaier_mean(_as_floats(data))


def mean(data: List[Float64]) raises -> Float64:
    """Return the compensated arithmetic mean of Float64 data."""
    if len(data) == 0:
        raise Error("mean requires at least one data point")
    return _neumaier_mean(data)


def fmean(data: List[Int64]) raises -> Float64:
    """Return the compensated floating-point mean of Int64 data."""
    return mean(data)


def fmean(data: List[Float64]) raises -> Float64:
    """Return the compensated floating-point mean of Float64 data."""
    return mean(data)


def _weighted_fmean(data: List[Float64], weights: List[Float64]) raises -> Float64:
    if len(data) != len(weights):
        raise Error("data and weights must be the same length")
    if len(data) == 0:
        raise Error("fmean requires at least one data point")
    var data_scale = Float64(0)
    var weight_scale = Float64(0)
    for index in range(len(data)):
        if abs(data[index]) > data_scale:
            data_scale = abs(data[index])
        if abs(weights[index]) > weight_scale:
            weight_scale = abs(weights[index])
    if weight_scale == 0:
        raise Error("sum of weights must be non-zero")
    var products = List[Float64]()
    var normalized_weights = List[Float64]()
    for index in range(len(data)):
        var normalized_weight = weights[index] / weight_scale
        normalized_weights.append(normalized_weight)
        if data_scale == 0:
            products.append(0.0)
        else:
            products.append((data[index] / data_scale) * normalized_weight)
    var denominator = _neumaier_sum(normalized_weights)
    if denominator == 0:
        raise Error("sum of weights must be non-zero")
    if data_scale == 0:
        return 0.0
    return data_scale * (_neumaier_sum(products) / denominator)


def fmean(data: List[Int64], weights: List[Int64]) raises -> Float64:
    """Return the weighted mean; data and weights must have equal lengths."""
    if len(data) != len(weights):
        raise Error("data and weights must be the same length")
    if len(data) == 0:
        raise Error("fmean requires at least one data point")
    var float_data = _as_floats(data)
    var float_weights = _as_floats(weights)
    var products = List[Float64]()
    for index in range(len(data)):
        products.append(float_data[index] * float_weights[index])
    var denominator = _neumaier_sum(float_weights)
    if denominator == 0:
        raise Error("sum of weights must be non-zero")
    return _neumaier_sum(products) / denominator


def fmean(data: List[Float64], weights: List[Float64]) raises -> Float64:
    """Return the weighted mean; data and weights must have equal lengths."""
    return _weighted_fmean(data, weights)


def geometric_mean(data: List[Int64]) raises -> Float64:
    """Return the geometric mean of positive Int64 values."""
    if len(data) == 0:
        raise Error("geometric_mean requires at least one data point")
    var scale_value = data[0]
    var minimum = data[0]
    for value in data:
        if value <= 0:
            raise Error("geometric_mean requires positive data")
        if value > scale_value:
            scale_value = value
        if value < minimum:
            minimum = value
    var scale = _int64_to_float(scale_value)
    var logs = List[Float64]()
    if Float64(minimum) >= scale * 0.5:
        for value in data:
            logs.append(log(_int64_to_float(value) / scale))
        return scale * _accurate_exp(_neumaier_sum(logs) / Float64(len(data)))
    for value in data:
        logs.append(log(_int64_to_float(value)))
    return _accurate_exp(_neumaier_sum(logs) / Float64(len(data)))


def geometric_mean(data: List[Float64]) raises -> Float64:
    """Return the geometric mean of positive Float64 values."""
    if len(data) == 0:
        raise Error("geometric_mean requires at least one data point")
    var scale = Float64(0)
    var minimum = Float64(0)
    for index in range(len(data)):
        var value = data[index]
        if value != value:
            raise Error("geometric_mean does not support NaN")
        if value <= 0:
            raise Error("geometric_mean requires positive data")
        if index == 0 or value > scale:
            scale = value
        if index == 0 or value < minimum:
            minimum = value

    var logs = List[Float64]()
    if scale <= 1.0e300 and minimum >= scale * 0.5:
        for value in data:
            logs.append(log(value / scale))
        return scale * _accurate_exp(_neumaier_sum(logs) / Float64(len(data)))
    for value in data:
        logs.append(log(value))
    return _accurate_exp(_neumaier_sum(logs) / Float64(len(data)))


def _harmonic(data: List[Float64], weights: List[Float64]) raises -> Float64:
    if len(data) == 0:
        raise Error("harmonic_mean requires at least one data point")
    if len(data) != len(weights):
        raise Error("data and weights must be the same length")
    var weight_scale = Float64(0)
    var value_scale = Float64(0)
    var has_zero = False
    for index in range(len(data)):
        if data[index] < 0:
            raise Error("harmonic_mean does not support negative values")
        if weights[index] < 0:
            raise Error("harmonic_mean does not support negative weights")
        if abs(weights[index]) > weight_scale:
            weight_scale = abs(weights[index])
        if data[index] == 0 and weights[index] > 0:
            has_zero = True
        elif weights[index] > 0 and (value_scale == 0 or data[index] < value_scale):
            value_scale = data[index]
    if has_zero:
        return 0.0
    if weight_scale == 0:
        raise Error("harmonic_mean sum of weights must be positive")
    var normalized_weights = List[Float64]()
    var reciprocal_products = List[Float64]()
    for index in range(len(data)):
        var normalized_weight = weights[index] / weight_scale
        normalized_weights.append(normalized_weight)
        if normalized_weight > 0:
            reciprocal_products.append(normalized_weight * (value_scale / data[index]))
    var total = _neumaier_sum(normalized_weights)
    if total <= 0:
        raise Error("harmonic_mean sum of weights must be positive")
    var denominator = _neumaier_sum(reciprocal_products)
    if denominator <= 0:
        raise Error("harmonic_mean weighted reciprocal sum must be positive")
    return value_scale * total / denominator


def harmonic_mean(data: List[Int64]) raises -> Float64:
    """Return the harmonic mean; a zero value produces zero."""
    var values = _as_floats(data)
    var weights = List[Float64]()
    for _ in data:
        weights.append(1.0)
    return _harmonic(values, weights)


def harmonic_mean(data: List[Float64]) raises -> Float64:
    """Return the harmonic mean; a zero value produces zero."""
    var weights = List[Float64]()
    for _ in data:
        weights.append(1.0)
    return _harmonic(data, weights)


def harmonic_mean(data: List[Int64], weights: List[Int64]) raises -> Float64:
    """Return the weighted harmonic mean for Int64 data and weights."""
    var values = _as_floats(data)
    var float_weights = _as_floats(weights)
    return _harmonic(values, float_weights)


def harmonic_mean(data: List[Float64], weights: List[Float64]) raises -> Float64:
    """Return the weighted harmonic mean for Float64 data and weights."""
    return _harmonic(data, weights)


def median(data: List[Int64]) raises -> Float64:
    """Return the middle value or mean of the two middle values as Float64."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    var middle = len(sorted) // 2
    if len(sorted) % 2 == 1:
        return _int64_to_float(sorted[middle])
    return (_int64_to_float(sorted[middle - 1]) / 2.0) + (_int64_to_float(sorted[middle]) / 2.0)


def median(data: List[Float64]) raises -> Float64:
    """Return the middle value or mean of the two middle values as Float64."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    var middle = len(sorted) // 2
    if len(sorted) % 2 == 1:
        return sorted[middle]
    var left = sorted[middle - 1]
    var right = sorted[middle]
    if left < 0 and right >= 0:
        return left / 2.0 + right / 2.0
    return left + (right - left) / 2.0


def median_low(data: List[Int64]) raises -> Int64:
    """Return the lower middle original Int64 value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[(len(sorted) - 1) // 2]


def median_low(data: List[Float64]) raises -> Float64:
    """Return the lower middle original Float64 value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[(len(sorted) - 1) // 2]


def median_low(data: List[String]) raises -> String:
    """Return the lower middle original String value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[(len(sorted) - 1) // 2]


def median_high(data: List[Int64]) raises -> Int64:
    """Return the upper middle original Int64 value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[len(sorted) // 2]


def median_high(data: List[Float64]) raises -> Float64:
    """Return the upper middle original Float64 value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[len(sorted) // 2]


def median_high(data: List[String]) raises -> String:
    """Return the upper middle original String value."""
    if len(data) == 0:
        raise Error("no median for empty data")
    var sorted = _copy_sorted(data)
    return sorted[len(sorted) // 2]


def median_grouped(data: List[Int64], interval: Float64 = 1.0) raises -> Float64:
    """Estimate grouped-data median; bins must be centered on interval multiples."""
    if len(data) == 0:
        raise Error("no median for empty data")
    if interval <= 0:
        raise Error("interval must be positive")
    var sorted = _copy_sorted(data)
    var x = _int64_to_float(sorted[len(sorted) // 2])
    var below = 0
    var equal = 0
    for value in sorted:
        if value < sorted[len(sorted) // 2]:
            below += 1
        elif value == sorted[len(sorted) // 2]:
            equal += 1
    return x - interval / 2.0 + interval * (Float64(len(sorted)) / 2.0 - Float64(below)) / Float64(equal)


def median_grouped(data: List[Float64], interval: Float64 = 1.0) raises -> Float64:
    """Estimate grouped-data median; bins must be centered on interval multiples."""
    if len(data) == 0:
        raise Error("no median for empty data")
    if interval <= 0:
        raise Error("interval must be positive")
    var sorted = _copy_sorted(data)
    var midpoint = sorted[len(sorted) // 2]
    var below = 0
    var equal = 0
    for value in sorted:
        if value < midpoint:
            below += 1
        elif value == midpoint:
            equal += 1
    return midpoint - interval / 2.0 + interval * (Float64(len(sorted)) / 2.0 - Float64(below)) / Float64(equal)


def mode(data: List[Int64]) raises -> Int64:
    """Return the first-seen value with greatest frequency."""
    if len(data) == 0:
        raise Error("no mode for empty data")
    var best = data[0]
    var best_count = 0
    for candidate in data:
        var count = 0
        for value in data:
            if value == candidate:
                count += 1
        if count > best_count:
            best = candidate
            best_count = count
    return best


def mode(data: List[String]) raises -> String:
    """Return the first-seen value with greatest frequency."""
    if len(data) == 0:
        raise Error("no mode for empty data")
    var best = data[0]
    var best_count = 0
    for candidate in data:
        var count = 0
        for value in data:
            if value == candidate:
                count += 1
        if count > best_count:
            best = candidate
            best_count = count
    return best


def multimode(data: List[Int64]) raises -> List[Int64]:
    """Return all most-frequent Int64 values in first-seen order."""
    if len(data) == 0:
        var empty = List[Int64]()
        return empty^
    var counts = List[Int]()
    var maximum = 0
    for candidate in data:
        var count = 0
        for value in data:
            if value == candidate:
                count += 1
        counts.append(count)
        if count > maximum:
            maximum = count
    var result = List[Int64]()
    for index in range(len(data)):
        if counts[index] == maximum:
            var seen = False
            for earlier in range(index):
                if data[earlier] == data[index]:
                    seen = True
            if not seen:
                result.append(data[index])
    return result^


def multimode(data: List[String]) raises -> List[String]:
    """Return all most-frequent String values in first-seen order."""
    if len(data) == 0:
        var empty = List[String]()
        return empty^
    var counts = List[Int]()
    var maximum = 0
    for candidate in data:
        var count = 0
        for value in data:
            if value == candidate:
                count += 1
        counts.append(count)
        if count > maximum:
            maximum = count
    var result = List[String]()
    for index in range(len(data)):
        if counts[index] == maximum:
            var seen = False
            for earlier in range(index):
                if data[earlier] == data[index]:
                    seen = True
            if not seen:
                result.append(data[index])
    return result^
