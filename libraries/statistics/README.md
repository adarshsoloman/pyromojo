# Statistics (Mojo port)

## Release status

- **Version:** v0.1.0
- **Status:** `statistics-v0.1.0` source release; no package artifact is provided.

This is a native Mojo implementation inspired by the univariate descriptive-statistics API in Python 3.12's `statistics` module. It is not a drop-in replacement and does not claim complete CPython compatibility.

## Implemented API

All functions accept typed Mojo `List` values, not arbitrary Python iterables. Numeric calculation results are `Float64`; order-statistic and mode functions that select an input value preserve its element type.

| Function | Inputs and return value | Errors and behavior |
|---|---|---|
| `mean(data: List[Int64] or List[Float64]) raises -> Float64` | Arithmetic mean. | Empty input raises Mojo `Error`. Int64 elements outside the exact Float64 integer range are rejected. |
| `fmean(data: List[Int64] or List[Float64]) raises -> Float64` | Compensated floating-point mean. Weighted overloads accept a second `List` of the same element type and return `Float64`. | Empty data, unequal lengths, or zero total weight raise Mojo `Error`. |
| `geometric_mean(data: List[Int64] or List[Float64]) raises -> Float64` | Geometric mean using logarithms. | Empty input and any non-positive value raise Mojo `Error`. Float64 NaN is rejected. |
| `harmonic_mean(data: List[Int64] or List[Float64]) raises -> Float64` | Harmonic mean. Weighted overloads accept weights of the same type as the data. | Empty input, unequal lengths, negative values or weights, or a non-positive weighted reciprocal sum raise `Error`; a positive-weight zero datum produces zero. |
| `median(data: List[Int64] or List[Float64]) raises -> Float64` | Middle value or average of the two middle values. | Empty input raises `Error`. |
| `median_low(data: List[Int64], List[Float64], or List[String]) raises -> T` | Lower middle value, preserving its input type. | Empty input raises `Error`. |
| `median_high(data: List[Int64], List[Float64], or List[String]) raises -> T` | Upper middle value, preserving its input type. | Empty input raises `Error`. |
| `median_grouped(data: List[Int64] or List[Float64], interval: Float64 = 1.0) raises -> Float64` | Grouped-data median estimate using CPython's midpoint-frequency interpolation formula. | Empty data or non-positive interval raises `Error`. Caller must ensure values are midpoints of equally spaced bins. |
| `mode(data: List[Int64] or List[String]) raises -> T` | Most frequent value; ties choose the first-seen value. | Empty input raises `Error`. |
| `multimode(data: List[Int64] or List[String]) raises -> List[T]` | All most-frequent values in first-seen order. | Empty input returns an empty list, matching CPython. |
| `variance(data: List[Int64] or List[Float64], xbar: Float64) raises -> Float64` | Sample variance; both no-center and supplied-`xbar` overloads are available. | Requires at least two values. |
| `pvariance(data: List[Int64] or List[Float64], mu: Float64) raises -> Float64` | Population variance; both no-center and supplied-`mu` overloads are available. | Requires at least one value. |
| `stdev(data: List[Int64] or List[Float64], xbar: Float64) raises -> Float64` | Square root of sample variance; optional supplied-center overload. | Same sample-size requirements as `variance`. |
| `pstdev(data: List[Int64] or List[Float64], mu: Float64) raises -> Float64` | Square root of population variance; optional supplied-center overload. | Same sample-size requirements as `pvariance`. |
| `quantiles(data: List[Int64] or List[Float64], n: Int = 4, method: String = "exclusive") raises -> List[Float64]` | `n - 1` cut points using CPython's `exclusive` or `inclusive` interpolation rules. | Requires `n >= 1`, at least two data points, and method equal to `"exclusive"` or `"inclusive"`. |

The shorthand type alternatives in the table correspond to these compiled overloads (all return annotations and `raises` markers are part of the Mojo API):

