"""Top-level public API for mojo_re."""

from std.collections import List

from mojo_re.match_result import Match
from mojo_re.pattern import Pattern, compile_to_pattern


def compile(pattern: String, flags: Int = 0) raises -> Pattern:
    """Compile a regex String into a reusable Pattern."""
    return compile_to_pattern(pattern, flags)


def search(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]:
    var p = compile_to_pattern(pattern, flags)
    return p.search(string)


def match_prefix(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]:
    """Python re.match equivalent (anchored at the start of the region)."""
    var p = compile_to_pattern(pattern, flags)
    return p.match(string)


def fullmatch(
    pattern: String, string: String, flags: Int = 0
) raises -> Optional[Match]:
    var p = compile_to_pattern(pattern, flags)
    return p.fullmatch(string)


def findall(
    pattern: String, string: String, flags: Int = 0
) raises -> List[List[String]]:
    var p = compile_to_pattern(pattern, flags)
    return p.findall(string)


def finditer(
    pattern: String, string: String, flags: Int = 0
) raises -> List[Match]:
    var p = compile_to_pattern(pattern, flags)
    return p.finditer(string)


def split(
    pattern: String, string: String, maxsplit: Int = 0, flags: Int = 0
) raises -> List[Optional[String]]:
    var p = compile_to_pattern(pattern, flags)
    return p.split(string, maxsplit)


def sub(
    pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0
) raises -> String:
    var p = compile_to_pattern(pattern, flags)
    return p.sub(repl, string, count)


def subn(
    pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0
) raises -> Tuple[String, Int]:
    var p = compile_to_pattern(pattern, flags)
    return p.subn(repl, string, count)


def _is_escape_char(cp: Int) -> Bool:
    if cp == 40 or cp == 41 or cp == 91 or cp == 93 or cp == 123 or cp == 125:
        return True
    if cp == 63 or cp == 42 or cp == 43 or cp == 45 or cp == 124 or cp == 94:
        return True
    if cp == 36 or cp == 92 or cp == 46 or cp == 38 or cp == 126 or cp == 35:
        return True
    if cp == 32 or cp == 9 or cp == 10 or cp == 13 or cp == 11 or cp == 12:
        return True
    return False


def escape(pattern: String) -> String:
    """Escape CPython's 24 special ASCII characters; non-ASCII is unchanged."""
    var out = String("")
    var backslash = Codepoint(UInt8(92))
    for cp in pattern.codepoints():
        if _is_escape_char(Int(cp)):
            out.append(backslash)
        out.append(cp)
    return out^
