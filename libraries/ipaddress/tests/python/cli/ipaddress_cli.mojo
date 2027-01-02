"""Private framed CLI for mojo_ipaddress smoke tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv4SubnetCursor,
    IPv6Address,
    IPv6Network,
    IPv6SubnetCursor,
    IPAddress,
    collapse_addresses,
    ip_address,
    ip_interface,
    ip_network,
    summarize_address_range,
)


comptime MAX_FRAME_BYTES: Int = 16 * 1024 * 1024
comptime STATUS_OK: UInt8 = 0
comptime STATUS_ERROR: UInt8 = 1

comptime OP_ADDRESS: UInt8 = 1
comptime OP_NETWORK: UInt8 = 2
comptime OP_CONTAINS: UInt8 = 3
comptime OP_SUBNETS: UInt8 = 4
comptime OP_HOSTS: UInt8 = 5
comptime OP_SUMMARIZE: UInt8 = 6
comptime OP_COLLAPSE: UInt8 = 7
comptime OP_INTERFACE: UInt8 = 8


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


def read_string(view: Span[UInt8, _], mut offset: Int) raises -> String:
    var size = Int(read_u32(view, offset))
    if offset > len(view) or size > len(view) - offset:
        raise Error("request: truncated string")
    var buffer = List[UInt8](capacity=size)
    for _ in range(size):
        buffer.append(view[offset])
        offset += 1
    return String(from_utf8=Span(buffer))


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


def hex_of(data: Span[UInt8, _]) -> String:
    var chars = List[UInt8](capacity=2 * len(data))
    for byte in data:
        var high = Int(byte >> 4)
        var low = Int(byte & 15)
        chars.append(UInt8(48 + high) if high < 10 else UInt8(87 + high))
        chars.append(UInt8(48 + low) if low < 10 else UInt8(87 + low))
    return String(unsafe_from_utf8=Span(chars))


def append_line(mut payload: List[UInt8], text: String):
    for byte in text.as_bytes():
        payload.append(byte)
    payload.append(10)


def append_field(mut payload: List[UInt8], key: String, value: String):
    append_line(payload, key + String("=") + value)


def bool_text(value: Bool) -> String:
    return String("1") if value else String("0")


def flags_of(address: IPAddress) -> UInt32:
    var bits: UInt32 = 0
    if address.is_private():
        bits |= UInt32(1)
    if address.is_global():
        bits |= UInt32(2)
    if address.is_reserved():
        bits |= UInt32(4)
    if address.is_loopback():
        bits |= UInt32(8)
    if address.is_link_local():
        bits |= UInt32(16)
    if address.is_multicast():
        bits |= UInt32(32)
    if address.is_unspecified():
        bits |= UInt32(64)
    if address.is_site_local():
        bits |= UInt32(128)
    return bits


def network_flags(network: IPAddress) -> UInt32:
    return flags_of(network)


def has_colon(text: String) -> Bool:
    for byte in text.as_bytes():
        if byte == UInt8(58):
            return True
    return False


def handle_address(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var address = ip_address(text)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(address.version()))
    append_field(payload, String("canonical"), address.to_string())
    append_field(payload, String("compressed"), address.compressed())
    append_field(payload, String("exploded"), address.exploded())
    append_field(payload, String("packed"), hex_of(Span(address.packed())))
    append_field(payload, String("reverse"), address.reverse_pointer())
    append_field(payload, String("flags"), String(flags_of(address)))
    send_ok(stdout, payload)


def handle_network(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    var strict = read_u8(view, cursor) != 0
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var network = ip_network(text, strict)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(network.version()))
    append_field(payload, String("str"), network.to_string())
    append_field(
        payload, String("network_address"), network.network_address().to_string()
    )
    append_field(
        payload,
        String("broadcast_address"),
        network.broadcast_address().to_string(),
    )
    append_field(payload, String("netmask"), network.netmask().to_string())
    append_field(payload, String("hostmask"), network.hostmask().to_string())
    append_field(payload, String("prefixlen"), String(network.prefixlen()))
    append_field(
        payload, String("num_addresses"), String(network.num_addresses())
    )
    append_field(
        payload, String("with_prefixlen"), network.with_prefixlen()
    )
    append_field(payload, String("with_netmask"), network.with_netmask())
    append_field(payload, String("with_hostmask"), network.with_hostmask())
    append_field(payload, String("compressed"), network.compressed())
    append_field(payload, String("exploded"), network.exploded())
    var origin = ip_address(network.network_address().to_string())
    append_field(payload, String("flags"), String(flags_of(origin)))
    send_ok(stdout, payload)


def handle_contains(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var network_text = read_string(view, cursor)
    var address_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if has_colon(network_text):
        var network = IPv6Network(network_text)
        var address = IPv6Address(address_text)
        append_field(payload, String("contains"), bool_text(address in network))
    else:
        var network = IPv4Network(network_text)
        var address = IPv4Address(address_text)
        append_field(payload, String("contains"), bool_text(address in network))
    send_ok(stdout, payload)


def append_v4_subnets(
    mut payload: List[UInt8],
    start: IPv4SubnetCursor,
    limit: Int,
):
    var cursor = start.copy()
    var count = 0
    while count < limit:
        var finished = False
        try:
            var item = cursor.__next__()
            append_line(payload, item.to_string())
            count += 1
        except:
            finished = True
        if finished:
            break


def append_v6_subnets(
    mut payload: List[UInt8],
    start: IPv6SubnetCursor,
    limit: Int,
):
    var cursor = start.copy()
    var count = 0
    while count < limit:
        var finished = False
        try:
            var item = cursor.__next__()
            append_line(payload, item.to_string())
            count += 1
        except:
            finished = True
        if finished:
            break


def handle_subnets(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    var new_prefix = read_i64(view, cursor)
    var limit = Int(read_u32(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if has_colon(text):
        var network = IPv6Network(text)
        if new_prefix < 0:
            append_v6_subnets(payload, network.subnets(), limit)
        else:
            append_v6_subnets(payload, network.subnets(Int(new_prefix)), limit)
    else:
        var network = IPv4Network(text)
        if new_prefix < 0:
            append_v4_subnets(payload, network.subnets(), limit)
        else:
            append_v4_subnets(payload, network.subnets(Int(new_prefix)), limit)
    send_ok(stdout, payload)


def handle_hosts(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    var limit = Int(read_u32(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if has_colon(text):
        var network = IPv6Network(text)
        var host_cursor = network.hosts()
        var count = 0
        while count < limit:
            var finished = False
            try:
                var host = host_cursor.__next__()
                append_line(payload, host.to_string())
                count += 1
            except:
                finished = True
            if finished:
                break
    else:
        var network = IPv4Network(text)
        var host_cursor = network.hosts()
        var count = 0
        while count < limit:
            var finished = False
            try:
                var host = host_cursor.__next__()
                append_line(payload, host.to_string())
                count += 1
            except:
                finished = True
            if finished:
                break
    send_ok(stdout, payload)


def handle_summarize(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var first_text = read_string(view, cursor)
    var last_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if has_colon(first_text):
        var networks = summarize_address_range(
            IPv6Address(first_text), IPv6Address(last_text)
        )
        for network in networks:
            append_line(payload, network.to_string())
    else:
        var networks = summarize_address_range(
            IPv4Address(first_text), IPv4Address(last_text)
        )
        for network in networks:
            append_line(payload, network.to_string())
    send_ok(stdout, payload)


def handle_collapse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var count = Int(read_u32(view, cursor))
    var texts = List[String](capacity=count)
    for _ in range(count):
        texts.append(read_string(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if count == 0:
        send_ok(stdout, payload)
        return
    if has_colon(texts[0]):
        var networks = List[IPv6Network]()
        for text in texts:
            networks.append(IPv6Network(text))
        var collapsed = collapse_addresses(networks)
        for network in collapsed:
            append_line(payload, network.to_string())
    else:
        var networks = List[IPv4Network]()
        for text in texts:
            networks.append(IPv4Network(text))
        var collapsed = collapse_addresses(networks)
        for network in collapsed:
            append_line(payload, network.to_string())
    send_ok(stdout, payload)


def handle_interface(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var interface = ip_interface(text)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(interface.version()))
    append_field(payload, String("str"), interface.to_string())
    append_field(payload, String("ip"), interface.ip().to_string())
    append_field(payload, String("network"), interface.network().to_string())
    append_field(payload, String("netmask"), interface.netmask().to_string())
    append_field(payload, String("hostmask"), interface.hostmask().to_string())
    append_field(
        payload, String("prefixlen"), String(interface.prefixlen())
    )
    append_field(
        payload, String("with_prefixlen"), interface.with_prefixlen()
    )
    append_field(payload, String("with_netmask"), interface.with_netmask())
    append_field(payload, String("with_hostmask"), interface.with_hostmask())
    append_field(payload, String("compressed"), interface.compressed())
    append_field(payload, String("exploded"), interface.exploded())
    append_field(
        payload, String("flags"), String(flags_of(interface.ip()))
    )
    send_ok(stdout, payload)


def handle_request(mut body: List[UInt8], mut stdout: RawFileDescriptor) raises:
    if len(body) == 0:
        raise Error("request: empty body")
    var view = Span(body)
    var cursor = 0
    var opcode = read_u8(view, cursor)
    if opcode == OP_ADDRESS:
        handle_address(view, cursor, stdout)
    elif opcode == OP_NETWORK:
        handle_network(view, cursor, stdout)
    elif opcode == OP_CONTAINS:
        handle_contains(view, cursor, stdout)
    elif opcode == OP_SUBNETS:
        handle_subnets(view, cursor, stdout)
    elif opcode == OP_HOSTS:
        handle_hosts(view, cursor, stdout)
    elif opcode == OP_SUMMARIZE:
        handle_summarize(view, cursor, stdout)
    elif opcode == OP_COLLAPSE:
        handle_collapse(view, cursor, stdout)
    elif opcode == OP_INTERFACE:
        handle_interface(view, cursor, stdout)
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
