"""Owned Match value type for mojo_re."""

from std.collections import List, Dict

from mojo_re.common import value_error
from mojo_re.replacement import (
    expand_into,
    parse_template,
)
from mojo_re.unicode import copy_string


struct Match(Movable):
    """Self-contained match result with owned captured text and spans."""

    var spans: List[Int]
    var texts: List[Optional[String]]
    var names: List[String]
    var lastindex: Int
    var lastgroup: Optional[String]
    var pos: Int
    var endpos: Int

    def __init__(out self):
        self.spans = List[Int]()
        self.texts = List[Optional[String]]()
        self.names = List[String]()
        self.lastindex = -1
        self.lastgroup = None
        self.pos = 0
        self.endpos = 0

    def _check_group(self, index: Int) raises:
        if index < 0 or index >= len(self.texts):
            value_error("no such group")

    def group(self, index: Int = 0) raises -> Optional[String]:
        self._check_group(index)
        if self.texts[index].__bool__():
            return copy_string(self.texts[index].value())
        return None

    def group_named(self, name: String) raises -> Optional[String]:
        for g in range(1, len(self.names)):
            if self.names[g].byte_length() > 0 and self.names[g] == name:
                return self.group(g)
        value_error("no such group")
        return None

    def groups(self) -> List[Optional[String]]:
        var result = List[Optional[String]]()
        for g in range(1, len(self.texts)):
            if self.texts[g].__bool__():
                result.append(copy_string(self.texts[g].value()))
            else:
                result.append(None)
        return result^

    def groupdict(self) -> Dict[String, Optional[String]]:
        var result = Dict[String, Optional[String]]()
        for g in range(1, len(self.names)):
            if self.names[g].byte_length() == 0:
                continue
            if self.texts[g].__bool__():
                result[self.names[g]] = copy_string(self.texts[g].value())
            else:
                result[self.names[g]] = None
        return result^

    def start(self, index: Int = 0) raises -> Int:
        self._check_group(index)
        return self.spans[2 * index]

    def end(self, index: Int = 0) raises -> Int:
        self._check_group(index)
        return self.spans[2 * index + 1]

    def span(self, index: Int = 0) raises -> Tuple[Int, Int]:
        self._check_group(index)
        return (self.spans[2 * index], self.spans[2 * index + 1])

    def regs(self) -> List[Tuple[Int, Int]]:
        var result = List[Tuple[Int, Int]]()
        for g in range(len(self.texts)):
            result.append((self.spans[2 * g], self.spans[2 * g + 1]))
        return result^

    def expand(self, template: String) raises -> String:
        var parsed = parse_template(template, self.names)
        var out = String("")
        var out_bytes = 0
        expand_into(out, out_bytes, parsed, self.texts)
        return out^