```mojo
mean(data: List[Int64]) raises -> Float64
mean(data: List[Float64]) raises -> Float64
fmean(data: List[Int64]) raises -> Float64
fmean(data: List[Float64]) raises -> Float64
fmean(data: List[Int64], weights: List[Int64]) raises -> Float64
fmean(data: List[Float64], weights: List[Float64]) raises -> Float64
geometric_mean(data: List[Int64]) raises -> Float64
geometric_mean(data: List[Float64]) raises -> Float64
harmonic_mean(data: List[Int64]) raises -> Float64
harmonic_mean(data: List[Float64]) raises -> Float64
harmonic_mean(data: List[Int64], weights: List[Int64]) raises -> Float64
harmonic_mean(data: List[Float64], weights: List[Float64]) raises -> Float64
median(data: List[Int64]) raises -> Float64
median(data: List[Float64]) raises -> Float64
median_low(data: List[Int64]) raises -> Int64
median_low(data: List[Float64]) raises -> Float64
median_low(data: List[String]) raises -> String
median_high(data: List[Int64]) raises -> Int64
median_high(data: List[Float64]) raises -> Float64
median_high(data: List[String]) raises -> String
median_grouped(data: List[Int64], interval: Float64 = 1.0) raises -> Float64
median_grouped(data: List[Float64], interval: Float64 = 1.0) raises -> Float64
mode(data: List[Int64]) raises -> Int64
mode(data: List[String]) raises -> String
multimode(data: List[Int64]) raises -> List[Int64]
multimode(data: List[String]) raises -> List[String]
variance(data: List[Int64]) raises -> Float64
variance(data: List[Int64], xbar: Float64) raises -> Float64
variance(data: List[Float64]) raises -> Float64
variance(data: List[Float64], xbar: Float64) raises -> Float64
pvariance(data: List[Int64]) raises -> Float64
pvariance(data: List[Int64], mu: Float64) raises -> Float64
pvariance(data: List[Float64]) raises -> Float64
pvariance(data: List[Float64], mu: Float64) raises -> Float64
stdev(data: List[Int64]) raises -> Float64
stdev(data: List[Int64], xbar: Float64) raises -> Float64
stdev(data: List[Float64]) raises -> Float64
stdev(data: List[Float64], xbar: Float64) raises -> Float64
pstdev(data: List[Int64]) raises -> Float64
pstdev(data: List[Int64], mu: Float64) raises -> Float64
pstdev(data: List[Float64]) raises -> Float64
pstdev(data: List[Float64], mu: Float64) raises -> Float64
quantiles(data: List[Int64], n: Int = 4, method: String = "exclusive") raises -> List[Float64]
quantiles(data: List[Float64], n: Int = 4, method: String = "exclusive") raises -> List[Float64]
```

The supplied `xbar`/`mu` is trusted as the caller's mean, as in Python's API; an incorrect value produces an incorrect variance.

### Example

```mojo
from std.collections import List
from mojo_statistics import mean, median, multimode, quantiles, variance

def main() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(2)
    values.append(5)

    print(mean(values))
    print(median(values))
    print(multimode(values))
    print(variance(values))
    print(quantiles(values, 4, "inclusive"))
```

## Types, numerical behavior, and errors

- Supported numeric inputs are homogeneous `List[Int64]` and `List[Float64]`. `List[String]` is supported only by `median_low`, `median_high`, `mode`, and `multimode`.
- Weighted `fmean` and `harmonic_mean` overloads currently require the weights list to use the same numeric type as the data list. Mixed-type lists and mixed data/weight types are not supported.
- Numeric results are `Float64`. To avoid silently rounding an individual integer during conversion, operations that convert Int64 values to Float64 reject values outside `[-2^53, 2^53]`. This does not provide Python arbitrary-precision integer or exact-rational semantics; arithmetic can still incur ordinary Float64 rounding.
- Floating-point means use Neumaier compensated summation; equal-valued data returns that value exactly. Weighted Int64 `fmean` accumulates converted products with compensation rather than normalizing each input first. Int64 values outside the exact Float64 integer range are rejected.
- Variance uses a centered two-pass calculation rather than `E[x²] - E[x]²`. For computed centers, deviations are formed relative to a data baseline to reduce large-offset error. Standard deviations use scaled sum-of-squares directly, so they can remain nonzero even when the corresponding Float64 variance underflows to zero.
- `geometric_mean` requires every value to be strictly positive, matching CPython's zero/negative domain condition. It uses a relative-log path for tightly clustered values, direct logs for broad ranges, and range-reduced exponentiation. Differential floating-point comparisons use `5e-12` relative tolerance plus a magnitude-aware absolute tolerance. Intermediate Float64 range limits still apply. NaN is explicitly rejected; infinity behavior is not comprehensively validated or guaranteed to match CPython.
- `median_grouped` does not verify that values lie on equally spaced interval midpoints. The caller is responsible for that precondition.
- Frequency operations use equality scans rather than requiring generic hashability. They support only the declared Int64 and String overloads. `mode` raises on empty input; `multimode` returns an empty list.
- Errors use Mojo's generic `Error` mechanism and stable messages. There is no Python `StatisticsError` class or Python exception-class parity.

