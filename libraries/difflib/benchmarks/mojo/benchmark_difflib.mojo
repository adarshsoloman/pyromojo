"""Native Mojo timing driver for the Difflib benchmark dataset.

The orchestrator pipes the shared binary dataset on stdin and captures one
``WORKLOAD`` line per workload on stdout. Warm-ups and samples use
``perf_counter_ns``; statistics are computed by the orchestrator so both
implementations use identical formulas.

The dataset framing/decoding helpers are shared with the differential test CLIs
to avoid a second, divergent wire format.
"""

from std.collections import List
from std.io import RawFileDescriptor
from std.time import perf_counter_ns

from difflib_cli_common import (
    decode_f64,
    decode_i64,
    decode_int_list,
    decode_string,
    decode_u32,
    read_exact,
    read_frame,
)
from mojo_difflib import (
    SequenceMatcher,
    context_diff,
    get_close_matches,
    no_junk,
    unified_diff,
)

comptime CAT_CONSTRUCT: Int = 1
comptime CAT_FIND: Int = 2
comptime CAT_BLOCKS: Int = 3
comptime CAT_OPCODES: Int = 4
comptime CAT_GROUPED: Int = 5
comptime CAT_RATIO: Int = 6
comptime CAT_QUICK: Int = 7
comptime CAT_REALQUICK: Int = 8
comptime CAT_CLOSE: Int = 9
comptime CAT_UNIFIED: Int = 10
comptime CAT_CONTEXT: Int = 11

comptime FLAG_USE_JUNK: Int = 1
comptime FLAG_AUTOJUNK: Int = 2
comptime FLAG_CRLF: Int = 4
comptime FLAG_LAST_NO_NEWLINE: Int = 8

comptime SC_COLD: Int = 0
comptime SC_REUSE: Int = 1
comptime SC_CACHED: Int = 2

comptime KIND_INT: Int = 0
comptime KIND_CHAR: Int = 1
comptime KIND_TEXT: Int = 2

comptime WARMUPS: Int = 5
comptime SAMPLES: Int = 7


@fieldwise_init
struct Workload(Movable):
    var id: String
    var category: Int
    var kind: Int
    var scenario: Int
    var flags: Int
    var n: Int
    var reps: Int
    var cutoff: Float64
    var junk: Int
    var a: List[Int]
    var b: List[Int]
    var a2: List[Int]
    var word: List[Int]
    var possibilities: List[List[Int]]
    var fromfile: String
    var tofile: String
    var fromfiledate: String
    var tofiledate: String
    var lineterm: String


@fieldwise_init
struct Measurement(Movable):
    var samples: List[Int]
    var checksum: Int


def _alphabet() -> List[String]:
    var values = List[String]()
    values.append("a")
    values.append("b")
    values.append("c")
    values.append(" ")
    values.append("é")
    values.append("🙂")
    return values^


def _to_char_list(tokens: List[Int], alphabet: List[String]) -> List[String]:
    var result = List[String](capacity=len(tokens))
    for token in tokens:
        result.append(alphabet[token])
    return result^


def _to_text_lines(
    tokens: List[Int], crlf: Bool, last_no_newline: Bool
) -> List[String]:
    var terminator = "\r\n" if crlf else "\n"
    var count = len(tokens)
    var lines = List[String](capacity=count)
    for index in range(count):
        var text = String(tokens[index])
        if not (last_no_newline and index == count - 1):
            text = text + terminator
        lines.append(text^)
    return lines^


def _tokens_to_string(tokens: List[Int], alphabet: List[String]) -> String:
    var result = String()
    for token in tokens:
        result = result + alphabet[token]
    return result^


def parse_workload(view: Span[UInt8, _]) raises -> Workload:
    var offset = 0
    var identifier = decode_string(view, offset)
    var category = Int(view[offset])
    var kind = Int(view[offset + 1])
    var scenario = Int(view[offset + 2])
    var flags = Int(view[offset + 3])
    offset += 4
    var n = Int(decode_i64(view, offset))
    var reps = Int(decode_i64(view, offset))
    var cutoff = decode_f64(view, offset)
    var junk = Int(decode_i64(view, offset))
    var a_count = Int(decode_u32(view, offset))
    var a = decode_int_list(view, offset, a_count)
    var b_count = Int(decode_u32(view, offset))
    var b = decode_int_list(view, offset, b_count)
    var a2_count = Int(decode_u32(view, offset))
    var a2 = decode_int_list(view, offset, a2_count)
    var word_count = Int(decode_u32(view, offset))
    var word = decode_int_list(view, offset, word_count)
    var possibility_count = Int(decode_u32(view, offset))
    var possibilities = List[List[Int]]()
    for _ in range(possibility_count):
        var candidate_count = Int(decode_u32(view, offset))
        possibilities.append(decode_int_list(view, offset, candidate_count))
    var fromfile = decode_string(view, offset)
    var tofile = decode_string(view, offset)
    var fromfiledate = decode_string(view, offset)
    var tofiledate = decode_string(view, offset)
    var lineterm = decode_string(view, offset)
    if offset != len(view):
        raise Error("malformed benchmark workload: trailing bytes")
    return Workload(
        id=identifier^,
        category=category,
        kind=kind,
        scenario=scenario,
        flags=flags,
        n=n,
        reps=reps,
        cutoff=cutoff,
        junk=junk,
        a=a^,
        b=b^,
        a2=a2^,
        word=word^,
        possibilities=possibilities^,
        fromfile=fromfile^,
        tofile=tofile^,
        fromfiledate=fromfiledate^,
        tofiledate=tofiledate^,
        lineterm=lineterm^,
    )


