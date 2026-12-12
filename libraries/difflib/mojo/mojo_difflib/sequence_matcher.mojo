"""Native implementation of CPython's SequenceMatcher-style algorithm."""

from std.collections import List

from mojo_difflib.model import Match, Opcode


def no_junk[T: Equatable & ImplicitlyCopyable & Deinitable](value: T) -> Bool:
    """A predicate that treats no sequence element as junk."""
    return False


def _max(lhs: Int, rhs: Int) -> Int:
    return lhs if lhs > rhs else rhs


def _min(lhs: Int, rhs: Int) -> Int:
    return lhs if lhs < rhs else rhs


def _contains[T: Equatable](values: List[T], target: T) -> Bool:
    for value in values:
        if value == target:
            return True
    return False


def _sort_blocks(mut blocks: List[Match]):
    """Sort matching blocks by CPython's ``(a, b, size)`` tuple order."""
    for index in range(1, len(blocks)):
        var current = blocks[index]
        var position = index
        while position > 0:
            var previous = blocks[position - 1]
            var ordered = False
            if previous.a < current.a:
                ordered = True
            elif previous.a == current.a:
                if previous.b < current.b:
                    ordered = True
                elif previous.b == current.b:
                    ordered = previous.size <= current.size
            if ordered:
                break
            blocks[position] = previous
            position -= 1
        blocks[position] = current


struct _PositionIndex[T: Equatable & ImplicitlyCopyable & Deinitable]:
    """Insertion-ordered key/positions storage with linear key lookup.

    Mojo 1.2.0's ``Dict`` consumes a lookup key without requiring the key
    type to be destroyable, which prevents a generic dictionary-keyed
    matcher from passing the ownership checker. This small native index keeps
    the matcher generic without a hashability requirement.
    """

    var keys: List[Self.T]
    var positions: List[List[Int]]

    def __init__(out self):
        self.keys = List[Self.T]()
        self.positions = List[List[Int]]()

    def slot(ref self, value: Self.T) -> Int:
        for index in range(len(self.keys)):
            if self.keys[index] == value:
                return index
        return -1

    def add(mut self, value: Self.T, position: Int):
        var found = self.slot(value)
        if found >= 0:
            self.positions[found].append(position)
            return
        self.keys.append(value.copy())
        var slots = List[Int]()
        slots.append(position)
        self.positions.append(slots^)


struct _CountIndex[T: Equatable & ImplicitlyCopyable & Deinitable]:
    """Insertion-ordered value counts with linear key lookup."""

    var keys: List[Self.T]
    var counts: List[Int]

    def __init__(out self):
        self.keys = List[Self.T]()
        self.counts = List[Int]()

    def slot(ref self, value: Self.T) -> Int:
        for index in range(len(self.keys)):
            if self.keys[index] == value:
                return index
        return -1

    def contains(ref self, value: Self.T) -> Bool:
        return self.slot(value) >= 0

    def count(ref self, value: Self.T) -> Int:
        var found = self.slot(value)
        if found < 0:
            return 0
        return self.counts[found]

    def set_value(mut self, value: Self.T, count: Int):
        var found = self.slot(value)
        if found >= 0:
            self.counts[found] = count
        else:
            self.keys.append(value.copy())
            self.counts.append(count)

    def bump(mut self, value: Self.T):
        var found = self.slot(value)
        if found >= 0:
            self.counts[found] += 1
        else:
            self.keys.append(value.copy())
            self.counts.append(1)


