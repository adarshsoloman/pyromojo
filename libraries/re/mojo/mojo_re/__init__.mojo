"""PyroMojo native regular-expression engine (mojo_re v0.1.0)."""

from mojo_re.common import (
    A,
    ASCII,
    DEBUG,
    DOTALL,
    I,
    IGNORECASE,
    L,
    LOCALE,
    M,
    MAX_GROUPS,
    MAX_MATCH_STEPS,
    MAX_NESTING_DEPTH,
    MAX_OUTPUT_BYTES,
    MAX_PATTERN_CODEPOINTS,
    MULTILINE,
    NOFLAG,
    S,
    T,
    TEMPLATE,
    U,
    UNICODE,
    VERBOSE,
    X,
)
from mojo_re.match_result import Match
from mojo_re.pattern import Pattern
from mojo_re.api import (
    compile,
    escape,
    findall,
    finditer,
    fullmatch,
    match_prefix,
    search,
    split,
    sub,
    subn,
)
