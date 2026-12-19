"""CSV dialect value configuration, validation, and built-in dialects."""

from std.collections import List

from mojo_csv.common import (
    QUOTE_ALL,
    QUOTE_MINIMAL,
    QUOTE_NONE,
    _codepoint_count,
)


struct Dialect(Copyable, Movable, ImplicitlyCopyable):
    """CSV dialect configuration with CPython-compatible field defaults."""

    var delimiter: String
    var quotechar: String
    var has_quotechar: Bool
    var escapechar: String
    var has_escapechar: Bool
    var doublequote: Bool
    var skipinitialspace: Bool
    var lineterminator: String
    var quoting: Int
    var strict: Bool

    def __init__(out self):
        self.delimiter = ","
        self.quotechar = "\""
        self.has_quotechar = True
        self.escapechar = ""
        self.has_escapechar = False
        self.doublequote = True
        self.skipinitialspace = False
        self.lineterminator = "\r\n"
        self.quoting = QUOTE_MINIMAL
        self.strict = False

    @staticmethod
    def excel() -> Self:
        return Self()

    @staticmethod
    def excel_tab() -> Self:
        var dialect = Self()
        dialect.delimiter = "\t"
        return dialect^

    @staticmethod
    def unix() -> Self:
        var dialect = Self()
        dialect.lineterminator = "\n"
        dialect.quoting = QUOTE_ALL
        return dialect^

    def validate(self) raises:
        """Validate dialect parameter values and combinations."""
        if self.quoting < 0 or self.quoting > 5:
            raise Error(
                "dialect: bad quoting value "
                + String(self.quoting)
                + " (expected 0..5)"
            )
        if _codepoint_count(self.delimiter) != 1:
            raise Error(
                "dialect: delimiter must be exactly one Unicode code point"
            )
        if self.has_quotechar and _codepoint_count(self.quotechar) != 1:
            raise Error(
                "dialect: quotechar must be exactly one Unicode code point"
            )
        if self.has_escapechar and _codepoint_count(self.escapechar) != 1:
            raise Error(
                "dialect: escapechar must be exactly one Unicode code point"
            )
        if not self.has_quotechar and self.quoting != QUOTE_NONE:
            raise Error("dialect: quotechar must be set if quoting enabled")


def get_dialect(name: String) raises -> Dialect:
    """Return a fresh value copy of a built-in dialect."""
    if name == "excel":
        return Dialect.excel()
    if name == "excel-tab":
        return Dialect.excel_tab()
    if name == "unix":
        return Dialect.unix()
    raise Error("dialect: unknown dialect")


def list_dialects() -> List[String]:
    """Return the fixed built-in dialect names in registration order."""
    var names = List[String](capacity=3)
    names.append("excel")
    names.append("excel-tab")
    names.append("unix")
    return names^
