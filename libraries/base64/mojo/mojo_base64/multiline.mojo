"""Native Mojo multiline Base64 helpers (encodebytes/decodebytes)."""

from std.collections import List

from mojo_base64.base64 import _b64encode_append, b64decode
from mojo_base64.common import (
    allocate_output,
    checked_output_add,
    checked_output_mul,
    ceil_div,
)


comptime MAXLINESIZE: Int = 76
comptime MAXBINSIZE: Int = 57


def encodebytes(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes as 76-column Base64 lines with trailing newlines."""
    var length = len(data)
    if length == 0:
        return List[UInt8]()
    var chunks = ceil_div(length, MAXBINSIZE)
    var encoded_size = checked_output_mul(ceil_div(length, 3), 4)
    var out = allocate_output(checked_output_add(encoded_size, chunks))
    var offset = 0
    while offset < length:
        var end = offset + MAXBINSIZE
        if end > length:
            end = length
        _b64encode_append(out, data[offset:end], False, 0, 0)
        out.append(10)  # '\n'
        offset = end
    return out^


def decodebytes(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Decode a multiline permissive Base64 byte stream."""
    return b64decode(data)