struct SequenceMatcher[
    T: Equatable & ImplicitlyCopyable & Deinitable,
    F: def(T) -> Bool,
]:
    """Compare owned homogeneous sequences using CPython's matching-block algorithm.

    Pass a runtime ``isjunk`` predicate first; use ``no_junk[T]`` when no
    elements should be filtered. Inputs are copied into matcher-owned storage.
    """

    var a: List[Self.T]
    var b: List[Self.T]
    var isjunk: Self.F
    var autojunk: Bool
    var b2j: _PositionIndex[Self.T]
    var fullbcount: _CountIndex[Self.T]
    var bjunk: List[Self.T]
    var bpopular: List[Self.T]
    var matching_blocks: List[Match]
    var matching_blocks_ready: Bool
    var opcodes: List[Opcode]
    var opcodes_ready: Bool

    def __init__(
        out self,
        var isjunk: Self.F,
        a: List[Self.T],
        b: List[Self.T],
        autojunk: Bool = True,
    ) raises:
        self.a = a.copy()
        self.b = b.copy()
        self.isjunk = isjunk^
        self.autojunk = autojunk
        self.b2j = _PositionIndex[Self.T]()
        self.fullbcount = _CountIndex[Self.T]()
        self.bjunk = List[Self.T]()
        self.bpopular = List[Self.T]()
        self.matching_blocks = List[Match]()
        self.matching_blocks_ready = False
        self.opcodes = List[Opcode]()
        self.opcodes_ready = False
        self._rebuild_b_index()

    def set_seq1(mut self, sequence: List[Self.T]):
        """Replace the first sequence and invalidate match-derived caches."""
        self.a = sequence.copy()
        self._invalidate_matches()

    def set_seq2(mut self, sequence: List[Self.T]) raises:
        """Replace the indexed sequence, rebuild its index, and clear caches."""
        self.b = sequence.copy()
        self._rebuild_b_index()
        self._invalidate_matches()

    def set_seqs(mut self, a: List[Self.T], b: List[Self.T]) raises:
        """Replace both inputs."""
        self.a = a.copy()
        self.b = b.copy()
        self._rebuild_b_index()
        self._invalidate_matches()

    def _invalidate_matches(mut self):
        self.matching_blocks = List[Match]()
        self.matching_blocks_ready = False
        self.opcodes = List[Opcode]()
        self.opcodes_ready = False

    def _rebuild_b_index(mut self) raises:
        self.b2j = _PositionIndex[Self.T]()
        self.fullbcount = _CountIndex[Self.T]()
        self.bjunk = List[Self.T]()
        self.bpopular = List[Self.T]()

        for value in self.b:
            self.fullbcount.bump(value)

        for key in self.fullbcount.keys:
            if self.isjunk(key):
                self.bjunk.append(key.copy())

        if self.autojunk and len(self.b) >= 200:
            var popular_limit = len(self.b) // 100 + 1
            for index in range(len(self.fullbcount.keys)):
                if (
                    self.fullbcount.counts[index] > popular_limit
                    and not _contains(self.bjunk, self.fullbcount.keys[index])
                ):
                    self.bpopular.append(self.fullbcount.keys[index].copy())

        for index in range(len(self.b)):
            var value = self.b[index]
            if _contains(self.bjunk, value) or _contains(self.bpopular, value):
                continue
            self.b2j.add(value, index)

    def find_longest_match(
        self,
        alo: Int = 0,
        ahi: Int = -1,
        blo: Int = 0,
        bhi: Int = -1,
    ) raises -> Match:
        """Return the longest match in half-open ranges with CPython tie-breaking.

        ``-1`` for ``ahi`` or ``bhi`` means the corresponding sequence end.
        """
        var end_a = ahi
        var end_b = bhi
        if end_a == -1:
            end_a = len(self.a)
        if end_b == -1:
            end_b = len(self.b)
        if alo < 0 or blo < 0 or end_a < alo or end_b < blo:
            raise Error("match bounds must be non-negative and ordered")
        if end_a > len(self.a) or end_b > len(self.b):
            raise Error("match bounds exceed sequence length")

        var best_i = alo
        var best_j = blo
        var best_size = 0
        var j2len = _CountIndex[Int]()
        for i in range(alo, end_a):
            var new_j2len = _CountIndex[Int]()
            var value = self.a[i]
            var slot = self.b2j.slot(value)
            if slot >= 0:
                for j in self.b2j.positions[slot]:
                    if j < blo:
                        continue
                    if j >= end_b:
                        break
                    var previous_size = 0
                    if j > 0:
                        previous_size = j2len.count(j - 1)
                    var size = previous_size + 1
                    new_j2len.set_value(j, size)
                    if size > best_size:
                        best_i = i - size + 1
                        best_j = j - size + 1
                        best_size = size
            j2len = new_j2len^

        while (
            best_i > alo
            and best_j > blo
            and not self._is_junk(self.b[best_j - 1])
            and self.a[best_i - 1] == self.b[best_j - 1]
        ):
            best_i -= 1
            best_j -= 1
            best_size += 1
        while (
            best_i + best_size < end_a
            and best_j + best_size < end_b
            and not self._is_junk(self.b[best_j + best_size])
            and self.a[best_i + best_size] == self.b[best_j + best_size]
        ):
            best_size += 1

        while (
            best_i > alo
            and best_j > blo
            and self._is_junk(self.b[best_j - 1])
            and self.a[best_i - 1] == self.b[best_j - 1]
        ):
            best_i -= 1
            best_j -= 1
            best_size += 1
        while (
            best_i + best_size < end_a
            and best_j + best_size < end_b
            and self._is_junk(self.b[best_j + best_size])
            and self.a[best_i + best_size] == self.b[best_j + best_size]
        ):
            best_size += 1

        return Match(best_i, best_j, best_size)

    def _is_junk(self, value: Self.T) -> Bool:
        return _contains(self.bjunk, value)

    def get_matching_blocks(mut self) raises -> List[Match]:
        """Return sorted, merged matching blocks and the mandatory end sentinel."""
        if self.matching_blocks_ready:
            return self.matching_blocks.copy()

        var pending = List[Tuple[Int, Int, Int, Int]]()
        pending.append((0, len(self.a), 0, len(self.b)))
        var found = List[Match]()
        while len(pending) > 0:
            var region = pending.pop()
            var alo = region[0]
            var ahi = region[1]
            var blo = region[2]
            var bhi = region[3]
            var block = self.find_longest_match(alo, ahi, blo, bhi)
            if block.size > 0:
                found.append(block)
                if block.a + block.size < ahi and block.b + block.size < bhi:
                    pending.append((block.a + block.size, ahi, block.b + block.size, bhi))
                if alo < block.a and blo < block.b:
                    pending.append((alo, block.a, blo, block.b))

        var merged = List[Match]()
        _sort_blocks(found)
        var start_a = 0
        var start_b = 0
        var run = 0
        for block in found:
            if start_a + run == block.a and start_b + run == block.b:
                run += block.size
            else:
                if run > 0:
                    merged.append(Match(start_a, start_b, run))
                start_a = block.a
                start_b = block.b
                run = block.size
        if run > 0:
            merged.append(Match(start_a, start_b, run))
        merged.append(Match(len(self.a), len(self.b), 0))
        self.matching_blocks = merged^
        self.matching_blocks_ready = True
        return self.matching_blocks.copy()

    def get_opcodes(mut self) raises -> List[Opcode]:
        """Return operations that transform the first sequence into the second."""
        if self.opcodes_ready:
            return self.opcodes.copy()

        var result = List[Opcode]()
        var i = 0
        var j = 0
        for block in self.get_matching_blocks():
            var tag = ""
            if i < block.a and j < block.b:
                tag = "replace"
            elif i < block.a:
                tag = "delete"
            elif j < block.b:
                tag = "insert"
            if tag != "":
                result.append(Opcode(tag, i, block.a, j, block.b))
            i = block.a + block.size
            j = block.b + block.size
            if block.size > 0:
                result.append(Opcode("equal", block.a, i, block.b, j))

        self.opcodes = result^
        self.opcodes_ready = True
        return self.opcodes.copy()

    def get_grouped_opcodes(mut self, n: Int = 3) raises -> List[List[Opcode]]:
        """Return eager opcode groups with at most ``n`` equal items of context."""
        if n < 0:
            raise Error("context size must be non-negative")
        # Any context request above the total input length means "unlimited".
        # Clamping avoids overflowing the doubled-context and offset arithmetic
        # below while preserving CPython's output for every reachable request.
        var context_size = n
        var limit = len(self.a) + len(self.b)
        if context_size > limit:
            context_size = limit
        var codes = self.get_opcodes()
        if len(codes) == 0:
            codes.append(Opcode("equal", 0, 1, 0, 1))

        if codes[0].tag == "equal":
            var first = codes[0]
            codes[0] = Opcode(
                "equal",
                _max(first.i1, first.i2 - context_size),
                first.i2,
                _max(first.j1, first.j2 - context_size),
                first.j2,
            )
        if codes[len(codes) - 1].tag == "equal":
            var last = codes[len(codes) - 1]
            codes[len(codes) - 1] = Opcode(
                "equal",
                last.i1,
                _min(last.i2, last.i1 + context_size),
                last.j1,
                _min(last.j2, last.j1 + context_size),
            )

        var groups = List[List[Opcode]]()
        var group = List[Opcode]()
        var context = context_size + context_size
        for code in codes:
            var current = code
            if current.tag == "equal" and current.i2 - current.i1 > context:
                group.append(
                    Opcode(
                        "equal",
                        current.i1,
                        _min(current.i2, current.i1 + context_size),
                        current.j1,
                        _min(current.j2, current.j1 + context_size),
                    )
                )
                groups.append(group^)
                group = List[Opcode]()
                current = Opcode(
                    "equal",
                    _max(current.i1, current.i2 - context_size),
                    current.i2,
                    _max(current.j1, current.j2 - context_size),
                    current.j2,
                )
            group.append(current)
        if len(group) > 0 and not (len(group) == 1 and group[0].tag == "equal"):
            groups.append(group^)
        return groups^

    def ratio(mut self) raises -> Float64:
        """Return CPython's order-sensitive ``2*M/(len(a)+len(b))`` score."""
        var matched = 0
        for block in self.get_matching_blocks():
            matched += block.size
        var total = len(self.a) + len(self.b)
        if total == 0:
            return 1.0
        return Float64(2 * matched) / Float64(total)

    def quick_ratio(self) -> Float64:
        """Return the multiset-overlap upper bound on ``ratio()``."""
        var available = _CountIndex[Self.T]()
        var matched = 0
        for value in self.a:
            var count = self.fullbcount.count(value)
            if available.contains(value):
                count = available.count(value)
            available.set_value(value, count - 1)
            if count > 0:
                matched += 1
        var total = len(self.a) + len(self.b)
        if total == 0:
            return 1.0
        return Float64(2 * matched) / Float64(total)

    def real_quick_ratio(self) -> Float64:
        """Return the length-only upper bound on ``ratio()``."""
        var total = len(self.a) + len(self.b)
        if total == 0:
            return 1.0
        return Float64(2 * _min(len(self.a), len(self.b))) / Float64(total)