def op_on[
    T: Equatable & ImplicitlyCopyable & Deinitable,
    F: def(T) -> Bool,
](mut matcher: SequenceMatcher[T, F], category: Int, n: Int) raises -> Int:
    var acc = 0
    if category == CAT_FIND:
        var found = matcher.find_longest_match()
        acc += found.a + found.b + found.size
    elif category == CAT_BLOCKS:
        var blocks = matcher.get_matching_blocks()
        acc += len(blocks)
        if len(blocks) > 0:
            acc += blocks[len(blocks) - 1].size
    elif category == CAT_OPCODES:
        var codes = matcher.get_opcodes()
        acc += len(codes)
        if len(codes) > 0:
            acc += codes[len(codes) - 1].j2
    elif category == CAT_GROUPED:
        var groups = matcher.get_grouped_opcodes(n)
        acc += len(groups)
        if len(groups) > 0:
            acc += len(groups[0])
    elif category == CAT_RATIO:
        acc += Int(matcher.ratio() * 1000000.0)
    elif category == CAT_QUICK:
        acc += Int(matcher.quick_ratio() * 1000000.0)
    elif category == CAT_REALQUICK:
        acc += Int(matcher.real_quick_ratio() * 1000000.0)
    elif category == CAT_CONSTRUCT:
        acc += Int(matcher.real_quick_ratio() * 1000000.0)
    return acc


def bench_int(workload: Workload) raises -> Measurement:
    var autojunk = (workload.flags & FLAG_AUTOJUNK) != 0
    var samples = List[Int](capacity=SAMPLES)
    var checksum = 0
    if workload.scenario == SC_REUSE:
        var matcher = SequenceMatcher(no_junk[Int], workload.a, workload.b, autojunk)
        for _ in range(WARMUPS):
            for rep in range(workload.reps):
                if rep % 2 == 0:
                    matcher.set_seq1(workload.a2)
                else:
                    matcher.set_seq1(workload.a)
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for rep in range(workload.reps):
                if rep % 2 == 0:
                    matcher.set_seq1(workload.a2)
                else:
                    matcher.set_seq1(workload.a)
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    elif workload.scenario == SC_CACHED:
        var matcher = SequenceMatcher(no_junk[Int], workload.a, workload.b, autojunk)
        checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(WARMUPS):
            for _ in range(workload.reps):
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    else:
        for _ in range(WARMUPS):
            for _ in range(workload.reps):
                var matcher = SequenceMatcher(no_junk[Int], workload.a, workload.b, autojunk)
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                var matcher = SequenceMatcher(no_junk[Int], workload.a, workload.b, autojunk)
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    return Measurement(samples=samples^, checksum=checksum)


def bench_char(workload: Workload) raises -> Measurement:
    var alphabet = _alphabet()
    var a = _to_char_list(workload.a, alphabet)
    var b = _to_char_list(workload.b, alphabet)
    var a2 = _to_char_list(workload.a2, alphabet)
    var junk_value = alphabet[workload.junk]
    var autojunk = (workload.flags & FLAG_AUTOJUNK) != 0
    var samples = List[Int](capacity=SAMPLES)
    var checksum = 0
    if workload.scenario == SC_REUSE:
        var matcher = SequenceMatcher(
            lambda (value: String) -> Bool: value == junk_value, a, b, autojunk
        )
        for _ in range(WARMUPS):
            for rep in range(workload.reps):
                if rep % 2 == 0:
                    matcher.set_seq1(a2)
                else:
                    matcher.set_seq1(a)
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for rep in range(workload.reps):
                if rep % 2 == 0:
                    matcher.set_seq1(a2)
                else:
                    matcher.set_seq1(a)
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    elif workload.scenario == SC_CACHED:
        var matcher = SequenceMatcher(
            lambda (value: String) -> Bool: value == junk_value, a, b, autojunk
        )
        checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(WARMUPS):
            for _ in range(workload.reps):
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    else:
        for _ in range(WARMUPS):
            for _ in range(workload.reps):
                var matcher = SequenceMatcher(
                    lambda (value: String) -> Bool: value == junk_value, a, b, autojunk
                )
                checksum += op_on(matcher, workload.category, workload.n)
        for _ in range(SAMPLES):
            var start = perf_counter_ns()
            var acc = 0
            for _ in range(workload.reps):
                var matcher = SequenceMatcher(
                    lambda (value: String) -> Bool: value == junk_value, a, b, autojunk
                )
                acc += op_on(matcher, workload.category, workload.n)
            var stop = perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
    return Measurement(samples=samples^, checksum=checksum)