Not implemented in v0.1.0: `covariance`, `correlation`, `linear_regression`, `NormalDist`, arbitrary iterables, Decimal/Fraction types, arbitrary numeric types, and mixed-type data.

## Development and tests

Mojo is pinned to `1.2.0`; Python is pinned to CPython `3.12.3` in this library's Pixi environment. From the repository root:

```bash
pixi install --manifest-path libraries/statistics/pixi.toml
pixi run --manifest-path libraries/statistics/pixi.toml test
pixi run --manifest-path libraries/statistics/pixi.toml test-python
pixi run --manifest-path pixi.toml test-statistics
```

The native suite covers numerical functions, boundary conditions, and errors. Python compatibility tests run the installed CPython 3.12.3 `statistics` implementation as the oracle and invoke the compiled Mojo package through a framed batch CLI. The current deterministic campaign contains 57 hand-written cases and 1,805 generated cases across the 15 implemented functions. Generator seeds are `20261208` for numeric data, `20261209` for grouped integer data, `20261210` for grouped Float64 data, and `20261211` for String data; case labels include the seed and dataset family. It records intentional type/range errors and six subnormal standard-deviation cases where CPython underflows to zero; Mojo's scaled result is checked against a 100-digit Decimal calculation. This is bounded coverage, not proof of complete CPython parity.

## Verified compatibility and numerical limits

- The differential suite verified supported finite Int64/Float64 cases and String order/frequency behavior against CPython 3.12.3. Int64 values that must be converted to Float64 outside `[-2^53, 2^53]` raise Mojo `Error`; this is an intentional restriction rather than Python arbitrary-precision parity.
- CPython's `stdev` and `pstdev` can return `0.0` when deviations around a supplied center are so small that squaring underflows. Mojo computes standard deviation with scaled sum-of-squares and can return the nonzero mathematical result instead. Six deterministic generated supplied-center cases are explicitly tested as this known difference using a 100-digit Decimal oracle.
- `geometric_mean` zero and negative inputs raise Mojo `Error`; zero is not treated as a zero-valued result. Error conditions are tested, but Python exception classes and exact message parity are not provided.
- The numerical tolerances and unsupported inputs described above are part of the current tested contract; generated tests do not establish behavior for all Float64 extremes, NaNs, infinities, or arbitrary Python numeric types.

## Performance Benchmarks

A two-run benchmark campaign compared the current implementation with the actual CPython 3.12.3 standard-library `statistics` functions. The detailed [performance report](benchmarks/performance-report.md) contains all 260 per-run workload records, raw-sample summaries, environment details, and run-to-run comparisons.

### Methodology and environment

- Each run covered 260 deterministic workloads across the 15 implemented functions. All 520 workload checks passed against CPython before timing, and every input list remained unchanged.
- Each workload used two warm-up batches and nine measured samples. The number of repeated calls per sample is adjusted by input size and algorithmic cost; the exact count is in the detailed report.
- Workloads use Int64, Float64, and String inputs where supported, with signed/positive uniform values, large-offset low-variance data, sorted and reverse-sorted data, duplicate-heavy and constant data, grouped midpoints, and repeated/unique strings. Sizes vary by operation from 32 through 1,000,000 elements; the O(n²) frequency functions were tested up to 10,000 elements.
- Results are from one host: AMD Ryzen 7 6800H (x86_64, 16 logical CPUs), Ubuntu 24.04.5 LTS, Linux 7.0.0-28-generic, Mojo 1.2.0 (`2016d0cd`), CPython 3.12.3, and Pixi 0.86.0.
- The final pair had a maximum within-run coefficient of variation of 42.6%; the largest paired run-to-run median change was 89.0% on a small `multimode` workload. The report preserves these and all per-case timings rather than dropping outliers.

