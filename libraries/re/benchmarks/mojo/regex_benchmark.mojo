"""Native Mojo validation/timing driver for the regex benchmark dataset.

Usage:

    regex_benchmark [--validate] < dataset.bin

Timing mode prints one ``WORKLOAD id checksum sample_count samples...`` line
per workload (nanoseconds). Validation mode writes a canonical binary result
stream to stdout for exact comparison with the CPython 3.12.3 driver. Dataset
loading and input preparation happen outside timed regions; compile workloads
time cold compilation, while matching workloads use a precompiled Pattern.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.sys import argv
from std.time import perf_counter_ns

from mojo_re import (
    Match,
    Pattern,
    compile,
    escape,
)

comptime OP_PREPARE_ONLY: UInt8 = 0
comptime OP_COMPILE: UInt8 = 1
comptime OP_SEARCH: UInt8 = 2
comptime OP_MATCH: UInt8 = 3
comptime OP_FULLMATCH: UInt8 = 4
comptime OP_FINDALL: UInt8 = 5
comptime OP_FINDITER: UInt8 = 6
comptime OP_SPLIT: UInt8 = 7
comptime OP_SUB: UInt8 = 8
comptime OP_SUBN: UInt8 = 9
comptime OP_ESCAPE: UInt8 = 10
comptime OP_COMPILE_SEARCH: UInt8 = 11


@fieldwise_init
struct Workload(Movable):
    var id: String
    var op: Int
    var flags: Int
    var pattern: String
    var payload_index: Int
    var arg1: Int
    var arg2: Int
    var repl: String
    var reps: Int
    var warmups: Int
    var samples: Int


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var checksum: Int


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


def _read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("dataset: truncated i64")
    var bits: UInt64 = 0
    for _ in range(8):
        bits = (bits << 8) | UInt64(view[offset])
        offset += 1
    return Int(Int64(from_bits=bits))


def _read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(_read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("dataset: truncated string")
    var text = String(from_utf8=view[offset : offset + size])
    offset += size
    return text^


def _read_workload(view: Span[UInt8, _], mut offset: Int) raises -> Workload:
    var identifier = _read_string(view, offset)
    var op = Int(_read_u8(view, offset))
    var flags = _read_i64(view, offset)
    var pattern = _read_string(view, offset)
    var payload_index = _read_i64(view, offset)
    var arg1 = _read_i64(view, offset)
    var arg2 = _read_i64(view, offset)
    var repl = _read_string(view, offset)
    var reps = _read_i64(view, offset)
    var warmups = _read_i64(view, offset)
    var samples = _read_i64(view, offset)
    return Workload(
        id=identifier^,
        op=op,
        flags=flags,
        pattern=pattern^,
        payload_index=payload_index,
        arg1=arg1,
        arg2=arg2,
        repl=repl^,
        reps=reps,
        warmups=warmups,
        samples=samples,
    )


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


def _write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]) raises:
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 65536
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def _append_i64(mut out: List[UInt8], value: Int):
    var bits = UInt64(value)
    var shift: UInt64 = 56
    for _ in range(8):
        out.append(UInt8((bits >> shift) & UInt64(0xFF)))
        shift -= 8


def _append_string(mut out: List[UInt8], text: String):
    _append_i64(out, text.byte_length())
    for byte in text.as_bytes():
        out.append(byte)


def _append_opt_string(mut out: List[UInt8], value: Optional[String]):
    if value.__bool__():
        _append_i64(out, 1)
        _append_string(out, value.value())
    else:
        _append_i64(out, 0)


def _append_match_record(mut out: List[UInt8], m: Match) raises:
    var sp = m.span(0)
    _append_i64(out, sp[0])
    _append_i64(out, sp[1])
    _append_opt_string(out, m.group(0))
    var groups = m.groups()
    _append_i64(out, len(groups))
    for value in groups:
        _append_opt_string(out, value)
    var d = m.groupdict()
    var named_count = 0
    for g in range(1, len(m.names)):
        if m.names[g].byte_length() > 0:
            named_count += 1
    _append_i64(out, named_count)
    for g in range(1, len(m.names)):
        var name = m.names[g]
        if name.byte_length() == 0:
            continue
        _append_string(out, name)
        _append_opt_string(out, d[name])
    _append_i64(out, m.lastindex)
    _append_opt_string(out, m.lastgroup)
    _append_i64(out, m.pos)
    _append_i64(out, m.endpos)
    var regs = m.regs()
    _append_i64(out, len(regs))
    for reg in regs:
        _append_i64(out, reg[0])
        _append_i64(out, reg[1])


def _append_match_optional(mut out: List[UInt8], value: Optional[Match]) raises:
    if value.__bool__():
        _append_i64(out, 1)
        _append_match_record(out, value.value())
    else:
        _append_i64(out, 0)


def _append_pattern_info(mut out: List[UInt8], p: Pattern) raises:
    _append_string(out, p.pattern)
    _append_i64(out, p.flags)
    _append_i64(out, p.groups)
    var named_count = 0
    for g in range(1, len(p._names)):
        if p._names[g].byte_length() > 0:
            named_count += 1
    _append_i64(out, named_count)
    for g in range(1, len(p._names)):
        var name = p._names[g]
        if name.byte_length() == 0:
            continue
        _append_string(out, name)
        _append_i64(out, p.groupindex[name])


def _eval_workload(
    workload: Workload, payload: Span[UInt8, _]
) raises -> List[UInt8]:
    var out = List[UInt8]()
    if workload.op == Int(OP_PREPARE_ONLY):
        return out^
    if workload.op == Int(OP_COMPILE):
        var compiled = compile(workload.pattern, workload.flags)
        _append_pattern_info(out, compiled)
        return out^
    if workload.op == Int(OP_ESCAPE):
        _append_string(out, escape(workload.pattern))
        return out^
    if workload.op == Int(OP_COMPILE_SEARCH):
        var compiled = compile(workload.pattern, workload.flags)
        var text = String(from_utf8=payload)
        _append_match_optional(out, compiled.search(text))
        return out^
    var text = String(from_utf8=payload)
    var compiled = compile(workload.pattern, workload.flags)
    if (
        workload.op == Int(OP_SEARCH)
        or workload.op == Int(OP_MATCH)
        or workload.op == Int(OP_FULLMATCH)
    ):
        if workload.op == Int(OP_SEARCH):
            _append_match_optional(
                out, compiled.search(text, workload.arg1, workload.arg2)
            )
        elif workload.op == Int(OP_MATCH):
            _append_match_optional(
                out, compiled.match(text, workload.arg1, workload.arg2)
            )
        else:
            _append_match_optional(
                out, compiled.fullmatch(text, workload.arg1, workload.arg2)
            )
        return out^
    if workload.op == Int(OP_FINDALL):
        var rows = compiled.findall(text, workload.arg1, workload.arg2)
        _append_i64(out, len(rows))
        for row in rows:
            _append_i64(out, len(row))
            for value in row:
                _append_string(out, value)
        return out^
    if workload.op == Int(OP_FINDITER):
        var matches = compiled.finditer(text, workload.arg1, workload.arg2)
        _append_i64(out, len(matches))
        for i in range(len(matches)):
            _append_i64(out, 1)
            _append_match_record(out, matches[i])
        return out^
    if workload.op == Int(OP_SPLIT):
        var parts = compiled.split(text, workload.arg1)
        _append_i64(out, len(parts))
        for part in parts:
            _append_opt_string(out, part)
        return out^
    if workload.op == Int(OP_SUB):
        _append_string(out, compiled.sub(workload.repl, text, workload.arg1))
        return out^
    if workload.op == Int(OP_SUBN):
        var result = compiled.subn(workload.repl, text, workload.arg1)
        _append_string(out, result[0])
        _append_i64(out, result[1])
        return out^
    raise Error("benchmark: unknown operation " + String(workload.op))


def _match_guard(value: Optional[Match]) raises -> Int:
    if not value.__bool__():
        return 0
    var sp = value.value().span(0)
    return (
        1
        + (sp[1] - sp[0]) * 1000003
        + (value.value().lastindex + 1)
    )


def _measure(
    workload: Workload, payload: Span[UInt8, _]
) raises -> Measurement:
    var samples = List[Int]()
    var checksum = 0
    if workload.op == Int(OP_PREPARE_ONLY):
        if workload.payload_index >= 0:
            var prepared = String(from_utf8=payload)
            checksum += prepared.byte_length()
        samples.append(0)
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_COMPILE):
        if workload.reps != 1:
            raise Error("benchmark: compile workloads require reps=1")
        var pattern_bytes = workload.pattern.byte_length()
        for _ in range(workload.warmups):
            var compiled = compile(workload.pattern, workload.flags)
            checksum += compiled.groups * 1000003 + pattern_bytes
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var compiled = compile(workload.pattern, workload.flags)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += compiled.groups * 1000003 + pattern_bytes
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_ESCAPE):
        var text = workload.pattern
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += escape(text).byte_length()
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += escape(text).byte_length()
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    var text = String(from_utf8=payload)
    if workload.op == Int(OP_COMPILE_SEARCH):
        if workload.reps != 1:
            raise Error("benchmark: compile_search workloads require reps=1")
        for _ in range(workload.warmups):
            var compiled = compile(workload.pattern, workload.flags)
            checksum += _match_guard(compiled.search(text))
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var compiled = compile(workload.pattern, workload.flags)
            var matched = compiled.search(text)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += _match_guard(matched)
        return Measurement(samples=samples^, checksum=checksum)

    var compiled = compile(workload.pattern, workload.flags)
    if (
        workload.op == Int(OP_SEARCH)
        or workload.op == Int(OP_MATCH)
        or workload.op == Int(OP_FULLMATCH)
    ):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                if workload.op == Int(OP_SEARCH):
                    checksum += _match_guard(
                        compiled.search(text, workload.arg1, workload.arg2)
                    )
                elif workload.op == Int(OP_MATCH):
                    checksum += _match_guard(
                        compiled.match(text, workload.arg1, workload.arg2)
                    )
                else:
                    checksum += _match_guard(
                        compiled.fullmatch(text, workload.arg1, workload.arg2)
                    )
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                if workload.op == Int(OP_SEARCH):
                    acc += _match_guard(
                        compiled.search(text, workload.arg1, workload.arg2)
                    )
                elif workload.op == Int(OP_MATCH):
                    acc += _match_guard(
                        compiled.match(text, workload.arg1, workload.arg2)
                    )
                else:
                    acc += _match_guard(
                        compiled.fullmatch(text, workload.arg1, workload.arg2)
                    )
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_FINDALL):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += len(
                    compiled.findall(text, workload.arg1, workload.arg2)
                )
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += len(compiled.findall(text, workload.arg1, workload.arg2))
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_FINDITER):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += len(
                    compiled.finditer(text, workload.arg1, workload.arg2)
                )
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += len(compiled.finditer(text, workload.arg1, workload.arg2))
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_SPLIT):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += len(compiled.split(text, workload.arg1))
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += len(compiled.split(text, workload.arg1))
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_SUB):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += compiled.sub(
                    workload.repl, text, workload.arg1
                ).byte_length()
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += compiled.sub(
                    workload.repl, text, workload.arg1
                ).byte_length()
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    if workload.op == Int(OP_SUBN):
        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                var result = compiled.subn(workload.repl, text, workload.arg1)
                checksum += result[0].byte_length() * 1000003 + result[1]
        for _ in range(workload.samples):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                var result = compiled.subn(workload.repl, text, workload.arg1)
                acc += result[0].byte_length() * 1000003 + result[1]
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return Measurement(samples=samples^, checksum=checksum)

    raise Error("benchmark: unknown operation " + String(workload.op))


def main() raises:
    var args = argv()
    var validate_only = False
    if len(args) == 2 and String(args[1]) == "--validate":
        validate_only = True
    elif len(args) != 1:
        raise Error("usage: regex_benchmark [--validate] < dataset.bin")

    var data = _read_all_stdin()
    var view = Span(data)
    if len(view) < 12:
        raise Error("dataset: missing header")
    if (
        view[0] != 80
        or view[1] != 77
        or view[2] != 82
        or view[3] != 53
        or view[4] != 68
        or view[5] != 83
        or view[6] != 48
        or view[7] != 49
    ):
        raise Error("dataset: bad magic")

    var offset = 8
    var payload_count = Int(_read_u32(view, offset))
    if payload_count > len(view):
        raise Error("dataset: payload count exceeds dataset")
    var payload_offsets = List[Int](capacity=payload_count)
    var payload_lengths = List[Int](capacity=payload_count)
    for _ in range(payload_count):
        var size = Int(_read_u32(view, offset))
        if offset > len(view) or size > len(view) - offset:
            raise Error("dataset: truncated payload")
        payload_offsets.append(offset)
        payload_lengths.append(size)
        offset += size

    var workload_count = Int(_read_u32(view, offset))
    if workload_count > len(view):
        raise Error("dataset: workload count exceeds dataset")

    if validate_only:
        var fd = RawFileDescriptor(1)
        var out = List[UInt8]()
        out.append(80)
        out.append(77)
        out.append(82)
        out.append(53)
        out.append(86)
        out.append(65)
        out.append(76)
        out.append(49)
        _append_i64(out, workload_count)
        for _ in range(workload_count):
            var workload = _read_workload(view, offset)
            var payload = view[0:0]
            if workload.payload_index >= 0:
                if workload.payload_index >= payload_count:
                    raise Error("dataset: bad payload index")
                var pi = workload.payload_index
                payload = view[
                    payload_offsets[pi] : payload_offsets[pi] + payload_lengths[pi]
                ]
            var result = _eval_workload(workload, payload)
            _append_string(out, workload.id)
            _append_i64(out, len(result))
            for byte in result:
                out.append(byte)
        if offset != len(view):
            raise Error("dataset: trailing bytes")
        _write_all(fd, Span(out))
        return

    print("IMPL mojo")
    print("VERSION 1.2.0")
    for _ in range(workload_count):
        var workload = _read_workload(view, offset)
        var payload = view[0:0]
        if workload.payload_index >= 0:
            if workload.payload_index >= payload_count:
                raise Error("dataset: bad payload index")
            var pi = workload.payload_index
            payload = view[
                payload_offsets[pi] : payload_offsets[pi] + payload_lengths[pi]
            ]
        var measurement = _measure(workload, payload)
        var line = (
            "WORKLOAD "
            + workload.id
            + " "
            + String(measurement.checksum)
            + " "
            + String(len(measurement.samples))
        )
        for sample in measurement.samples:
            line = line + " " + String(sample)
        print(line)
    if offset != len(view):
        raise Error("dataset: trailing bytes")
    print("END")
