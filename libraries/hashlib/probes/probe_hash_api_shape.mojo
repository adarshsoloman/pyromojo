"""Probe a plausible typed Hash API shape: fields, mutating update, digest outputs."""

from std.collections import List
from std.utils import StaticTuple


comptime HEX_LOWER: StaticTuple[UInt8, 16] = StaticTuple[UInt8, 16](
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 97, 98, 99, 100, 101, 102
)


struct Hash:
    var name: String
    var digest_size: Int
    var block_size: Int
    var state: StaticTuple[UInt32, 4]
    var length: Int

    def __init__(out self, name: String, digest_size: Int, block_size: Int):
        self.name = name
        self.digest_size = digest_size
        self.block_size = block_size
        self.state = StaticTuple[UInt32, 4](0, 0, 0, 0)
        self.length = 0

    def update(mut self, data: Span[UInt8, _]):
        for value in data:
            self.state[0] = (self.state[0] ^ UInt32(value)) + 1
            self.length += 1

    def copy(self) -> Self:
        var result = Self(self.name, self.digest_size, self.block_size)
        result.state = self.state
        result.length = self.length
        return result^

    def digest(self, length: Int = -1) raises -> List[UInt8]:
        var size = self.digest_size if length < 0 else length
        if self.digest_size == 0 and length < 0:
            raise Error("length: digest length required for XOF")
        var output = List[UInt8](capacity=size)
        for index in range(size):
            var shift = UInt32(8 * (index % 4))
            output.append(UInt8((self.state[index % 4] >> shift) & 0xFF))
        return output^

    def hexdigest(self, length: Int = -1) raises -> String:
        var raw = self.digest(length)
        var text = List[UInt8](capacity=len(raw) * 2)
        for value in raw:
            text.append(HEX_LOWER[Int(value >> 4)])
            text.append(HEX_LOWER[Int(value & 0xF)])
        return String(from_utf8=Span(text))


def sha256_empty() raises -> Hash:
    return Hash("sha256", 32, 64)


def shake128_empty() raises -> Hash:
    return Hash("shake_128", 0, 168)


def main() raises:
    var h = sha256_empty()
    h.update(Span(String("abc").as_bytes()))
    var copy_one = h.copy()
    copy_one.update(Span(String("x").as_bytes()))
    print(
        "name:",
        h.name,
        "digest_size:",
        h.digest_size,
        "block_size:",
        h.block_size,
        "length:",
        h.length,
        "copy_length:",
        copy_one.length,
        "digest_len:",
        len(h.digest()),
        "hex_len:",
        h.hexdigest().byte_length(),
    )
    var xof = shake128_empty()
    print("xof_digest_len:", len(xof.digest(7)), "xof_hex:", xof.hexdigest(4))
    var failed = False
    try:
        var ignored = xof.digest()
        print("xof_missing_length_unexpected:", len(ignored))
    except e:
        failed = True
        print("xof_missing_length_error:", e)
    print("xof_missing_length_rejected:", failed)
