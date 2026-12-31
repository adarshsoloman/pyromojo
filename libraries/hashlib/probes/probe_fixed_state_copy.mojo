"""Probe fixed-size hash state storage, value copying, and mutation isolation."""

from std.utils import StaticTuple


comptime INITIAL_STATE: StaticTuple[UInt32, 4] = StaticTuple[UInt32, 4](
    0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476
)


struct FixedState:
    var state: StaticTuple[UInt32, 4]
    var buffer: StaticTuple[UInt8, 16]
    var length: Int

    def __init__(out self):
        self.state = INITIAL_STATE
        self.buffer = StaticTuple[UInt8, 16]()
        self.length = 0

    def copy(self) -> Self:
        var result = Self()
        result.state = self.state
        result.buffer = self.buffer
        result.length = self.length
        return result^

    def push_byte(mut self, value: UInt8):
        self.buffer[self.length % 16] = value
        self.length += 1


def main():
    var original = FixedState()
    original.push_byte(0x41)
    var cloned = original.copy()
    cloned.push_byte(0x42)
    cloned.state[0] = 0xDEADBEEF
    print(
        "original_length:",
        original.length,
        "clone_length:",
        cloned.length,
        "original_state0:",
        original.state[0],
        "clone_state0:",
        cloned.state[0],
        "original_buf0:",
        original.buffer[0],
        "clone_buf0:",
        cloned.buffer[0],
        "original_buf1:",
        original.buffer[1],
        "clone_buf1:",
        cloned.buffer[1],
    )
