"""Eager unified and context diff formatting for line sequences."""

from std.collections import List

from mojo_difflib.model import Opcode
from mojo_difflib.sequence_matcher import SequenceMatcher, no_junk


def _format_range_unified(start: Int, stop: Int) -> String:
    var beginning = start + 1
    var length = stop - start
    if length == 1:
        return String(beginning)
    if length == 0:
        beginning -= 1
    return String(beginning) + "," + String(length)


def _format_range_context(start: Int, stop: Int) -> String:
    var beginning = start + 1
    var length = stop - start
    if length == 0:
        beginning -= 1
    if length <= 1:
        return String(beginning)
    return String(beginning) + "," + String(beginning + length - 1)


def _date_suffix(date: String) -> String:
    if date.byte_length() == 0:
        return ""
    return "\t" + date


def _has_old_side(group: List[Opcode]) -> Bool:
    for code in group:
        if code.tag == "replace" or code.tag == "delete":
            return True
    return False


def _has_new_side(group: List[Opcode]) -> Bool:
    for code in group:
        if code.tag == "replace" or code.tag == "insert":
            return True
    return False


def unified_diff(
    a: List[String],
    b: List[String],
    fromfile: String = "",
    tofile: String = "",
    fromfiledate: String = "",
    tofiledate: String = "",
    n: Int = 3,
    lineterm: String = "\n",
) raises -> List[String]:
    """Return an eager CPython-style unified diff of two line lists.

    Content lines are emitted exactly as supplied. ``lineterm`` applies only
    to generated headers and hunk separators.
    """
    var result = List[String]()
    var started = False
    var matcher = SequenceMatcher(no_junk[String], a, b)
    for group in matcher.get_grouped_opcodes(n):
        if not started:
            started = True
            result.append("--- " + fromfile + _date_suffix(fromfiledate) + lineterm)
            result.append("+++ " + tofile + _date_suffix(tofiledate) + lineterm)
        var first = group[0]
        var last = group[len(group) - 1]
        result.append(
            "@@ -"
            + _format_range_unified(first.i1, last.i2)
            + " +"
            + _format_range_unified(first.j1, last.j2)
            + " @@"
            + lineterm
        )
        for code in group:
            if code.tag == "equal":
                for index in range(code.i1, code.i2):
                    result.append(" " + a[index])
                continue
            if code.tag == "replace" or code.tag == "delete":
                for index in range(code.i1, code.i2):
                    result.append("-" + a[index])
            if code.tag == "replace" or code.tag == "insert":
                for index in range(code.j1, code.j2):
                    result.append("+" + b[index])
    return result^


def context_diff(
    a: List[String],
    b: List[String],
    fromfile: String = "",
    tofile: String = "",
    fromfiledate: String = "",
    tofiledate: String = "",
    n: Int = 3,
    lineterm: String = "\n",
) raises -> List[String]:
    """Return an eager CPython-style context diff of two line lists."""
    var result = List[String]()
    var started = False
    var matcher = SequenceMatcher(no_junk[String], a, b)
    for group in matcher.get_grouped_opcodes(n):
        if not started:
            started = True
            result.append("*** " + fromfile + _date_suffix(fromfiledate) + lineterm)
            result.append("--- " + tofile + _date_suffix(tofiledate) + lineterm)

        var first = group[0]
        var last = group[len(group) - 1]
        result.append("***************" + lineterm)
        result.append(
            "*** "
            + _format_range_context(first.i1, last.i2)
            + " ****"
            + lineterm
        )

        if _has_old_side(group):
            for code in group:
                if code.tag == "insert":
                    continue
                if code.tag == "equal":
                    for index in range(code.i1, code.i2):
                        result.append("  " + a[index])
                elif code.tag == "replace":
                    for index in range(code.i1, code.i2):
                        result.append("! " + a[index])
                else:
                    for index in range(code.i1, code.i2):
                        result.append("- " + a[index])

        result.append(
            "--- "
            + _format_range_context(first.j1, last.j2)
            + " ----"
            + lineterm
        )

        if _has_new_side(group):
            for code in group:
                if code.tag == "delete":
                    continue
                if code.tag == "equal":
                    for index in range(code.j1, code.j2):
                        result.append("  " + b[index])
                elif code.tag == "replace":
                    for index in range(code.j1, code.j2):
                        result.append("! " + b[index])
                else:
                    for index in range(code.j1, code.j2):
                        result.append("+ " + b[index])
    return result^
