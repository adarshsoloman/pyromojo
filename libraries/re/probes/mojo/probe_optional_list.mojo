"""Reconnaissance probe: List[Optional[String]] and struct fields holding containers."""

from std.collections import List, Dict


struct FakeMatch(Movable):
    var texts: List[Optional[String]]
    var names: List[String]
    var groupindex: Dict[String, Int]
    var lastgroup: Optional[String]

    def __init__(out self):
        self.texts = List[Optional[String]]()
        self.names = List[String]()
        self.groupindex = Dict[String, Int]()
        self.lastgroup = None


def main() raises:
    var m = FakeMatch()
    m.texts.append("a")
    m.texts.append(None)
    m.names.append("")
    m.groupindex["x"] = 1
    m.lastgroup = None
    print("texts:", m.texts[0].__bool__(), m.texts[1].__bool__())
    print("names:", m.names[0], "groupindex x:", m.groupindex["x"], "lastgroup:", m.lastgroup.__bool__())
