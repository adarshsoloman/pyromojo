"""Native tests for the approved Statistics v0.1.0 API."""

from std.collections import List
from std.math import sqrt
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_statistics import (
    fmean,
    geometric_mean,
    harmonic_mean,
    mean,
    median,
    median_grouped,
    median_high,
    median_low,
    multimode,
    mode,
    pstdev,
    pvariance,
    quantiles,
    stdev,
    variance,
)


def assert_close(actual: Float64, expected: Float64, tolerance: Float64 = 1e-10) raises:
    assert_true(abs(actual - expected) <= tolerance)


def floats(values: List[Float64], expected: List[Float64]) raises:
    assert_equal(len(values), len(expected))
    for index in range(len(values)):
        assert_close(values[index], expected[index])


def test_mean_and_fmean() raises:
    var ints = List[Int64]()
    ints.append(1)
    ints.append(2)
    ints.append(6)
    assert_close(mean(ints), 3.0)
    assert_close(fmean(ints), 3.0)

    var floats_data = List[Float64]()
    floats_data.append(1.5)
    floats_data.append(2.5)
    floats_data.append(6.0)
    assert_close(mean(floats_data), 10.0 / 3.0)
    assert_close(fmean(floats_data), 10.0 / 3.0)

    var constant = List[Int64]()
    constant.append(-5)
    constant.append(-5)
    constant.append(-5)
    assert_equal(mean(constant), -5.0)
    assert_equal(fmean(constant), -5.0)

    var weighted_data = List[Float64]()
    weighted_data.append(1.0)
    weighted_data.append(5.0)
    var weights = List[Float64]()
    weights.append(3.0)
    weights.append(1.0)
    assert_close(fmean(weighted_data, weights), 2.0)

    var int_weighted_data = List[Int64]()
    int_weighted_data.append(1)
    int_weighted_data.append(5)
    var int_weights = List[Int64]()
    int_weights.append(3)
    int_weights.append(1)
    assert_close(fmean(int_weighted_data, int_weights), 2.0)

    var cancelling_int_data = List[Int64]()
    cancelling_int_data.append(281474976710656)
    cancelling_int_data.append(0)
    cancelling_int_data.append(-1)
    cancelling_int_data.append(0)
    cancelling_int_data.append(1)
    cancelling_int_data.append(1)
    var cancelling_int_weights = List[Int64]()
    cancelling_int_weights.append(0)
    cancelling_int_weights.append(1)
    cancelling_int_weights.append(3)
    cancelling_int_weights.append(2)
    cancelling_int_weights.append(2)
    cancelling_int_weights.append(1)
    assert_equal(fmean(cancelling_int_data, cancelling_int_weights), 0.0)

    var extreme_data = List[Float64]()
    extreme_data.append(1.0e308)
    extreme_data.append(1.0e308)
    var extreme_weights = List[Float64]()
    extreme_weights.append(1.0e308)
    extreme_weights.append(1.0e308)
    assert_close(fmean(extreme_data, extreme_weights), 1.0e308, 1.0e292)

    var cancellation = List[Float64]()
    cancellation.append(1.0e16)
    cancellation.append(1.0)
    cancellation.append(-1.0e16)
    assert_close(fmean(cancellation), 1.0 / 3.0, 1e-15)

    var large = List[Float64]()
    large.append(1.0e308)
    large.append(1.0e308)
    assert_close(mean(large), 1.0e308, 1.0e292)


def test_mean_errors_and_int64_precision_guard() raises:
    var empty = List[Int64]()
    with assert_raises(contains="mean requires at least one data point"):
        _ = mean(empty)

    var too_large = List[Int64]()
    too_large.append(9007199254740993)
    with assert_raises(contains="exact Float64 integer range"):
        _ = mean(too_large)

    var large_variance_data = List[Int64]()
    large_variance_data.append(9007199254740993)
    large_variance_data.append(9007199254740992)
    with assert_raises(contains="exact Float64 integer range"):
        _ = variance(large_variance_data)

    var data = List[Float64]()
    data.append(1.0)
    var weights = List[Float64]()
    with assert_raises(contains="same length"):
        _ = fmean(data, weights)
    var canceling_weights = List[Float64]()
    canceling_weights.append(1.0)
    canceling_weights.append(-1.0)
    var paired_data = List[Float64]()
    paired_data.append(1.0)
    paired_data.append(3.0)
    with assert_raises(contains="sum of weights"):
        _ = fmean(paired_data, canceling_weights)


