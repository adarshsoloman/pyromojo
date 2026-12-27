"""Reconnaissance probe: slice result conversion to String."""

def as_string(x: StringSlice) -> String:
    return String(x)

def main() raises:
    var s = "aé😀z"
    var sl = s[byte=1:3]
    print("slice:", sl, "type-string:", String(sl))
    var built = as_string(sl)
    print("built:", built, "bytes:", built.byte_length(), "cps:", len(built.codepoints()))