### Batch results

The ratio is **Python median batch duration / Mojo median batch duration**: above 1 means the Mojo batch was faster. Ranges are workload-specific and shown separately for both runs; they are not per-call or project-wide speedups.

| Function | Workloads | Mojo faster (Run 1 / Run 2) | Batch-speedup range (Run 1 / Run 2) |
|---|---:|---:|---:|
| `mean` | 8 | 8/8 / 8/8 | 35.3–404× / 35.5–404× |
| `fmean` | 16 | 16/16 / 16/16 | 1.75–13.1× / 1.75–13× |
| `geometric_mean` | 8 | 8/8 / 8/8 | 5.42–9.51× / 5.4–9.31× |
| `harmonic_mean` | 16 | 16/16 / 16/16 | 24.8–105× / 24.8–103× |
| `median` | 13 | 10/13 / 10/13 | 0.635–4.61× / 0.689–4.53× |
| `median_low` | 13 | 9/13 / 9/13 | 0.589–4.9× / 0.379–4.6× |
| `median_high` | 13 | 10/13 / 9/13 | 0.633–4.74× / 0.675–4.5× |
| `median_grouped` | 7 | 7/7 / 7/7 | 2.71–3.93× / 2.75–3.97× |
| `mode` | 15 | 4/15 / 4/15 | 0.00548–5.84× / 0.00541–5.77× |
| `multimode` | 15 | 4/15 / 4/15 | 0.00427–3.41× / 0.00434–4.53× |
| `variance` | 18 | 18/18 / 18/18 | 26.7–101× / 25.6–102× |
| `pvariance` | 18 | 18/18 / 18/18 | 26.6–98.2× / 25.9–102× |
| `stdev` | 18 | 18/18 / 18/18 | 24.7–109× / 25.5–104× |
| `pstdev` | 18 | 18/18 / 18/18 | 23.5–109× / 25.3–112× |
| `quantiles` | 64 | 48/64 / 48/64 | 0.508–5.91× / 0.343–6.1× |

These results show substantial workload dependence. The tested mean, geometric/harmonic mean, and dispersion batches favored Mojo in these runs. Median and quantile cases were mixed. `mode` and `multimode` frequently favored CPython, consistent with the current Mojo equality-scan implementation's O(n²) frequency counting versus CPython's optimized counting approach. This is an observed association, not a claim that every individual workload will behave the same.

### Limitations

- These are **batch-workload measurements**, not isolated function-call latency. Python uses a `functools.partial` call in a Python loop and checksum aggregation; Mojo uses a compiled loop, dispatch helper, and Float64 checksum. Caller-loop and aggregation overhead differ, so the ratios are not a pure language or algorithm comparison.
- Input generation, protocol parsing, CLI compilation, correctness probes, and final cross-language comparison are outside the timed region. Sorting/copying performed inside each public function is included in both implementations.
- Large run-to-run shifts remain for some short workloads even after increasing batch sizes and sample count. The report documents the preliminary campaigns and the final timing policy; interpret small-case ratios cautiously.
- Results are specific to this host and toolchain. They do not establish a universal performance guarantee, and no general claim of superiority over CPython is made.
- Raw JSON and console logs are temporary artifacts under `/tmp/pyromojo-statistics-benchmark/`; only the reviewed detailed Markdown report is tracked.

### Reproducing the benchmark

From the repository root, run the full two-run campaign with the library's Pixi environment:

```bash
pixi run --manifest-path libraries/statistics/pixi.toml python libraries/statistics/benchmarks/run_benchmarks.py --runs 2 --samples 9 --output-dir /tmp/pyromojo-statistics-benchmark
```

The benchmark runner verifies CPython 3.12.3 and Mojo 1.2.0 before collecting results. Use `--report-only` with an output directory containing `environment.json`, `run-1.json`, and `run-2.json` to regenerate its comparison JSON and Markdown report without rerunning timings.

## Reference and provenance

CPython 3.12.3's `statistics` module is used as a behavioral and testing reference only. The implementation is independently written in Mojo; no CPython source code is vendored or copied into it. The Python reference is licensed under PSF-2.0. PyroMojo's project license and third-party notices are documented at the repository root.