def test_empty_input_contracts() raises:
    var empty_ints = List[Int64]()
    var empty_floats = List[Float64]()
    var empty_strings = List[String]()
    with assert_raises(contains="mean requires"):
        _ = mean(empty_ints)
    with assert_raises(contains="mean requires"):
        _ = fmean(empty_floats)
    with assert_raises(contains="geometric_mean requires"):
        _ = geometric_mean(empty_ints)
    with assert_raises(contains="harmonic_mean requires"):
        _ = harmonic_mean(empty_floats)
    with assert_raises(contains="no median"):
        _ = median(empty_ints)
    with assert_raises(contains="no median"):
        _ = median_low(empty_strings)
    with assert_raises(contains="no median"):
        _ = median_high(empty_floats)
    with assert_raises(contains="no median"):
        _ = median_grouped(empty_ints)
    with assert_raises(contains="no mode"):
        _ = mode(empty_ints)
    assert_equal(len(multimode(empty_strings)), 0)
    with assert_raises(contains="at least two"):
        _ = variance(empty_floats)
    with assert_raises(contains="at least one"):
        _ = pvariance(empty_ints)
    with assert_raises(contains="at least two"):
        _ = stdev(empty_ints)
    with assert_raises(contains="at least one"):
        _ = pstdev(empty_floats)
    with assert_raises(contains="at least two"):
        _ = quantiles(empty_floats)


def test_geometric_mean_domain_rejects_zero_and_negative_values() raises:
    var values = List[Float64]()
    values.append(1.0)
    values.append(4.0)
    assert_close(geometric_mean(values), 2.0)
    var extreme = List[Float64]()
    extreme.append(1.0e308)
    extreme.append(1.0e-308)
    assert_close(geometric_mean(extreme), 1.0, 1e-12)

    var zero_int = List[Int64]()
    zero_int.append(0)
    zero_int.append(4)
    with assert_raises(contains="requires positive data"):
        _ = geometric_mean(zero_int)

    var zero_float = List[Float64]()
    zero_float.append(0.0)
    zero_float.append(4.0)
    with assert_raises(contains="requires positive data"):
        _ = geometric_mean(zero_float)

    var negative = List[Float64]()
    negative.append(-1.0)
    with assert_raises(contains="requires positive data"):
        _ = geometric_mean(negative)


def test_harmonic_mean_weighted_and_invalid_inputs() raises:
    var values = List[Float64]()
    values.append(1.0)
    values.append(2.0)
    values.append(4.0)
    assert_close(harmonic_mean(values), 12.0 / 7.0)
    var int_values = List[Int64]()
    int_values.append(2)
    int_values.append(4)
    var int_weights = List[Int64]()
    int_weights.append(1)
    int_weights.append(3)
    assert_close(harmonic_mean(int_values, int_weights), 3.2)

    var weighted_values = List[Float64]()
    weighted_values.append(2.0)
    weighted_values.append(4.0)
    var weights = List[Float64]()
    weights.append(1.0)
    weights.append(3.0)
    assert_close(harmonic_mean(weighted_values, weights), 3.2)

    var tiny_values = List[Float64]()
    tiny_values.append(1.0e-308)
    tiny_values.append(2.0e-308)
    var unit_weights = List[Float64]()
    unit_weights.append(1.0)
    unit_weights.append(1.0)
    var tiny_harmonic = harmonic_mean(tiny_values, unit_weights)
    assert_true(tiny_harmonic > 1.3e-308 and tiny_harmonic < 1.4e-308)

    var zero_values = List[Int64]()
    zero_values.append(0)
    zero_values.append(3)
    assert_equal(harmonic_mean(zero_values), 0.0)

    var bad_weights = List[Float64]()
    bad_weights.append(-1.0)
    bad_weights.append(1.0)
    with assert_raises(contains="negative weights"):
        _ = harmonic_mean(weighted_values, bad_weights)

    var negative_values = List[Float64]()
    negative_values.append(-1.0)
    with assert_raises(contains="negative values"):
        _ = harmonic_mean(negative_values)

    var mismatched_weights = List[Float64]()
    mismatched_weights.append(1.0)
    with assert_raises(contains="same length"):
        _ = harmonic_mean(weighted_values, mismatched_weights)

    var zero_weights = List[Float64]()
    zero_weights.append(0.0)
    zero_weights.append(0.0)
    with assert_raises(contains="sum of weights"):
        _ = harmonic_mean(weighted_values, zero_weights)


