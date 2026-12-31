"""Private framed CLI for mojo_hashlib tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_hashlib import (
    Blake2bOptions,
    Blake2sOptions,
    Hash,
    algorithms_available,
    algorithms_guaranteed,
    blake2b,
    blake2s,
    new,
)


comptime MAX_FRAME_BYTES: Int = 64 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_HASH_ONESHOT: UInt8 = 1
comptime OP_HASH_INCREMENTAL: UInt8 = 2
comptime OP_ALGORITHMS: UInt8 = 3
comptime OP_METADATA: UInt8 = 4
comptime OP_GENERIC_ONESHOT: UInt8 = 5
comptime OP_GENERIC_INCREMENTAL: UInt8 = 6
comptime OP_COPY_BRANCH: UInt8 = 7

comptime SPEC_NAME: UInt8 = 0
comptime SPEC_BLAKE2B: UInt8 = 1
comptime SPEC_BLAKE2S: UInt8 = 2


def read_exact(mut fd: RawFileDescriptor, mut buffer: List[UInt8]) raises -> Int:
    var filled = 0
    var total = len(buffer)
    while filled < total:
        var view = Span(buffer)
        var count = fd.read_bytes(view[filled:])
        if count == 0:
            return filled
        filled += count
    return filled


def write_all(mut fd: RawFileDescriptor, payload: Span[UInt8, _]) raises:
    var offset = 0
    var total = len(payload)
    while offset < total:
        var end = offset + 4096
        if end > total:
            end = total
        fd.write_bytes(payload[offset:end])
        offset = end


def append_u32(mut out: List[UInt8], value: UInt32):
    out.append(UInt8((value >> 24) & 0xFF))
    out.append(UInt8((value >> 16) & 0xFF))
    out.append(UInt8((value >> 8) & 0xFF))
    out.append(UInt8(value & 0xFF))


def append_u64(mut out: List[UInt8], value: UInt64):
    for shift in range(7, -1, -1):
        out.append(UInt8((value >> UInt64(8 * shift)) & 0xFF))


def read_u8(view: Span[UInt8, _], mut offset: Int) raises -> UInt8:
    if offset >= len(view):
        raise Error("request: truncated u8")
    var value = view[offset]
    offset += 1
    return value


def read_u32(view: Span[UInt8, _], mut offset: Int) raises -> UInt32:
    if offset > len(view) or len(view) - offset < 4:
        raise Error("request: truncated u32")
    var value = (UInt32(view[offset]) << 24) | (UInt32(view[offset + 1]) << 16)
    value |= (UInt32(view[offset + 2]) << 8) | UInt32(view[offset + 3])
    offset += 4
    return value


def read_i64(view: Span[UInt8, _], mut offset: Int) raises -> Int:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("request: truncated i64")
    var bits: UInt64 = 0
    for _ in range(8):
        bits = (bits << 8) | UInt64(view[offset])
        offset += 1
    return Int(Int64(from_bits=bits))


def read_u64(view: Span[UInt8, _], mut offset: Int) raises -> UInt64:
    if offset > len(view) or len(view) - offset < 8:
        raise Error("request: truncated u64")
    var bits: UInt64 = 0
    for _ in range(8):
        bits = (bits << 8) | UInt64(view[offset])
        offset += 1
    return bits


def read_bytes(view: Span[UInt8, _], mut offset: Int) raises -> List[UInt8]:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated bytes")
    var result = List[UInt8](capacity=size)
    for _ in range(size):
        result.append(view[offset])
        offset += 1
    return result^


def read_chunks(view: Span[UInt8, _], mut offset: Int) raises -> List[List[UInt8]]:
    var count = Int(read_u32(view, offset))
    var chunks = List[List[UInt8]](capacity=count)
    for _ in range(count):
        chunks.append(read_bytes(view, offset))
    return chunks^


def write_frame(
    mut fd: RawFileDescriptor, status: UInt8, payload: Span[UInt8, _]
) raises:
    var frame = List[UInt8](capacity=9 + len(payload))
    append_u32(frame, UInt32(5 + len(payload)))
    frame.append(status)
    append_u32(frame, UInt32(len(payload)))
    for byte in payload:
        frame.append(byte)
    write_all(fd, Span(frame))


def send_ok(mut stdout: RawFileDescriptor, payload: List[UInt8]) raises:
    write_frame(stdout, STATUS_OK, Span(payload))


def send_error(mut stdout: RawFileDescriptor, message: String) raises:
    var payload = List[UInt8](capacity=message.byte_length())
    for byte in message.as_bytes():
        payload.append(byte)
    write_frame(stdout, STATUS_ERROR, Span(payload))


def read_frame(mut fd: RawFileDescriptor, mut body: List[UInt8]) raises -> Bool:
    var header = List[UInt8](capacity=4)
    for _ in range(4):
        header.append(0)
    var header_read = read_exact(fd, header)
    if header_read == 0:
        return False
    if header_read != 4:
        raise Error("framing error: truncated header")
    var view = Span(header)
    var header_offset = 0
    var length = Int(read_u32(view, header_offset))
    if length > MAX_FRAME_BYTES:
        raise Error("framing error: frame length exceeds limit")
    body = List[UInt8](capacity=length)
    for _ in range(length):
        body.append(0)
    if read_exact(fd, body) != length:
        raise Error("framing error: truncated body")
    return True


def read_hash_spec(view: Span[UInt8, _], mut cursor: Int) raises -> Hash:
    var kind = read_u8(view, cursor)
    if kind == SPEC_NAME:
        var name_bytes = read_bytes(view, cursor)
        var name = String(from_utf8=Span(name_bytes))
        return new(name)

    var digest_size = read_i64(view, cursor)
    var fanout = read_i64(view, cursor)
    var depth = read_i64(view, cursor)
    var leaf_size = read_i64(view, cursor)
    var node_offset = read_u64(view, cursor)
    var node_depth = read_i64(view, cursor)
    var inner_size = read_i64(view, cursor)
    var last_node = read_u8(view, cursor) != 0
    var key = read_bytes(view, cursor)
    var salt = read_bytes(view, cursor)
    var person = read_bytes(view, cursor)

    if kind == SPEC_BLAKE2B:
        var options = Blake2bOptions()
        options.digest_size = digest_size
        options.fanout = fanout
        options.depth = depth
        options.leaf_size = leaf_size
        options.node_offset = node_offset
        options.node_depth = node_depth
        options.inner_size = inner_size
        options.last_node = last_node
        options.set_key(Span(key))
        options.set_salt(Span(salt))
        options.set_person(Span(person))
        return blake2b(options)
    if kind == SPEC_BLAKE2S:
        var options = Blake2sOptions()
        options.digest_size = digest_size
        options.fanout = fanout
        options.depth = depth
        options.leaf_size = leaf_size
        options.node_offset = node_offset
        options.node_depth = node_depth
        options.inner_size = inner_size
        options.last_node = last_node
        options.set_key(Span(key))
        options.set_salt(Span(salt))
        options.set_person(Span(person))
        return blake2s(options)
    raise Error("request: unknown hash spec kind")


def append_digest_fields(
    mut payload: List[UInt8], h: Hash, mode: Int, length: Int
) raises:
    if mode == 1:
        var hex_text = h.hexdigest(length)
        var digest = h.digest(length)
        append_u32(payload, UInt32(len(digest)))
        for byte in digest:
            payload.append(byte)
        var hex_bytes = hex_text.as_bytes()
        append_u32(payload, UInt32(len(hex_bytes)))
        for byte in hex_bytes:
            payload.append(byte)
    else:
        var hex_text = h.hexdigest()
        var digest = h.digest()
        append_u32(payload, UInt32(len(digest)))
        for byte in digest:
            payload.append(byte)
        var hex_bytes = hex_text.as_bytes()
        append_u32(payload, UInt32(len(hex_bytes)))
        for byte in hex_bytes:
            payload.append(byte)


def send_metadata(mut stdout: RawFileDescriptor, h: Hash) raises:
    var payload = List[UInt8]()
    var name_bytes = h.name.as_bytes()
    append_u32(payload, UInt32(len(name_bytes)))
    for byte in name_bytes:
        payload.append(byte)
    append_u64(payload, UInt64(h.digest_size))
    append_u64(payload, UInt64(h.block_size))
    send_ok(stdout, payload)


def handle_algorithms(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var flag = read_u8(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var names = algorithms_guaranteed()
    if flag == 1:
        names = algorithms_available()
    elif flag != 0:
        raise Error("request: unknown algorithm list flag")
    var output = List[UInt8]()
    var first = True
    for name in names:
        if not first:
            output.append(10)
        first = False
        for byte in name.as_bytes():
            output.append(byte)
    send_ok(stdout, output)


def handle_metadata(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var h = read_hash_spec(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    send_metadata(stdout, h)


def handle_generic_hash(
    view: Span[UInt8, _],
    mut cursor: Int,
    mut stdout: RawFileDescriptor,
) raises:
    var h = read_hash_spec(view, cursor)
    var mode = read_u8(view, cursor)
    var length = read_i64(view, cursor)
    var chunks = read_chunks(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    if mode != 0 and mode != 1:
        raise Error("request: unknown hash mode")
    for chunk in chunks:
        h.update(Span(chunk))
    var payload = List[UInt8]()
    append_digest_fields(payload, h, Int(mode), length)
    send_ok(stdout, payload)


def handle_copy_branch(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var h = read_hash_spec(view, cursor)
    var mode = read_u8(view, cursor)
    var length = read_i64(view, cursor)
    var prefix = read_chunks(view, cursor)
    var left = read_chunks(view, cursor)
    var right = read_chunks(view, cursor)
    var reverse = read_u8(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    if mode != 0 and mode != 1:
        raise Error("request: unknown hash mode")
    for chunk in prefix:
        h.update(Span(chunk))
    var left_hash = h.copy()
    var right_hash = h.copy()
    for chunk in left:
        left_hash.update(Span(chunk))
    for chunk in right:
        right_hash.update(Span(chunk))
    var payload = List[UInt8]()
    if reverse == 0:
        append_digest_fields(payload, left_hash, Int(mode), length)
        append_digest_fields(payload, right_hash, Int(mode), length)
    else:
        append_digest_fields(payload, right_hash, Int(mode), length)
        append_digest_fields(payload, left_hash, Int(mode), length)
    send_ok(stdout, payload)


def handle_legacy_hash(
    view: Span[UInt8, _],
    mut cursor: Int,
    opcode: UInt8,
    mut stdout: RawFileDescriptor,
) raises:
    var mode = read_u8(view, cursor)
    var length = read_i64(view, cursor)
    var name_bytes = read_bytes(view, cursor)
    var name = String(from_utf8=Span(name_bytes))
    var chunks = read_chunks(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    if mode != 0 and mode != 1:
        raise Error("request: unknown hash mode")

    var h: Hash
    if opcode == OP_HASH_ONESHOT:
        if len(chunks) != 1:
            raise Error("request: one-shot hash requires one chunk")
        h = new(name, Span(chunks[0]))
    else:
        h = new(name)
        for chunk in chunks:
            h.update(Span(chunk))

    if mode == 1:
        send_ok(stdout, h.digest(length))
    else:
        send_ok(stdout, h.digest())


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    if opcode == OP_ALGORITHMS:
        handle_algorithms(view, cursor, stdout)
    elif opcode == OP_HASH_ONESHOT or opcode == OP_HASH_INCREMENTAL:
        handle_legacy_hash(view, cursor, opcode, stdout)
    elif opcode == OP_METADATA:
        handle_metadata(view, cursor, stdout)
    elif opcode == OP_GENERIC_ONESHOT or opcode == OP_GENERIC_INCREMENTAL:
        handle_generic_hash(view, cursor, stdout)
    elif opcode == OP_COPY_BRANCH:
        handle_copy_branch(view, cursor, stdout)
    else:
        raise Error("request: unknown opcode " + String(Int(opcode)))


def main() raises:
    var stdin = RawFileDescriptor(0)
    var stdout = RawFileDescriptor(1)
    while True:
        var body = List[UInt8]()
        try:
            if not read_frame(stdin, body):
                return
        except error:
            send_error(stdout, String(error))
            return
        try:
            handle_request(body, stdout)
        except error:
            send_error(stdout, String(error))
