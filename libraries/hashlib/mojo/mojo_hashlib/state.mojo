"""Fixed-size internal hash state shared by algorithm modules."""

from std.utils import StaticTuple


comptime MAX_BLOCK_BYTES: Int = 168
comptime MAX_STATE32_WORDS: Int = 16
comptime MAX_STATE64_WORDS: Int = 25


struct HashState:
    """Internal fixed-size state storage with value semantics."""

    var algorithm: Int
    var is_xof: Bool
    var digest_size: Int
    var block_size: Int
    var state32: StaticTuple[UInt32, MAX_STATE32_WORDS]
    var state64: StaticTuple[UInt64, MAX_STATE64_WORDS]
    var buffer: StaticTuple[UInt8, MAX_BLOCK_BYTES]
    var buffer_len: Int
    var total_len_lo: UInt64
    var total_len_hi: UInt64
    var blake2_last_node: Bool

    def __init__(out self):
        self.algorithm = 0
        self.is_xof = False
        self.digest_size = 0
        self.block_size = 0
        self.state32 = StaticTuple[UInt32, MAX_STATE32_WORDS]()
        self.state64 = StaticTuple[UInt64, MAX_STATE64_WORDS]()
        self.buffer = StaticTuple[UInt8, MAX_BLOCK_BYTES]()
        self.buffer_len = 0
        self.total_len_lo = 0
        self.total_len_hi = 0
        self.blake2_last_node = False

    def copy(self) -> Self:
        """Return an independent value copy of all state and buffer bytes."""
        var result = Self()
        result.algorithm = self.algorithm
        result.is_xof = self.is_xof
        result.digest_size = self.digest_size
        result.block_size = self.block_size
        result.state32 = self.state32
        result.state64 = self.state64
        result.buffer = self.buffer
        result.buffer_len = self.buffer_len
        result.total_len_lo = self.total_len_lo
        result.total_len_hi = self.total_len_hi
        result.blake2_last_node = self.blake2_last_node
        return result^
