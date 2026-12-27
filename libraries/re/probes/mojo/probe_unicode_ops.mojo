"""Reconnaissance probe: verified String and Codepoint classification APIs."""

def main() raises:
    var s = "AbC1é😀 "
    print("lower:", s.lower())
    print("upper:", s.upper())
    print("startswith A:", s.startswith("A"))
    print("endswith space:", s.endswith(" "))
    print("find C:", s.find("C"))
    print("find missing:", s.find("Z"))
    print("contains C:", "C" in s)
    print("count a:", s.count("a"))
    print("strip:", s.strip())

    print("É.lower:", "É".lower())
    print("İ.lower:", "İ".lower())
    print("ß.upper:", "ß".upper())
    print("K.lower:", "K".lower())
    print("Σ.lower:", "Σ".lower())
    print("ΑΣ.lower:", "ΑΣ".lower())

    var parts = "a,b,c".split(",")
    print("split len:", len(parts), parts[0], parts[2])

    for cp in "1Aé".codepoints():
        print(
            "cp:", Int(cp),
            "ascii:", cp.is_ascii(),
            "digit:", cp.is_ascii_digit(),
            "lower:", cp.is_ascii_lower(),
            "upper:", cp.is_ascii_upper(),
            "printable:", cp.is_ascii_printable(),
        )
