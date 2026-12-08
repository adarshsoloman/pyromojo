"""Variance and standard-deviation operations."""

from std.collections import List
from std.math import sqrt


from mojo_statistics.numeric import _int64_to_float, _neumaier_mean, _neumaier_sum


def _deviations(data: List[Int64], center: Float64) raises -> List[Float64]:
    var result = List[Float64]()
    for value in data:
        result.append(_int64_to_float(value) - center)
    return result^


def _deviations(data: List[Float64], center: Float64) -> List[Float64]:
    var result = List[Float64]()
    for value in data:
        result.append(value - center)
    return result^


def _int64_deviations_about_computed_mean(data: List[Int64]) raises -> List[Float64]:
    # Work in coordinates relative to a sample value so large common offsets
    # do not degrade the Float64 mean before the small deviations are formed.
    var baseline = data[0]
    var offsets = List[Float64]()
    for value in data:
        _ = _int64_to_float(value)
        offsets.append(Float64(value - baseline))
    var offset_mean = _neumaier_mean(offsets)
    var result = List[Float64]()
    for offset in offsets:
        result.append(offset - offset_mean)
    return result^


def _float_deviations_about_computed_mean(data: List[Float64]) -> List[Float64]:
    var baseline = data[0]
    var offsets = List[Float64]()
    for value in data:
        offsets.append(value - baseline)
    var offset_mean = _neumaier_mean(offsets)
    var result = List[Float64]()
    for offset in offsets:
        result.append(offset - offset_mean)
    return result^


def _sum_squared_deviations(deviations: List[Float64]) -> Float64:
    var terms = List[Float64]()
    for deviation in deviations:
        terms.append(deviation * deviation)
    return _neumaier_sum(terms)


def _scaled_standard_deviation(
    deviations: List[Float64], denominator: Float64
) -> Float64:
    var scale = Float64(0)
    for deviation in deviations:
        if deviation != deviation:
            return deviation
        if abs(deviation) > scale:
            scale = abs(deviation)
    if scale == 0:
        return 0.0
    var normalized_squares = List[Float64]()
    for deviation in deviations:
        var normalized = deviation / scale
        normalized_squares.append(normalized * normalized)
    return scale * sqrt(_neumaier_sum(normalized_squares) / denominator)


def variance(data: List[Int64]) raises -> Float64:
    """Return sample variance (n-1 denominator) as Float64."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _sum_squared_deviations(_int64_deviations_about_computed_mean(data)) / Float64(len(data) - 1)


def variance(data: List[Int64], xbar: Float64) raises -> Float64:
    """Return sample variance using the caller-supplied mean ``xbar``."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _sum_squared_deviations(_deviations(data, xbar)) / Float64(len(data) - 1)


def variance(data: List[Float64]) raises -> Float64:
    """Return sample variance (n-1 denominator) as Float64."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _sum_squared_deviations(_float_deviations_about_computed_mean(data)) / Float64(len(data) - 1)


def variance(data: List[Float64], xbar: Float64) raises -> Float64:
    """Return sample variance using the caller-supplied mean ``xbar``."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _sum_squared_deviations(_deviations(data, xbar)) / Float64(len(data) - 1)


def pvariance(data: List[Int64]) raises -> Float64:
    """Return population variance (n denominator) as Float64."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _sum_squared_deviations(_int64_deviations_about_computed_mean(data)) / Float64(len(data))


def pvariance(data: List[Int64], mu: Float64) raises -> Float64:
    """Return population variance using the caller-supplied population mean."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _sum_squared_deviations(_deviations(data, mu)) / Float64(len(data))


def pvariance(data: List[Float64]) raises -> Float64:
    """Return population variance (n denominator) as Float64."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _sum_squared_deviations(_float_deviations_about_computed_mean(data)) / Float64(len(data))


def pvariance(data: List[Float64], mu: Float64) raises -> Float64:
    """Return population variance using the caller-supplied population mean."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _sum_squared_deviations(_deviations(data, mu)) / Float64(len(data))


def stdev(data: List[Int64]) raises -> Float64:
    """Return the sample standard deviation without squaring tiny deviations directly."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _scaled_standard_deviation(
        _int64_deviations_about_computed_mean(data), Float64(len(data) - 1)
    )


def stdev(data: List[Int64], xbar: Float64) raises -> Float64:
    """Return sample standard deviation using caller-supplied mean ``xbar``."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _scaled_standard_deviation(_deviations(data, xbar), Float64(len(data) - 1))


def stdev(data: List[Float64]) raises -> Float64:
    """Return the sample standard deviation without squaring tiny deviations directly."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _scaled_standard_deviation(
        _float_deviations_about_computed_mean(data), Float64(len(data) - 1)
    )


def stdev(data: List[Float64], xbar: Float64) raises -> Float64:
    """Return sample standard deviation using caller-supplied mean ``xbar``."""
    if len(data) < 2:
        raise Error("variance requires at least two data points")
    return _scaled_standard_deviation(_deviations(data, xbar), Float64(len(data) - 1))


def pstdev(data: List[Int64]) raises -> Float64:
    """Return the population standard deviation."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _scaled_standard_deviation(
        _int64_deviations_about_computed_mean(data), Float64(len(data))
    )


def pstdev(data: List[Int64], mu: Float64) raises -> Float64:
    """Return population standard deviation using caller-supplied mean ``mu``."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _scaled_standard_deviation(_deviations(data, mu), Float64(len(data)))


def pstdev(data: List[Float64]) raises -> Float64:
    """Return the population standard deviation."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _scaled_standard_deviation(
        _float_deviations_about_computed_mean(data), Float64(len(data))
    )


def pstdev(data: List[Float64], mu: Float64) raises -> Float64:
    """Return population standard deviation using caller-supplied mean ``mu``."""
    if len(data) == 0:
        raise Error("pvariance requires at least one data point")
    return _scaled_standard_deviation(_deviations(data, mu), Float64(len(data)))
