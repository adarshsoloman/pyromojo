"""Public reader options and parse_csv entry point for mojo_csv."""

from std.collections import List

from mojo_csv.common import (
    DEFAULT_FIELD_SIZE_LIMIT,
    _validate_supported_quoting,
)
from mojo_csv.dialect import Dialect
from mojo_csv.parser import parse_records


struct ReaderOptions(Copyable, Movable, ImplicitlyCopyable):
    """Per-call CSV reader options (native replacement for global limit)."""

    var field_size_limit: Int

    def __init__(out self):
        self.field_size_limit = DEFAULT_FIELD_SIZE_LIMIT

    @staticmethod
    def with_field_size_limit(limit: Int) -> Self:
        var options = Self()
        options.field_size_limit = limit
        return options^


def parse_csv(
    text: String,
    dialect: Dialect = Dialect(),
    options: ReaderOptions = ReaderOptions(),
) raises -> List[List[String]]:
    """Parse complete UTF-8 CSV text into owned rows of owned String fields."""
    dialect.validate()
    _validate_supported_quoting(dialect.quoting)
    return parse_records(text, dialect, options.field_size_limit)
