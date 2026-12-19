"""Native CSV writer with CPython-compatible text-only quoting rules."""

from std.collections import List

from mojo_csv.common import (
    QUOTE_ALL,
    QUOTE_NONE,
    _contains_codepoint,
    _single_codepoint_value,
    _utf8_byte_length,
    _validate_supported_quoting,
    checked_output_add,
)
from mojo_csv.dialect import Dialect


struct _Writer(Movable):
    """Single-use scalar writer for one write_csv call."""

    var delimiter_cp: Int
    var quote_cp: Int
    var escape_cp: Int
    var delimiter_glyph: Codepoint
    var quote_glyph: Codepoint
    var escape_glyph: Codepoint
    var doublequote: Bool
    var skipinitialspace: Bool
    var quoting: Int
    var lineterminator: String
    var lineterminator_glyphs: List[Codepoint]
    var lineterminator_is_newline_only: Bool
    var out: String
    var out_bytes: Int

    def __init__(out self, dialect: Dialect) raises:
        self.delimiter_glyph = Codepoint(UInt8(0))
        for codepoint in dialect.delimiter.codepoints():
            self.delimiter_glyph = codepoint
        self.quote_glyph = Codepoint(UInt8(0))
        if dialect.has_quotechar:
            for codepoint in dialect.quotechar.codepoints():
                self.quote_glyph = codepoint
        self.escape_glyph = Codepoint(UInt8(0))
        if dialect.has_escapechar:
            for codepoint in dialect.escapechar.codepoints():
                self.escape_glyph = codepoint
        self.delimiter_cp = _single_codepoint_value(dialect.delimiter)
        if dialect.has_quotechar:
            self.quote_cp = _single_codepoint_value(dialect.quotechar)
        else:
            self.quote_cp = -1
        if dialect.has_escapechar:
            self.escape_cp = _single_codepoint_value(dialect.escapechar)
        else:
            self.escape_cp = -1
        self.doublequote = dialect.doublequote
        self.skipinitialspace = dialect.skipinitialspace
        self.quoting = dialect.quoting
        self.lineterminator = dialect.lineterminator
        self.lineterminator_glyphs = List[Codepoint]()
        var newline_only = True
        for codepoint in dialect.lineterminator.codepoints():
            var value = Int(codepoint)
            if value != 10 and value != 13:
                newline_only = False
            self.lineterminator_glyphs.append(codepoint)
        self.lineterminator_is_newline_only = newline_only
        self.out = String("")
        self.out_bytes = 0

    def _emit_codepoint(mut self, codepoint: Codepoint) raises:
        var added = _utf8_byte_length(Int(codepoint))
        self.out_bytes = checked_output_add(self.out_bytes, added)
        self.out.append(codepoint)

    def _emit_delimiter(mut self) raises:
        var glyph = self.delimiter_glyph
        self._emit_codepoint(glyph)

    def _emit_quotechar(mut self) raises:
        var glyph = self.quote_glyph
        self._emit_codepoint(glyph)

    def _emit_escapechar(mut self) raises:
        var glyph = self.escape_glyph
        self._emit_codepoint(glyph)

    def _emit_lineterminator(mut self) raises:
        for index in range(len(self.lineterminator_glyphs)):
            var glyph = self.lineterminator_glyphs[index]
            self._emit_codepoint(glyph)

    def _is_special(self, value: Int) -> Bool:
        if value == self.delimiter_cp:
            return True
        if value == 10 or value == 13:
            return True
        if self.quote_cp >= 0 and value == self.quote_cp:
            return True
        if self.escape_cp >= 0 and value == self.escape_cp:
            return True
        if self.lineterminator_is_newline_only:
            return False
        return _contains_codepoint(self.lineterminator, value)

    def _require_escape(self) raises:
        if self.escape_cp < 0:
            raise Error("value: need to escape, but no escapechar set")

    def _field_quoted(self, field: String) raises -> Bool:
        var quoted = self.quoting == QUOTE_ALL
        if (
            field.byte_length() == 0
            and self.delimiter_cp == 32
            and self.skipinitialspace
        ):
            if self.quoting == QUOTE_NONE:
                raise Error(
                    "value: empty field must be quoted if delimiter is a "
                    "space and skipinitialspace is true"
                )
            quoted = True

        for codepoint in field.codepoints():
            var value = Int(codepoint)
            if not self._is_special(value):
                continue
            if self.quoting == QUOTE_NONE:
                self._require_escape()
            elif self.quote_cp >= 0 and value == self.quote_cp:
                if not self.doublequote:
                    self._require_escape()
                else:
                    quoted = True
            elif self.escape_cp >= 0 and value == self.escape_cp:
                self._require_escape()
            else:
                quoted = True
        return quoted

    def _emit_field(mut self, field: String) raises:
        var quoted = self._field_quoted(field)
        if quoted:
            self._emit_quotechar()

        for codepoint in field.codepoints():
            var value = Int(codepoint)
            if not self._is_special(value):
                self._emit_codepoint(codepoint)
                continue
            if self.quoting == QUOTE_NONE:
                self._emit_escapechar()
                self._emit_codepoint(codepoint)
            elif self.quote_cp >= 0 and value == self.quote_cp:
                if self.doublequote:
                    self._emit_codepoint(codepoint)
                    self._emit_codepoint(codepoint)
                else:
                    self._emit_escapechar()
                    self._emit_codepoint(codepoint)
            elif self.escape_cp >= 0 and value == self.escape_cp:
                self._emit_escapechar()
                self._emit_codepoint(codepoint)
            else:
                self._emit_codepoint(codepoint)

        if quoted:
            self._emit_quotechar()

    def write_row(mut self, row: List[String]) raises:
        var field_count = len(row)
        if field_count == 0:
            self._emit_lineterminator()
            return

        if field_count == 1 and row[0].byte_length() == 0:
            if (
                self.delimiter_cp == 32
                and self.skipinitialspace
                and self.quoting == QUOTE_NONE
            ):
                raise Error(
                    "value: empty field must be quoted if delimiter is a "
                    "space and skipinitialspace is true"
                )
            if self.quoting == QUOTE_NONE:
                raise Error("value: single empty field record must be quoted")
            self._emit_quotechar()
            self._emit_quotechar()
            self._emit_lineterminator()
            return

        for index in range(field_count):
            if index > 0:
                self._emit_delimiter()
            self._emit_field(row[index])
        self._emit_lineterminator()

    def write_rows(mut self, rows: List[List[String]]) raises:
        for index in range(len(rows)):
            self.write_row(rows[index])

    def take_output(mut self) -> String:
        var result = self.out^
        self.out = String("")
        return result^


def write_csv(
    rows: List[List[String]],
    dialect: Dialect = Dialect(),
) raises -> String:
    """Serialize text rows into CSV using the validated dialect."""
    dialect.validate()
    _validate_supported_quoting(dialect.quoting)
    var writer = _Writer(dialect)
    writer.write_rows(rows)
    return writer.take_output()