def bench_close(workload: Workload) raises -> Measurement:
    var alphabet = _alphabet()
    var word = _tokens_to_string(workload.word, alphabet)
    var candidates = List[String](capacity=len(workload.possibilities))
    for candidate in workload.possibilities:
        candidates.append(_tokens_to_string(candidate, alphabet))
    var samples = List[Int](capacity=SAMPLES)
    var checksum = 0
    for _ in range(WARMUPS):
        for _ in range(workload.reps):
            checksum += len(get_close_matches(word, candidates, workload.n, workload.cutoff))
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            acc += len(get_close_matches(word, candidates, workload.n, workload.cutoff))
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    return Measurement(samples=samples^, checksum=checksum)


def bench_text(workload: Workload) raises -> Measurement:
    var crlf = (workload.flags & FLAG_CRLF) != 0
    var last_no_newline = (workload.flags & FLAG_LAST_NO_NEWLINE) != 0
    var a = _to_text_lines(workload.a, crlf, last_no_newline)
    var b = _to_text_lines(workload.b, crlf, last_no_newline)
    var samples = List[Int](capacity=SAMPLES)
    var checksum = 0
    for _ in range(WARMUPS):
        for _ in range(workload.reps):
            if workload.category == CAT_UNIFIED:
                checksum += len(
                    unified_diff(
                        a,
                        b,
                        workload.fromfile,
                        workload.tofile,
                        workload.fromfiledate,
                        workload.tofiledate,
                        workload.n,
                        workload.lineterm,
                    )
                )
            else:
                checksum += len(
                    context_diff(
                        a,
                        b,
                        workload.fromfile,
                        workload.tofile,
                        workload.fromfiledate,
                        workload.tofiledate,
                        workload.n,
                        workload.lineterm,
                    )
                )
    for _ in range(SAMPLES):
        var start = perf_counter_ns()
        var acc = 0
        for _ in range(workload.reps):
            if workload.category == CAT_UNIFIED:
                acc += len(
                    unified_diff(
                        a,
                        b,
                        workload.fromfile,
                        workload.tofile,
                        workload.fromfiledate,
                        workload.tofiledate,
                        workload.n,
                        workload.lineterm,
                    )
                )
            else:
                acc += len(
                    context_diff(
                        a,
                        b,
                        workload.fromfile,
                        workload.tofile,
                        workload.fromfiledate,
                        workload.tofiledate,
                        workload.n,
                        workload.lineterm,
                    )
                )
        var stop = perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    return Measurement(samples=samples^, checksum=checksum)


def run_workload(workload: Workload) raises -> Measurement:
    if workload.category == CAT_CLOSE:
        return bench_close(workload)
    if workload.kind == KIND_TEXT:
        return bench_text(workload)
    if workload.kind == KIND_CHAR:
        return bench_char(workload)
    return bench_int(workload)


def emit(identifier: String, measurement: Measurement):
    var line = (
        "WORKLOAD "
        + identifier
        + " "
        + String(measurement.checksum)
        + " "
        + String(len(measurement.samples))
    )
    for sample in measurement.samples:
        line = line + " " + String(sample)
    print(line)


def main() raises:
    var stdin = RawFileDescriptor(0)
    var magic = List[UInt8](capacity=8)
    for _ in range(8):
        magic.append(0)
    if read_exact(stdin, magic) != 8:
        raise Error("malformed dataset: missing magic")
    if magic[0] != 80 or magic[1] != 77 or magic[2] != 68 or magic[3] != 70:
        raise Error("malformed dataset: bad magic")
    print("IMPL mojo")
    print("VERSION 1.2.0")
    while True:
        var body = List[UInt8]()
        if not read_frame(stdin, body):
            print("END")
            return
        var view = Span(body)
        var workload = parse_workload(view)
        var measurement = run_workload(workload)
        emit(workload.id, measurement)
