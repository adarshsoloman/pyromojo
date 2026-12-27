"""Reconnaissance probe: method names on a struct, including 'match'."""

struct P(Movable):
    var t: String
    def __init__(out self, t: String):
        self.t = t
    def match(self, s: String) -> String:
        return s
    def search(self, s: String) -> String:
        return s

def main():
    var p = P("a")
    print(p.match("x"), p.search("y"))
