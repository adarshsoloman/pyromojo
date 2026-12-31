"""Native Mojo benchmark driver for mojo_hashlib.

Usage:

    benchmark_hashlib [--validate] < workloads.bin

The timing mode self-times native hashing with ``perf_counter_ns``. Dataset
I/O, workload parsing, input generation for prepared-input workloads, and
validation output are excluded from timed regions. ``--validate`` emits exact
digest bytes for comparison with the CPython 3.12.3 driver.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.time import perf_counter_ns

from mojo_hashlib import (
    Blake2bOptions,
    Blake2sOptions,
    Hash,
    blake2b,
    blake2s,
    md5,
    new,
    sha1,
    sha224,
    sha256,
    sha384,
    sha3_224,
    sha3_256,
    sha3_384,
    sha3_512,
    sha512,
    shake_128,
    shake_256,
)


comptime MAGIC_0: UInt8 = 80  # P
comptime MAGIC_1: UInt8 = 77  # M
comptime MAGIC_2: UInt8 = 72  # H
comptime MAGIC_3: UInt8 = 76  # L
comptime MAGIC_4: UInt8 = 68  # D
comptime MAGIC_5: UInt8 = 48  # 0
comptime MAGIC_6: UInt8 = 48  # 0
comptime MAGIC_7: UInt8 = 49  # 1

comptime VALIDATION_MAGIC_0: UInt8 = 80  # P
comptime VALIDATION_MAGIC_1: UInt8 = 77  # M
comptime VALIDATION_MAGIC_2: UInt8 = 72  # H
comptime VALIDATION_MAGIC_3: UInt8 = 76  # L
comptime VALIDATION_MAGIC_4: UInt8 = 86  # V
comptime VALIDATION_MAGIC_5: UInt8 = 48  # 0
comptime VALIDATION_MAGIC_6: UInt8 = 48  # 0
comptime VALIDATION_MAGIC_7: UInt8 = 49  # 1

comptime CAT_ONE_SHOT: Int = 1
comptime CAT_ONE_SHOT_E2E: Int = 2
comptime CAT_INCREMENTAL: Int = 3
comptime CAT_SHAKE_OUTPUT: Int = 4
comptime CAT_SHAKE_ABSORPTION: Int = 5
comptime CAT_BLAKE2_CONFIG: Int = 6
comptime CAT_BLAKE2_INCREMENTAL: Int = 7
comptime CAT_REPEATED_DIGEST: Int = 8
comptime CAT_CONSTRUCT_EMPTY: Int = 9
comptime CAT_COPY: Int = 10
comptime CAT_REPEATED_FRESH: Int = 11


@fieldwise_init
struct Workload(Copyable, Movable):
    var id: String
    var category: Int
    var algorithm: String
    var config_id: Int
    var input_size: Int
    var chunk_size: Int
    var output_length: Int
    var reps: Int
    var warmups: Int
    var samples: Int
    var latency_samples: Int


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var latencies: List[Int]
    var checksum: Int
    var out_len: Int


def _read_u8(view: Span[UInt8, _], mut offset: Int) raises -> UInt8:
    if offset >= len(view):
        raise Error("dataset: truncated u8")
    var value = view[offset]
    offset += 1
    return value


def _read_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset > len(view) or len(view) - offset < 4:
        raise Error("dataset: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def _read_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("dataset: truncated u64")
    var value: UInt64 = 0
    for _ in range(8):
        value = (value << 8) | UInt64(view[offset])
        offset += 1
    return value


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    var text = String(from_utf8=view[offset : offset + size])
    offset += size
    return text^


def _read_all_stdin() raises -> List[UInt8]:
    var fd = RawFileDescriptor(0)
    var result = List[UInt8]()
    var chunk = List[UInt8](capacity=65536)
    chunk.resize(65536, 0)
    while True:
        var view = Span(chunk)
        var count = fd.read_bytes(view)
        if count == 0:
            break
        result.extend(view[:count])
    return result^


def _parse_dataset(view: Span[UInt8, _]) raises -> List[Workload]:
    if len(view) < 12:
        raise Error("dataset: too short")
    if (
        view[0] != MAGIC_0
        or view[1] != MAGIC_1
        or view[2] != MAGIC_2
        or view[3] != MAGIC_3
        or view[4] != MAGIC_4
        or view[5] != MAGIC_5
        or view[6] != MAGIC_6
        or view[7] != MAGIC_7
    ):
        raise Error("dataset: bad magic")
    var offset = 8
    var count = Int(_read_u32(view, offset))
    var workloads = List[Workload](capacity=count)
    for _ in range(count):
        var identifier = _read_string(view, offset)
        var category = Int(_read_u8(view, offset))
        var config_id = Int(_read_u8(view, offset))
        var algorithm = _read_string(view, offset)
        var input_size = Int(_read_u64(view, offset))
        var chunk_size = Int(_read_u64(view, offset))
        var output_length = Int(_read_u64(view, offset))
        var reps = Int(_read_u64(view, offset))
        var warmups = Int(_read_u64(view, offset))
        var samples = Int(_read_u64(view, offset))
        var latency_samples = Int(_read_u64(view, offset))
        workloads.append(
            Workload(
                id=identifier^,
                category=category,
                algorithm=algorithm^,
                config_id=config_id,
                input_size=input_size,
                chunk_size=chunk_size,
                output_length=output_length,
                reps=reps,
                warmups=warmups,
                samples=samples,
                latency_samples=latency_samples,
            )
        )
    if offset != len(view):
        raise Error("dataset: trailing bytes")
    return workloads^


def _pattern_bytes(size: Int) -> List[UInt8]:
    var out = List[UInt8](capacity=size)
    for index in range(size):
        out.append(UInt8((index * 31 + 7) & 255))
    return out^


def _is_shake(algorithm: String) -> Bool:
    return algorithm == "shake_128" or algorithm == "shake_256"


def _make_hash(algorithm: String) raises -> Hash:
    if algorithm == "md5":
        return md5()
    if algorithm == "sha1":
        return sha1()
    if algorithm == "sha224":
        return sha224()
    if algorithm == "sha256":
        return sha256()
    if algorithm == "sha384":
        return sha384()
    if algorithm == "sha512":
        return sha512()
    if algorithm == "sha512_224":
        return new("sha512_224")
    if algorithm == "sha512_256":
        return new("sha512_256")
    if algorithm == "sha3_224":
        return sha3_224()
    if algorithm == "sha3_256":
        return sha3_256()
    if algorithm == "sha3_384":
        return sha3_384()
    if algorithm == "sha3_512":
        return sha3_512()
    if algorithm == "shake_128":
        return shake_128()
    if algorithm == "shake_256":
        return shake_256()
    if algorithm == "blake2b":
        return blake2b()
    if algorithm == "blake2s":
        return blake2s()
    raise Error("benchmark: unknown algorithm " + algorithm)


def _blake2b_options(config_id: Int) -> Blake2bOptions:
    var options = Blake2bOptions()
    if config_id == 1:
        var key = _pattern_bytes(32)
        options.set_key(Span(key))
    elif config_id == 2:
        options.digest_size = 20
    elif config_id == 3:
        var salt = _pattern_bytes(8)
        var person = _pattern_bytes(8)
        options.set_salt(Span(salt))
        options.set_person(Span(person))
    elif config_id == 4:
        options.fanout = 2
        options.depth = 3
        options.leaf_size = 100
        options.node_offset = 5
        options.node_depth = 1
        options.inner_size = 16
        options.last_node = True
    return options^


def _blake2s_options(config_id: Int) -> Blake2sOptions:
    var options = Blake2sOptions()
    if config_id == 1:
        var key = _pattern_bytes(32)
        options.set_key(Span(key))
    elif config_id == 2:
        options.digest_size = 20
    elif config_id == 3:
        var salt = _pattern_bytes(8)
        var person = _pattern_bytes(8)
        options.set_salt(Span(salt))
        options.set_person(Span(person))
    elif config_id == 4:
        options.fanout = 2
        options.depth = 3
        options.leaf_size = 100
        options.node_offset = 5
        options.node_depth = 1
        options.inner_size = 16
        options.last_node = True
    return options^


def _construct_hash(
    workload: Workload,
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Hash:
    if (
        workload.category == CAT_BLAKE2_CONFIG
        or workload.category == CAT_BLAKE2_INCREMENTAL
    ):
        if workload.algorithm == "blake2b":
            if workload.config_id == 0:
                return blake2b()
            return blake2b(b_options)
        if workload.algorithm == "blake2s":
            if workload.config_id == 0:
                return blake2s()
            return blake2s(s_options)
        raise Error("benchmark: invalid BLAKE2 algorithm")
    return _make_hash(workload.algorithm)


def _digest_hash(h: Hash, workload: Workload) raises -> List[UInt8]:
    if _is_shake(workload.algorithm):
        return h.digest(workload.output_length)
    return h.digest()


def _update_chunks(mut h: Hash, input: Span[UInt8, _], chunk_size: Int):
    if chunk_size <= 0:
        h.update(input)
        return
    var offset = 0
    var total = len(input)
    while offset < total:
        var end = offset + chunk_size
        if end > total:
            end = total
        h.update(input[offset:end])
        offset = end


def _execute_digest_workload(
    workload: Workload,
    input: Span[UInt8, _],
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> List[UInt8]:
    var h = _construct_hash(workload, b_options, s_options)
    if (
        workload.category == CAT_INCREMENTAL
        or workload.category == CAT_BLAKE2_INCREMENTAL
    ):
        _update_chunks(h, input, workload.chunk_size)
    else:
        h.update(input)
    return _digest_hash(h, workload)


def _digest_checksum(digest: Span[UInt8, _]) -> Int:
    var total = len(digest)
    if len(digest) > 0:
        total += Int(digest[0]) + Int(digest[len(digest) - 1])
    return total


def _prepare_base(
    workload: Workload,
    input: Span[UInt8, _],
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Hash:
    var h = _construct_hash(workload, b_options, s_options)
    h.update(input)
    return h^


def _measure_digest_workload(
    workload: Workload,
    input: Span[UInt8, _],
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    var out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var digest = _execute_digest_workload(
                workload, input, b_options, s_options
            )
            out_len = len(digest)
            checksum += _digest_checksum(Span(digest))
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var digest = _execute_digest_workload(
                workload, input, b_options, s_options
            )
            out_len = len(digest)
            acc += _digest_checksum(Span(digest))
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var digest = _execute_digest_workload(
            workload, input, b_options, s_options
        )
        var stop = perf_counter_ns()
        out_len = len(digest)
        checksum += _digest_checksum(Span(digest))
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=out_len,
    )


def _measure_e2e(
    workload: Workload,
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    var out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var input = _pattern_bytes(workload.input_size)
            var h = _construct_hash(workload, b_options, s_options)
            h.update(Span(input))
            var digest = _digest_hash(h, workload)
            out_len = len(digest)
            checksum += _digest_checksum(Span(digest))
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var input = _pattern_bytes(workload.input_size)
            var h = _construct_hash(workload, b_options, s_options)
            h.update(Span(input))
            var digest = _digest_hash(h, workload)
            out_len = len(digest)
            acc += _digest_checksum(Span(digest))
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var input = _pattern_bytes(workload.input_size)
        var h = _construct_hash(workload, b_options, s_options)
        h.update(Span(input))
        var digest = _digest_hash(h, workload)
        var stop = perf_counter_ns()
        out_len = len(digest)
        checksum += _digest_checksum(Span(digest))
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=out_len,
    )


def _measure_repeated_digest(
    workload: Workload,
    input: Span[UInt8, _],
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Measurement:
    var base = _prepare_base(workload, input, b_options, s_options)
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    var out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var digest = _digest_hash(base, workload)
            out_len = len(digest)
            checksum += _digest_checksum(Span(digest))
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var digest = _digest_hash(base, workload)
            out_len = len(digest)
            acc += _digest_checksum(Span(digest))
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var digest = _digest_hash(base, workload)
        var stop = perf_counter_ns()
        out_len = len(digest)
        checksum += _digest_checksum(Span(digest))
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=out_len,
    )


def _measure_construct_empty(
    workload: Workload,
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Measurement:
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var h = _construct_hash(workload, b_options, s_options)
            checksum += h.digest_size + h.block_size + h.name.byte_length()
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var h = _construct_hash(workload, b_options, s_options)
            acc += h.digest_size + h.block_size + h.name.byte_length()
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var h = _construct_hash(workload, b_options, s_options)
        var stop = perf_counter_ns()
        checksum += h.digest_size + h.block_size + h.name.byte_length()
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=0,
    )


def _measure_copy(
    workload: Workload,
    input: Span[UInt8, _],
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> Measurement:
    var base = _prepare_base(workload, input, b_options, s_options)
    var samples = List[Int](capacity=workload.samples)
    var latencies = List[Int](capacity=workload.latency_samples)
    var checksum = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            var copy = base.copy()
            checksum += copy.digest_size + copy.block_size + copy.name.byte_length()
    for _ in range(workload.samples):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            var copy = base.copy()
            acc += copy.digest_size + copy.block_size + copy.name.byte_length()
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        var start = perf_counter_ns()
        var copy = base.copy()
        var stop = perf_counter_ns()
        checksum += copy.digest_size + copy.block_size + copy.name.byte_length()
        latencies.append(stop - start)
    return Measurement(
        samples=samples^,
        latencies=latencies^,
        checksum=checksum,
        out_len=0,
    )


def _emit_timing(workload: Workload, measurement: Measurement):
    var line = (
        "WORKLOAD "
        + workload.id
        + " "
        + String(measurement.out_len)
        + " "
        + String(measurement.checksum)
        + " "
        + String(len(measurement.samples))
    )
    for sample in measurement.samples:
        line = line + " " + String(sample)
    line = line + " " + String(len(measurement.latencies))
    for latency in measurement.latencies:
        line = line + " " + String(latency)
    print(line)


def _append_u32(mut out: List[UInt8], value: UInt32):
    out.append(UInt8((value >> 24) & 0xFF))
    out.append(UInt8((value >> 16) & 0xFF))
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))


def _write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]) raises:
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 65536
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def _write_validation_frame(
    mut fd: RawFileDescriptor,
    identifier: String,
    result: List[UInt8],
) raises:
    var header = List[UInt8](capacity=8 + identifier.byte_length())
    _append_u32(header, UInt32(identifier.byte_length()))
    for byte in identifier.as_bytes():
        header.append(byte)
    _append_u32(header, UInt32(len(result)))
    _write_all(fd, Span(header))
    _write_all(fd, Span(result))


def _validation_digest(
    workload: Workload,
    b_options: Blake2bOptions,
    s_options: Blake2sOptions,
) raises -> List[UInt8]:
    if workload.category == CAT_CONSTRUCT_EMPTY:
        var h = _construct_hash(workload, b_options, s_options)
        return _digest_hash(h, workload)
    var input = _pattern_bytes(workload.input_size)
    if workload.category == CAT_COPY:
        var base = _prepare_base(workload, Span(input), b_options, s_options)
        var copy = base.copy()
        return _digest_hash(copy, workload)
    if workload.category == CAT_REPEATED_DIGEST:
        var base = _prepare_base(workload, Span(input), b_options, s_options)
        return _digest_hash(base, workload)
    return _execute_digest_workload(workload, Span(input), b_options, s_options)


def _needs_prepared_input(workload: Workload) -> Bool:
    if workload.category == CAT_CONSTRUCT_EMPTY:
        return False
    if workload.category == CAT_ONE_SHOT_E2E:
        return False
    return True


def main() raises:
    var args = argv()
    var validate_only = len(args) == 2 and String(args[1]) == "--validate"
    if len(args) > 2 or (len(args) == 2 and not validate_only):
        raise Error("usage: benchmark_hashlib [--validate] < workloads.bin")

    var data = _read_all_stdin()
    var workloads = _parse_dataset(Span(data))

    if validate_only:
        var fd = RawFileDescriptor(1)
        var header = List[UInt8](capacity=12)
        header.append(VALIDATION_MAGIC_0)
        header.append(VALIDATION_MAGIC_1)
        header.append(VALIDATION_MAGIC_2)
        header.append(VALIDATION_MAGIC_3)
        header.append(VALIDATION_MAGIC_4)
        header.append(VALIDATION_MAGIC_5)
        header.append(VALIDATION_MAGIC_6)
        header.append(VALIDATION_MAGIC_7)
        _append_u32(header, UInt32(len(workloads)))
        _write_all(fd, Span(header))
        for workload in workloads:
            var b_options = _blake2b_options(workload.config_id)
            var s_options = _blake2s_options(workload.config_id)
            var digest = _validation_digest(workload, b_options, s_options)
            _write_validation_frame(fd, workload.id, digest)
        return

    print("IMPL mojo")
    print("VERSION 1.2.0")
    var cached_size = -1
    var cached_input = List[UInt8]()
    for workload in workloads:
        var b_options = _blake2b_options(workload.config_id)
        var s_options = _blake2s_options(workload.config_id)
        var measurement: Measurement
        if workload.category == CAT_CONSTRUCT_EMPTY:
            measurement = _measure_construct_empty(workload, b_options, s_options)
        elif workload.category == CAT_ONE_SHOT_E2E:
            measurement = _measure_e2e(workload, b_options, s_options)
        else:
            if _needs_prepared_input(workload):
                if workload.input_size != cached_size:
                    cached_input = _pattern_bytes(workload.input_size)
                    cached_size = workload.input_size
            if workload.category == CAT_REPEATED_DIGEST:
                measurement = _measure_repeated_digest(
                    workload, Span(cached_input), b_options, s_options
                )
            elif workload.category == CAT_COPY:
                measurement = _measure_copy(
                    workload, Span(cached_input), b_options, s_options
                )
            else:
                measurement = _measure_digest_workload(
                    workload, Span(cached_input), b_options, s_options
                )
        _emit_timing(workload, measurement)
    print("END")