def test_medians_and_string_order_statistics() raises:
    var odd = List[Int64]()
    odd.append(8)
    odd.append(-2)
    odd.append(3)
    assert_equal(median(odd), 3.0)
    assert_equal(median_low(odd), 3)
    assert_equal(median_high(odd), 3)

    var even = List[Float64]()
    even.append(4.0)
    even.append(1.0)
    even.append(3.0)
    even.append(2.0)
    assert_equal(median(even), 2.5)
    assert_equal(median_low(even), 2.0)
    assert_equal(median_high(even), 3.0)

    var subnormal = List[Float64]()
    subnormal.append(5.0e-324)
    subnormal.append(5.0e-324)
    assert_equal(median(subnormal), subnormal[0])

    var words = List[String]()
    words.append("pear")
    words.append("apple")
    words.append("orange")
    words.append("banana")
    assert_equal(median_low(words), String("banana"))
    assert_equal(median_high(words), String("orange"))


def test_median_grouped_and_empty_error() raises:
    var grouped = List[Int64]()
    grouped.append(25)
    grouped.append(35)
    grouped.append(35)
    grouped.append(35)
    grouped.append(45)
    assert_close(median_grouped(grouped, 10.0), 35.0)
    var grouped_float = List[Float64]()
    grouped_float.append(1.0)
    grouped_float.append(2.0)
    grouped_float.append(2.0)
    assert_close(median_grouped(grouped_float), 1.75)

    var empty = List[Float64]()
    with assert_raises(contains="no median for empty data"):
        _ = median(empty)


def test_mode_first_seen_and_multimode_tie_order() raises:
    var values = List[Int64]()
    values.append(4)
    values.append(2)
    values.append(4)
    values.append(2)
    values.append(9)
    assert_equal(mode(values), 4)
    var tied = multimode(values)
    assert_equal(len(tied), 2)
    assert_equal(tied[0], 4)
    assert_equal(tied[1], 2)

    var words = List[String]()
    words.append("red")
    words.append("blue")
    words.append("blue")
    words.append("red")
    words.append("green")
    assert_equal(mode(words), String("red"))
    var word_ties = multimode(words)
    assert_equal(len(word_ties), 2)
    assert_equal(word_ties[0], String("red"))
    assert_equal(word_ties[1], String("blue"))

    var empty = List[String]()
    with assert_raises(contains="no mode for empty data"):
        _ = mode(empty)
    var no_modes = multimode(empty)
    assert_equal(len(no_modes), 0)


