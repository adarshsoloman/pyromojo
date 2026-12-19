"""Private nine-state CSV parser for the native mojo_csv reader."""

from std.collections import List

from mojo_csv.common import (
    OUTPUT_FIELD_OVERHEAD,
    OUTPUT_ROW_OVERHEAD,
    QUOTE_NONE,
    _single_codepoint_value,
    checked_output_add,
)
from mojo_csv.dialect import Dialect


comptime _STATE_START_RECORD: Int = 0
comptime _STATE_START_FIELD: Int = 1
comptime _STATE_ESCAPED_CHAR: Int = 2
comptime _STATE_IN_FIELD: Int = 3
comptime _STATE_IN_QUOTED_FIELD: Int = 4
comptime _STATE_ESCAPE_IN_QUOTED_FIELD: Int = 5
comptime _STATE_AFTER_QUOTE: Int = 6
comptime _STATE_EAT_CRNL: Int = 7
comptime _STATE_AFTER_ESCAPED_CRNL: Int = 8


struct _Parser(Movable):
    """Single-pass reader state machine over one complete String."""

    var delimiter_cp: Int
    var quote_cp: Int
    var escape_cp: Int
    var doublequote: Bool
    var skipinitialspace: Bool
    var quoting: Int
    var strict: Bool
    var field_limit: Int

    var state: Int
    var fields: List[String]
    var field: String
    var field_len: Int
    var rows: List[List[String]]
    var output_bytes: Int

    def __init__(out self, dialect: Dialect, field_limit: Int) raises:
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
        self.strict = dialect.strict
        self.field_limit = field_limit

        self.state = _STATE_START_RECORD
        self.fields = List[String]()
        self.field = String("")
        self.field_len = 0
        self.rows = List[List[String]]()
        self.output_bytes = 0

    def _append_char(mut self, codepoint: Codepoint) raises:
        if self.field_len >= self.field_limit:
            raise Error(
                "limit: field larger than field size limit ("
                + String(self.field_limit)
                + ")"
            )
        self.field.append(codepoint)
        self.field_len += 1

    def _append_newline(mut self) raises:
        self._append_char(Codepoint(UInt8(10)))

    def _save_field(mut self) raises:
        var field_bytes = self.field.byte_length()
        var field_cost = checked_output_add(OUTPUT_FIELD_OVERHEAD, field_bytes)
        self.output_bytes = checked_output_add(self.output_bytes, field_cost)
        self.fields.append(self.field^)
        self.field = String("")
        self.field_len = 0

    def _finalize_row(mut self) raises:
        self.output_bytes = checked_output_add(
            self.output_bytes, OUTPUT_ROW_OVERHEAD
        )
        self.rows.append(self.fields^)
        self.fields = List[String]()

    def _process_eol(mut self) raises:
        if self.state == _STATE_START_FIELD:
            self._save_field()
            self.state = _STATE_START_RECORD
        elif self.state == _STATE_IN_FIELD:
            self._save_field()
            self.state = _STATE_START_RECORD
        elif self.state == _STATE_AFTER_QUOTE:
            self._save_field()
            self.state = _STATE_START_RECORD
        elif self.state == _STATE_ESCAPED_CHAR:
            self._append_newline()
            self.state = _STATE_IN_FIELD
        elif self.state == _STATE_ESCAPE_IN_QUOTED_FIELD:
            self._append_newline()
            self.state = _STATE_IN_QUOTED_FIELD
        elif self.state == _STATE_EAT_CRNL:
            self.state = _STATE_START_RECORD
        # START_RECORD, IN_QUOTED_FIELD and AFTER_ESCAPED_CRNL ignore EOL.

    def _finish_line(mut self) raises:
        self._process_eol()
        if self.state == _STATE_START_RECORD:
            self._finalize_row()

    def _process_start_field(mut self, c: Codepoint, value: Int) raises:
        if value == 10 or value == 13:
            self._save_field()
            self.state = _STATE_EAT_CRNL
        elif (
            self.quote_cp >= 0
            and value == self.quote_cp
            and self.quoting != QUOTE_NONE
        ):
            self.state = _STATE_IN_QUOTED_FIELD
        elif self.escape_cp >= 0 and value == self.escape_cp:
            self.state = _STATE_ESCAPED_CHAR
        elif value == 32 and self.skipinitialspace:
            pass
        elif value == self.delimiter_cp:
            self._save_field()
            # Remain in START_FIELD for the next field.
        else:
            self._append_char(c)
            self.state = _STATE_IN_FIELD

    def _process_in_field(mut self, c: Codepoint, value: Int) raises:
        if value == 10 or value == 13:
            self._save_field()
            self.state = _STATE_EAT_CRNL
        elif self.escape_cp >= 0 and value == self.escape_cp:
            self.state = _STATE_ESCAPED_CHAR
        elif value == self.delimiter_cp:
            self._save_field()
            self.state = _STATE_START_FIELD
        else:
            self._append_char(c)

    def _process_in_quoted_field(
        mut self, c: Codepoint, value: Int
    ) raises:
        if self.escape_cp >= 0 and value == self.escape_cp:
            self.state = _STATE_ESCAPE_IN_QUOTED_FIELD
        elif (
            self.quote_cp >= 0
            and value == self.quote_cp
            and self.quoting != QUOTE_NONE
        ):
            if self.doublequote:
                self.state = _STATE_AFTER_QUOTE
            else:
                self.state = _STATE_IN_FIELD
        else:
            self._append_char(c)

    def _process_after_quote(
        mut self, c: Codepoint, value: Int
    ) raises:
        if (
            self.quoting != QUOTE_NONE
            and self.quote_cp >= 0
            and value == self.quote_cp
        ):
            self._append_char(c)
            self.state = _STATE_IN_QUOTED_FIELD
        elif value == self.delimiter_cp:
            self._save_field()
            self.state = _STATE_START_FIELD
        elif value == 10 or value == 13:
            self._save_field()
            self.state = _STATE_EAT_CRNL
        elif not self.strict:
            self._append_char(c)
            self.state = _STATE_IN_FIELD
        else:
            raise Error("parse: expected delimiter after closing quote")

    def _process_after_escaped_crnl(
        mut self, c: Codepoint, value: Int
    ) raises:
        if value == 10 or value == 13:
            self._save_field()
            self.state = _STATE_EAT_CRNL
        elif self.escape_cp >= 0 and value == self.escape_cp:
            self.state = _STATE_ESCAPED_CHAR
        elif value == self.delimiter_cp:
            self._save_field()
            self.state = _STATE_START_FIELD
        else:
            # Fallthrough behavior of IN_FIELD without changing state:
            # AFTER_ESCAPED_CRNL remains active across continued lines.
            self._append_char(c)

    def _process_char(mut self, c: Codepoint) raises:
        var value = Int(c)
        if self.state == _STATE_START_RECORD:
            if value == 10 or value == 13:
                self.state = _STATE_EAT_CRNL
            else:
                self.state = _STATE_START_FIELD
                self._process_start_field(c, value)
        elif self.state == _STATE_START_FIELD:
            self._process_start_field(c, value)
        elif self.state == _STATE_IN_FIELD:
            self._process_in_field(c, value)
        elif self.state == _STATE_IN_QUOTED_FIELD:
            self._process_in_quoted_field(c, value)
        elif self.state == _STATE_ESCAPE_IN_QUOTED_FIELD:
            self._append_char(c)
            self.state = _STATE_IN_QUOTED_FIELD
        elif self.state == _STATE_AFTER_QUOTE:
            self._process_after_quote(c, value)
        elif self.state == _STATE_ESCAPED_CHAR:
            if value == 10 or value == 13:
                self._append_char(c)
                self.state = _STATE_AFTER_ESCAPED_CRNL
            else:
                self._append_char(c)
                self.state = _STATE_IN_FIELD
        elif self.state == _STATE_EAT_CRNL:
            if value != 10 and value != 13:
                raise Error(
                    "parse: new-line character seen in unquoted field"
                )
        elif self.state == _STATE_AFTER_ESCAPED_CRNL:
            self._process_after_escaped_crnl(c, value)

    def parse(mut self, text: String) raises:
        var pending_cr = False
        var line_open = False

        for codepoint in text.codepoints():
            var value = Int(codepoint)
            if pending_cr:
                if value == 10:
                    # CRLF: the LF belongs to the same line before EOL.
                    self._process_char(codepoint)
                    self._finish_line()
                    pending_cr = False
                    line_open = False
                    continue
                # A lone CR ended the previous line.
                self._finish_line()
                pending_cr = False
                line_open = False

            if not line_open:
                line_open = True

            if value == 13:
                self._process_char(codepoint)
                pending_cr = True
            elif value == 10:
                self._process_char(codepoint)
                self._finish_line()
                line_open = False
            else:
                self._process_char(codepoint)

        if pending_cr:
            self._finish_line()
        elif line_open:
            self._finish_line()

        # CPython reader EOF handling: a pending non-empty field or an open
        # quoted field completes a final record only in non-strict mode.
        if self.field_len != 0 or self.state == _STATE_IN_QUOTED_FIELD:
            if self.strict:
                raise Error("parse: unexpected end of data")
            self._save_field()
            self._finalize_row()

    def take_rows(mut self) -> List[List[String]]:
        var result = self.rows^
        self.rows = List[List[String]]()
        return result^


def parse_records(
    text: String, dialect: Dialect, field_limit: Int
) raises -> List[List[String]]:
    var parser = _Parser(dialect, field_limit)
    parser.parse(text)
    return parser.take_rows()
