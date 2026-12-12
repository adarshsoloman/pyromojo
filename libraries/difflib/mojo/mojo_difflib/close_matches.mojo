"""String similarity ranking built on SequenceMatcher."""

from std.collections import List

from mojo_difflib.sequence_matcher import SequenceMatcher, no_junk


struct _ScoredMatch(Copyable, Movable, ImplicitlyCopyable):
    var name: String
    var score: Float64

    def __init__(out self, name: String, score: Float64):
        self.name = name
        self.score = score


def _codepoints(text: String) -> List[String]:
    var result = List[String]()
    for point in text.codepoints():
        result.append(String(point))
    return result^


def get_close_matches(
    word: String,
    possibilities: List[String],
    n: Int = 3,
    cutoff: Float64 = 0.6,
) raises -> List[String]:
    """Return up to ``n`` candidates scoring at least ``cutoff``.

    Candidates are compared as Unicode code-point sequences. Equal-score
    strings are ordered lexicographically descending, matching CPython's
    tuple-based tie behavior for string candidates.
    """
    if n <= 0:
        raise Error("n must be greater than zero")
    if not (cutoff >= 0.0 and cutoff <= 1.0):
        raise Error("cutoff must be in [0.0, 1.0]")

    var word_points = _codepoints(word)
    var empty = List[String]()
    var matcher = SequenceMatcher(no_junk[String], empty, word_points)
    var scored = List[_ScoredMatch]()
    for candidate in possibilities:
        var candidate_points = _codepoints(candidate)
        matcher.set_seq1(candidate_points)
        if (
            matcher.real_quick_ratio() >= cutoff
            and matcher.quick_ratio() >= cutoff
            and matcher.ratio() >= cutoff
        ):
            scored.append(_ScoredMatch(candidate, matcher.ratio()))

    for index in range(1, len(scored)):
        var current = scored[index]
        var position = index
        while position > 0:
            var previous = scored[position - 1]
            var current_first = False
            if previous.score < current.score:
                current_first = True
            elif previous.score == current.score and previous.name < current.name:
                current_first = True
            if not current_first:
                break
            scored[position] = previous
            position -= 1
        scored[position] = current

    var result = List[String]()
    for index in range(_min(n, len(scored))):
        result.append(scored[index].name)
    return result^


def _min(lhs: Int, rhs: Int) -> Int:
    return lhs if lhs < rhs else rhs