def test_variance_population_variance_and_standard_deviation() raises:
    var values = List[Float64]()
    values.append(2.0)
    values.append(4.0)
    values.append(4.0)
    values.append(4.0)
    values.append(5.0)
    values.append(5.0)
    values.append(7.0)
    values.append(9.0)
    assert_close(pvariance(values), 4.0)
    assert_close(variance(values), 32.0 / 7.0)
    assert_close(pstdev(values), 2.0)
    assert_close(stdev(values), sqrt(32.0 / 7.0))

    var large_int_offset = List[Int64]()
    large_int_offset.append(1125899906842631)
    large_int_offset.append(1125899906842673)
    large_int_offset.append(1125899906842614)
    large_int_offset.append(1125899906842649)
    large_int_offset.append(1125899906842665)
    large_int_offset.append(1125899906842658)
    large_int_offset.append(1125899906842593)
    large_int_offset.append(1125899906842581)
    large_int_offset.append(1125899906842596)
    large_int_offset.append(1125899906842577)
    large_int_offset.append(1125899906842596)
    large_int_offset.append(1125899906842617)
    large_int_offset.append(1125899906842601)
    large_int_offset.append(1125899906842667)
    large_int_offset.append(1125899906842593)
    large_int_offset.append(1125899906842598)
    large_int_offset.append(1125899906842585)
    large_int_offset.append(1125899906842595)
    assert_close(variance(large_int_offset), 1052.2908496732025, 1e-10)
    assert_close(pvariance(large_int_offset), 993.8302469135803, 1e-10)

    var offset = List[Float64]()
    offset.append(1.0e12 + 0.001)
    offset.append(1.0e12 + 0.002)
    offset.append(1.0e12 + 0.003)
    assert_true(pvariance(offset) > 0.0)
    assert_true(pvariance(offset) < 2e-6)

    var tiny = List[Float64]()
    tiny.append(1.0e-200)
    tiny.append(-1.0e-200)
    var tiny_sample_sd = sqrt(2.0) * 1.0e-200
    var actual_tiny_sample_sd = stdev(tiny)
    assert_true(abs(actual_tiny_sample_sd - tiny_sample_sd) / tiny_sample_sd < 1e-12)
    assert_true(abs(pstdev(tiny) - 1.0e-200) / 1.0e-200 < 1e-12)
    assert_true(abs(stdev(tiny, 0.0) - tiny_sample_sd) / tiny_sample_sd < 1e-12)
    assert_true(abs(pstdev(tiny, 0.0) - 1.0e-200) / 1.0e-200 < 1e-12)

    var one = List[Int64]()
    one.append(7)
    assert_equal(pvariance(one), 0.0)
    with assert_raises(contains="at least two"):
        _ = variance(one)


def test_variance_with_supplied_center() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(3)
    assert_close(variance(values, 2.0), 1.0)
    assert_close(pvariance(values, 2.0), 2.0 / 3.0)


def test_quantiles_exclusive_inclusive_and_parameters() raises:
    var values = List[Int64]()
    values.append(4)
    values.append(1)
    values.append(3)
    values.append(2)
    var exclusive = quantiles(values)
    var expected_exclusive = List[Float64]()
    expected_exclusive.append(1.25)
    expected_exclusive.append(2.5)
    expected_exclusive.append(3.75)
    floats(exclusive, expected_exclusive)

    var float_values = List[Float64]()
    float_values.append(1.0)
    float_values.append(2.0)
    float_values.append(3.0)
    var float_quantiles = quantiles(float_values, 2, "inclusive")
    assert_equal(len(float_quantiles), 1)
    assert_close(float_quantiles[0], 2.0)

    var inclusive = quantiles(values, 4, "inclusive")
    var expected_inclusive = List[Float64]()
    expected_inclusive.append(1.75)
    expected_inclusive.append(2.5)
    expected_inclusive.append(3.25)
    floats(inclusive, expected_inclusive)

    var deciles = quantiles(values, 10, "inclusive")
    assert_equal(len(deciles), 9)
    assert_close(deciles[0], 1.3)
    assert_close(deciles[8], 3.7)

    var one_bucket = quantiles(values, 1)
    assert_equal(len(one_bucket), 0)


def test_quantile_errors() raises:
    var values = List[Float64]()
    values.append(1.0)
    values.append(2.0)
    with assert_raises(contains="n must be at least 1"):
        _ = quantiles(values, 0)
    with assert_raises(contains="method must be"):
        _ = quantiles(values, 4, "unknown")
    var singleton = List[Float64]()
    singleton.append(1.0)
    with assert_raises(contains="at least two"):
        _ = quantiles(singleton)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
