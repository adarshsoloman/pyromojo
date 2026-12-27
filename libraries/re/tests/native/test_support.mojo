"""Shared deterministic helpers for native mojo_re tests."""

from std.collections import List
from std.testing import assert_equal

from mojo_re import Match
from mojo_re.unicode import copy_string


def repeat_ascii(cp: Int, count: Int) -> String:
    var out = String("")
    var value = Codepoint(UInt8(cp))
    for _ in range(count):
        out.append(value)
    return out^


def cps_of(text: String) -> List[Int]:
    var out = List[Int]()
    for cp in text.codepoints():
        out.append(Int(cp))
    return out^


def optional_text(value: Optional[String]) -> String:
    if value.__bool__():
        return copy_string(value.value())
    return String("<none>")


def group_text(m: Match, index: Int) raises -> String:
    return optional_text(m.group(index))


def groups_text(m: Match) raises -> String:
    var out = String("")
    var values = m.groups()
    for i in range(len(values)):
        if i > 0:
            out += "|"
        if values[i].__bool__():
            out += copy_string(values[i].value())
        else:
            out += "<none>"
    return out^


def spans_text(m: Match) raises -> String:
    var out = String("")
    var values = m.groups()
    for i in range(len(values) + 1):
        if i > 0:
            out += "|"
        var sp = m.span(i)
        out += "(" + String(sp[0]) + "," + String(sp[1]) + ")"
    return out^


def findall_text(rows: List[List[String]]) -> String:
    var out = String("")
    for i in range(len(rows)):
        if i > 0:
            out += ";"
        out += "["
        for j in range(len(rows[i])):
            if j > 0:
                out += ","
            out += rows[i][j]
        out += "]"
    return out^


def optional_list_text(values: List[Optional[String]]) -> String:
    var out = String("")
    for i in range(len(values)):
        if i > 0:
            out += "|"
        if values[i].__bool__():
            out += copy_string(values[i].value())
        else:
            out += "<none>"
    return out^


def assert_span(m: Match, start: Int, end: Int) raises:
    var sp = m.span(0)
    assert_equal(sp[0], start)
    assert_equal(sp[1], end)
