"""Reconnaissance probe: public function names and Pattern method names.

Top-level ``def match(...)`` was verified to fail in Mojo 1.2.0
(``'match' cannot be used as a function name in this context``), so this
probe uses ``match_prefix`` for the proposed top-level mapping. A method
named ``match`` is verified in probe_method_names.mojo.
"""

struct Pattern(Movable):
    var text: String
    def __init__(out self, text: String):
        self.text = text
    def match_prefix(self, s: String) -> String:
        return s
    def search(self, s: String) -> String:
        return s
    def compile(self, s: String) -> String:
        return s

def compile(pattern: String, flags: Int = 0) -> String:
    return pattern

def match_prefix(pattern: String, string: String, flags: Int = 0) -> String:
    return string

def search(pattern: String, string: String, flags: Int = 0) -> String:
    return string

def fullmatch(pattern: String, string: String, flags: Int = 0) -> String:
    return string

def findall(pattern: String, string: String, flags: Int = 0) -> String:
    return string

def finditer(pattern: String, string: String, flags: Int = 0) -> String:
    return string

def split(pattern: String, string: String, maxsplit: Int = 0, flags: Int = 0) -> String:
    return string

def sub(pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0) -> String:
    return string

def subn(pattern: String, repl: String, string: String, count: Int = 0, flags: Int = 0) -> String:
    return string

def escape(pattern: String) -> String:
    return pattern

def main():
    var p = Pattern("a")
    print(compile("a"), p.match_prefix("b"), search("a", "b"), escape("x"))
