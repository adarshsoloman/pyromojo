"""Probe Mojo 1.2.0 Writable formatting, Optional fields and Variant."""

from std.collections import Optional
from std.io import Writable, Writer
from std.utils import Variant


struct Sample(Writable, Copyable, Movable):
    var value: UInt32
    var scope: Optional[String]

    def __init__(out self, value: UInt32, scope: Optional[String] = None):
        self.value = value
        self.scope = scope

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string("Sample(")
        writer.write(self.value)
        if self.scope:
            writer.write_string("%")
            writer.write(self.scope.value())
        writer.write_string(")")


def main():
    var plain = Sample(42)
    var scoped = Sample(7, String("eth0"))
    print("plain:", plain, "scoped:", scoped, "direct:", String(scoped))
    print(
        "has_scope:",
        plain.scope is not None,
        scoped.scope is not None,
        "scope_len:",
        len(scoped.scope.value().as_bytes()) if scoped.scope else 0,
    )

    # Variant over two different types.
    var variant = Variant[Sample, String](plain.copy())
    print("variant_first:", variant.isa[Sample]())
    variant = Variant[Sample, String](String("second"))
    print("variant_second:", variant.isa[String]())
