"""Phase 1 feasibility probe: option structs, defaults, keyword arguments."""

struct HexOptions(Copyable, Movable, ImplicitlyCopyable):
    var has_sep: Bool
    var sep: UInt8
    var bytes_per_sep: Int

    def __init__(out self):
        self.has_sep = False
        self.sep = 0
        self.bytes_per_sep = 1

    @staticmethod
    def with_sep(sep: UInt8, bytes_per_sep: Int = 1) -> Self:
        var options = Self()
        options.has_sep = True
        options.sep = sep
        options.bytes_per_sep = bytes_per_sep
        return options


def add_default(x: Int, y: Int = 2) -> Int:
    return x + y


def with_optional(x: Int, sep: Optional[UInt8] = None) -> Int:
    if sep:
        return x + Int(sep.value())
    return x


def with_options(x: Int, options: HexOptions = HexOptions()) -> Int:
    if options.has_sep:
        return x + Int(options.sep)
    return x


def main():
    print("default_call:", add_default(1))
    print("positional_call:", add_default(1, 5))
    print("keyword_call:", add_default(1, y=5))
    print("optional_none:", with_optional(1))
    print("optional_value:", with_optional(1, UInt8(65)))
    print("optional_keyword:", with_optional(1, sep=UInt8(66)))

    var custom = HexOptions.with_sep(58, 2)
    print(
        "options_default:",
        with_options(1),
        "options_custom:",
        with_options(1, custom),
    )
    var copy = custom
    copy.bytes_per_sep = -3
    print(
        "copy_independent:",
        custom.bytes_per_sep,
        copy.bytes_per_sep,
        "copy_sep:",
        Int(copy.sep),
    )
