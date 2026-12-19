"""Shared deterministic helpers for native mojo_csv tests."""

from std.collections import List
from std.testing import assert_equal

from mojo_csv import Dialect, ReaderOptions, parse_csv, write_csv


def rows_debug(rows: List[List[String]]) -> String:
    var out = String("")
    for i in range(len(rows)):
        if i > 0:
            out += ";"
        var row = rows[i].copy()
        if len(row) == 0:
            out += "[]"
        else:
            out += "["
            for j in range(len(row)):
                if j > 0:
                    out += ","
                out += "{"
                out += row[j]
                out += "}"
            out += "]"
    return out^


def assert_parse(
    text: StaticString,
    expected: StaticString,
    dialect: Dialect = Dialect(),
    limit: Int = 131072,
) raises:
    var options = ReaderOptions.with_field_size_limit(limit)
    var rows = parse_csv(String(text), dialect, options)
    assert_equal(rows_debug(rows), String(expected))


def assert_parse_str(
    text: String,
    expected: String,
    dialect: Dialect = Dialect(),
    limit: Int = 131072,
) raises:
    var options = ReaderOptions.with_field_size_limit(limit)
    var rows = parse_csv(text, dialect, options)
    assert_equal(rows_debug(rows), expected)


def assert_write(
    rows: List[List[String]],
    expected: StaticString,
    dialect: Dialect = Dialect(),
) raises:
    assert_equal(write_csv(rows, dialect), String(expected))


def row1(a: StaticString) -> List[String]:
    var row = List[String]()
    row.append(String(a))
    return row^


def row2(a: StaticString, b: StaticString) -> List[String]:
    var row = List[String]()
    row.append(String(a))
    row.append(String(b))
    return row^


def row3(a: StaticString, b: StaticString, c: StaticString) -> List[String]:
    var row = List[String]()
    row.append(String(a))
    row.append(String(b))
    row.append(String(c))
    return row^


def rows_of(var row: List[String]) -> List[List[String]]:
    var rows = List[List[String]]()
    rows.append(row^)
    return rows^
