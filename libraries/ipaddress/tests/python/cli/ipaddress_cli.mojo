"""Private framed CLI for mojo_ipaddress smoke tests (not public API)."""

from std.collections import List
from std.io import RawFileDescriptor

from mojo_ipaddress import (
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv4SubnetCursor,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
    IPv6SubnetCursor,
    IPAddress,
    IPInterface,
    IPNetwork,
    collapse_addresses,
    ip_address,
    ip_interface,
    ip_network,
    summarize_address_range,
    v4_int_to_packed,
    v6_int_to_packed,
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

# Differential-testing opcodes (added in Phase 3; ops 1-8 are unchanged).
comptime OP_ADDRESS_PARSE: UInt8 = 9
comptime OP_ADDRESS_EXPLODED: UInt8 = 10
comptime OP_ADDRESS_REVERSE: UInt8 = 11
comptime OP_ADDRESS_INT: UInt8 = 12
comptime OP_ADDRESS_PACKED: UInt8 = 13
comptime OP_ADDRESS_CMP: UInt8 = 14
comptime OP_ADDRESS_EMBEDDED: UInt8 = 15
comptime OP_NETWORK_PARSE: UInt8 = 16
comptime OP_NETWORK_TYPED: UInt8 = 17
comptime OP_NETWORK_HOSTS: UInt8 = 18
comptime OP_NETWORK_SUBNETS: UInt8 = 19
comptime OP_NETWORK_SUPERNET: UInt8 = 20
comptime OP_NETWORK_EXCLUDE: UInt8 = 21
comptime OP_NETWORK_RELATION: UInt8 = 22
comptime OP_NETWORK_CONTAINS: UInt8 = 23
comptime OP_NETWORK_CMP: UInt8 = 24
comptime OP_NETWORK_REVERSE: UInt8 = 25
comptime OP_NETWORK_EXPLODED: UInt8 = 26
comptime OP_INTERFACE_PARSE: UInt8 = 27
comptime OP_INTERFACE_IP: UInt8 = 28
comptime OP_INTERFACE_WITH: UInt8 = 29
comptime OP_INTERFACE_REVERSE: UInt8 = 30
comptime OP_INTERFACE_CMP: UInt8 = 31
comptime OP_SUMMARIZE_V: UInt8 = 32
comptime OP_COLLAPSE_V: UInt8 = 33
comptime OP_PACKED_V: UInt8 = 34
comptime OP_FACTORY_ADDRESS: UInt8 = 35
comptime OP_FACTORY_NETWORK: UInt8 = 36
comptime OP_FACTORY_INTERFACE: UInt8 = 37
comptime OP_TAGGED_CMP: UInt8 = 38
comptime OP_TAGGED_AS: UInt8 = 39
comptime OP_REPEAT: UInt8 = 40

comptime SENTINEL_PREFIX: Int = -9999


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


# ---------------------------------------------------------------------------
# Phase 3 differential helpers
# ---------------------------------------------------------------------------


def append_v4_address_fields(mut payload: List[UInt8], address: IPv4Address):
    append_field(payload, String("version"), String("4"))
    append_field(
        payload, String("max_prefixlen"), String(address.max_prefixlen())
    )
    append_field(payload, String("canonical"), address.to_string())
    append_field(payload, String("compressed"), address.compressed())
    append_field(payload, String("scope_present"), String("0"))
    append_field(payload, String("scope_id"), String(""))
    append_field(payload, String("to_int"), String(address.to_int()))
    append_field(payload, String("packed"), hex_of(Span(address.packed())))
    append_field(
        payload, String("flags"), String(flags_of(IPAddress(address)))
    )


def append_v6_address_fields(mut payload: List[UInt8], address: IPv6Address):
    append_field(payload, String("version"), String("6"))
    append_field(
        payload, String("max_prefixlen"), String(address.max_prefixlen())
    )
    append_field(payload, String("canonical"), address.to_string())
    append_field(payload, String("compressed"), address.compressed())
    var scope = address.scope_id()
    if scope is not None:
        append_field(payload, String("scope_present"), String("1"))
        append_field(payload, String("scope_id"), scope.value())
    else:
        append_field(payload, String("scope_present"), String("0"))
        append_field(payload, String("scope_id"), String(""))
    append_field(payload, String("to_int"), String(address.to_int()))
    append_field(payload, String("packed"), hex_of(Span(address.packed())))
    append_field(
        payload, String("flags"), String(flags_of(IPAddress(address)))
    )


def network_flags_of(network: IPv4Network) -> UInt32:
    var bits: UInt32 = 0
    if network.is_private():
        bits |= UInt32(1)
    if network.is_global():
        bits |= UInt32(2)
    if network.is_reserved():
        bits |= UInt32(4)
    if network.is_loopback():
        bits |= UInt32(8)
    if network.is_link_local():
        bits |= UInt32(16)
    if network.is_multicast():
        bits |= UInt32(32)
    if network.is_unspecified():
        bits |= UInt32(64)
    return bits


def network_flags_of(network: IPv6Network) -> UInt32:
    var bits: UInt32 = 0
    if network.is_private():
        bits |= UInt32(1)
    if network.is_global():
        bits |= UInt32(2)
    if network.is_reserved():
        bits |= UInt32(4)
    if network.is_loopback():
        bits |= UInt32(8)
    if network.is_link_local():
        bits |= UInt32(16)
    if network.is_multicast():
        bits |= UInt32(32)
    if network.is_unspecified():
        bits |= UInt32(64)
    if network.is_site_local():
        bits |= UInt32(128)
    return bits


def append_v4_network_fields(mut payload: List[UInt8], network: IPv4Network):
    append_field(payload, String("version"), String("4"))
    append_field(payload, String("max_prefixlen"), String("32"))
    append_field(payload, String("canonical"), network.to_string())
    append_field(
        payload,
        String("network_address"),
        network.network_address().to_string(),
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
    append_field(
        payload, String("flags"), String(network_flags_of(network))
    )


def append_v6_network_fields(mut payload: List[UInt8], network: IPv6Network):
    append_field(payload, String("version"), String("6"))
    append_field(payload, String("max_prefixlen"), String("128"))
    append_field(payload, String("canonical"), network.to_string())
    append_field(
        payload,
        String("network_address"),
        network.network_address().to_string(),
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
    append_field(
        payload, String("flags"), String(network_flags_of(network))
    )


def interface_flags_of(interface: IPv4Interface) -> UInt32:
    var bits: UInt32 = 0
    if interface.is_private():
        bits |= UInt32(1)
    if interface.is_global():
        bits |= UInt32(2)
    if interface.is_reserved():
        bits |= UInt32(4)
    if interface.is_loopback():
        bits |= UInt32(8)
    if interface.is_link_local():
        bits |= UInt32(16)
    if interface.is_multicast():
        bits |= UInt32(32)
    if interface.is_unspecified():
        bits |= UInt32(64)
    return bits


def interface_flags_of(interface: IPv6Interface) -> UInt32:
    var bits: UInt32 = 0
    if interface.is_private():
        bits |= UInt32(1)
    if interface.is_global():
        bits |= UInt32(2)
    if interface.is_reserved():
        bits |= UInt32(4)
    if interface.is_loopback():
        bits |= UInt32(8)
    if interface.is_link_local():
        bits |= UInt32(16)
    if interface.is_multicast():
        bits |= UInt32(32)
    if interface.is_unspecified():
        bits |= UInt32(64)
    if interface.is_site_local():
        bits |= UInt32(128)
    return bits


def append_v4_interface_fields(
    mut payload: List[UInt8], interface: IPv4Interface
):
    append_field(payload, String("version"), String("4"))
    append_field(
        payload, String("max_prefixlen"), String(interface.max_prefixlen())
    )
    append_field(payload, String("canonical"), interface.to_string())
    append_field(
        payload, String("network"), interface.network().to_string()
    )
    append_field(payload, String("netmask"), interface.netmask().to_string())
    append_field(
        payload, String("hostmask"), interface.hostmask().to_string()
    )
    append_field(payload, String("prefixlen"), String(interface.prefixlen()))
    append_field(payload, String("compressed"), interface.compressed())
    append_field(payload, String("exploded"), interface.exploded())
    append_field(payload, String("to_int"), String(interface.to_int()))
    append_field(payload, String("packed"), hex_of(Span(interface.packed())))
    append_field(payload, String("scope_present"), String("0"))
    append_field(payload, String("scope_id"), String(""))
    append_field(payload, String("ipv4_mapped_present"), String("0"))
    append_field(payload, String("ipv4_mapped"), String(""))
    append_field(payload, String("sixtofour_present"), String("0"))
    append_field(payload, String("sixtofour"), String(""))
    append_field(
        payload, String("flags"), String(interface_flags_of(interface))
    )


def append_v6_interface_fields(
    mut payload: List[UInt8], interface: IPv6Interface
):
    append_field(payload, String("version"), String("6"))
    append_field(
        payload, String("max_prefixlen"), String(interface.max_prefixlen())
    )
    append_field(payload, String("canonical"), interface.to_string())
    append_field(
        payload, String("network"), interface.network().to_string()
    )
    append_field(payload, String("netmask"), interface.netmask().to_string())
    append_field(
        payload, String("hostmask"), interface.hostmask().to_string()
    )
    append_field(payload, String("prefixlen"), String(interface.prefixlen()))
    append_field(payload, String("compressed"), interface.compressed())
    append_field(payload, String("exploded"), interface.exploded())
    append_field(payload, String("to_int"), String(interface.to_int()))
    append_field(payload, String("packed"), hex_of(Span(interface.packed())))
    var scope = interface.scope_id()
    if scope is not None:
        append_field(payload, String("scope_present"), String("1"))
        append_field(payload, String("scope_id"), scope.value())
    else:
        append_field(payload, String("scope_present"), String("0"))
        append_field(payload, String("scope_id"), String(""))
    var mapped = interface.ipv4_mapped()
    if mapped is not None:
        append_field(payload, String("ipv4_mapped_present"), String("1"))
        append_field(
            payload, String("ipv4_mapped"), mapped.value().to_string()
        )
    else:
        append_field(payload, String("ipv4_mapped_present"), String("0"))
        append_field(payload, String("ipv4_mapped"), String(""))
    var six = interface.sixtofour()
    if six is not None:
        append_field(payload, String("sixtofour_present"), String("1"))
        append_field(payload, String("sixtofour"), six.value().to_string())
    else:
        append_field(payload, String("sixtofour_present"), String("0"))
        append_field(payload, String("sixtofour"), String(""))
    append_field(
        payload, String("flags"), String(interface_flags_of(interface))
    )


def ipnetwork_flags_of(network: IPNetwork) -> UInt32:
    var bits: UInt32 = 0
    if network.is_private():
        bits |= UInt32(1)
    if network.is_global():
        bits |= UInt32(2)
    if network.is_reserved():
        bits |= UInt32(4)
    if network.is_loopback():
        bits |= UInt32(8)
    if network.is_link_local():
        bits |= UInt32(16)
    if network.is_multicast():
        bits |= UInt32(32)
    if network.is_unspecified():
        bits |= UInt32(64)
    if network.is_site_local():
        bits |= UInt32(128)
    return bits


def ipinterface_flags_of(interface: IPInterface) -> UInt32:
    var bits: UInt32 = 0
    if interface.is_private():
        bits |= UInt32(1)
    if interface.is_global():
        bits |= UInt32(2)
    if interface.is_reserved():
        bits |= UInt32(4)
    if interface.is_loopback():
        bits |= UInt32(8)
    if interface.is_link_local():
        bits |= UInt32(16)
    if interface.is_multicast():
        bits |= UInt32(32)
    if interface.is_unspecified():
        bits |= UInt32(64)
    if interface.is_site_local():
        bits |= UInt32(128)
    return bits


def read_packed(view: Span[UInt8, _], mut cursor: Int) raises -> List[UInt8]:
    var size = Int(read_u32(view, cursor))
    if size < 0 or size > len(view) - cursor:
        raise Error("request: truncated packed input")
    var buffer = List[UInt8](capacity=size)
    for _ in range(size):
        buffer.append(view[cursor])
        cursor += 1
    return buffer^


def handle_address_parse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var address = IPv4Address(text)
        append_v4_address_fields(payload, address)
    elif version == UInt8(6):
        var address = IPv6Address(text)
        append_v6_address_fields(payload, address)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_address_exploded(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var address = IPv4Address(text)
        append_field(payload, String("exploded"), address.exploded())
    elif version == UInt8(6):
        var address = IPv6Address(text)
        append_field(payload, String("exploded"), address.exploded())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_address_reverse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var address = IPv4Address(text)
        append_field(
            payload, String("reverse_pointer"), address.reverse_pointer()
        )
    elif version == UInt8(6):
        var address = IPv6Address(text)
        append_field(
            payload, String("reverse_pointer"), address.reverse_pointer()
        )
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_address_int(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var payload = List[UInt8]()
    if version == UInt8(4):
        if len(view) - cursor != 4:
            raise Error("request: expected 4 integer bytes")
        var value = UInt32(0)
        for _ in range(4):
            value = (value << 8) | UInt32(view[cursor])
            cursor += 1
        var address = IPv4Address(value)
        append_v4_address_fields(payload, address)
    elif version == UInt8(6):
        if len(view) - cursor != 16:
            raise Error("request: expected 16 integer bytes")
        var value = UInt128(0)
        for _ in range(16):
            value = (value << 8) | UInt128(view[cursor])
            cursor += 1
        var address = IPv6Address(value)
        append_v6_address_fields(payload, address)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_address_packed(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var buffer = read_packed(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var address = IPv4Address(Span(buffer))
        append_v4_address_fields(payload, address)
    elif version == UInt8(6):
        var address = IPv6Address(Span(buffer))
        append_v6_address_fields(payload, address)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def append_cmp_fields(mut payload: List[UInt8], eq: Bool, lt: Bool, gt: Bool, consistent: Bool):
    append_field(payload, String("eq"), bool_text(eq))
    append_field(payload, String("lt"), bool_text(lt))
    append_field(payload, String("gt"), bool_text(gt))
    append_field(payload, String("hash_consistent"), bool_text(consistent))


def handle_address_cmp(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var a_text = read_string(view, cursor)
    var b_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var a = IPv4Address(a_text)
        var b = IPv4Address(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    elif version == UInt8(6):
        var a = IPv6Address(a_text)
        var b = IPv6Address(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_address_embedded(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var address = IPv6Address(text)
    var payload = List[UInt8]()
    var scope = address.scope_id()
    if scope is not None:
        append_field(payload, String("scope_present"), String("1"))
        append_field(payload, String("scope_id"), scope.value())
    else:
        append_field(payload, String("scope_present"), String("0"))
        append_field(payload, String("scope_id"), String(""))
    var mapped = address.ipv4_mapped()
    if mapped is not None:
        append_field(payload, String("ipv4_mapped_present"), String("1"))
        append_field(
            payload, String("ipv4_mapped"), mapped.value().to_string()
        )
    else:
        append_field(payload, String("ipv4_mapped_present"), String("0"))
        append_field(payload, String("ipv4_mapped"), String(""))
    var six = address.sixtofour()
    if six is not None:
        append_field(payload, String("sixtofour_present"), String("1"))
        append_field(payload, String("sixtofour"), six.value().to_string())
    else:
        append_field(payload, String("sixtofour_present"), String("0"))
        append_field(payload, String("sixtofour"), String(""))
    var teredo = address.teredo()
    if teredo is not None:
        append_field(payload, String("teredo_present"), String("1"))
        append_field(
            payload,
            String("teredo_server"),
            teredo.value().server.to_string(),
        )
        append_field(
            payload,
            String("teredo_client"),
            teredo.value().client.to_string(),
        )
    else:
        append_field(payload, String("teredo_present"), String("0"))
        append_field(payload, String("teredo_server"), String(""))
        append_field(payload, String("teredo_client"), String(""))
    send_ok(stdout, payload)


def handle_network_parse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var strict = read_u8(view, cursor) != 0
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text, strict)
        append_v4_network_fields(payload, network)
    elif version == UInt8(6):
        var network = IPv6Network(text, strict)
        append_v6_network_fields(payload, network)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_typed(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var prefix = read_i64(view, cursor)
    var strict = read_u8(view, cursor) != 0
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(IPv4Address(text), prefix, strict)
        append_v4_network_fields(payload, network)
    elif version == UInt8(6):
        var network = IPv6Network(IPv6Address(text), prefix, strict)
        append_v6_network_fields(payload, network)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_hosts(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var limit = Int(read_u32(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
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
    elif version == UInt8(6):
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
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_subnets(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var new_prefix = read_i64(view, cursor)
    var limit = Int(read_u32(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text)
        if new_prefix == SENTINEL_PREFIX:
            append_v4_subnets(payload, network.subnets(), limit)
        else:
            append_v4_subnets(payload, network.subnets(Int(new_prefix)), limit)
    elif version == UInt8(6):
        var network = IPv6Network(text)
        if new_prefix == SENTINEL_PREFIX:
            append_v6_subnets(payload, network.subnets(), limit)
        else:
            append_v6_subnets(payload, network.subnets(Int(new_prefix)), limit)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_supernet(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var new_prefix = read_i64(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text)
        if new_prefix == SENTINEL_PREFIX:
            append_field(
                payload, String("network"), network.supernet().to_string()
            )
        else:
            append_field(
                payload,
                String("network"),
                network.supernet(Int(new_prefix)).to_string(),
            )
    elif version == UInt8(6):
        var network = IPv6Network(text)
        if new_prefix == SENTINEL_PREFIX:
            append_field(
                payload, String("network"), network.supernet().to_string()
            )
        else:
            append_field(
                payload,
                String("network"),
                network.supernet(Int(new_prefix)).to_string(),
            )
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_exclude(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var other_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text)
        var other = IPv4Network(other_text)
        var remaining = network.address_exclude(other)
        for item in remaining:
            append_line(payload, item.to_string())
    elif version == UInt8(6):
        var network = IPv6Network(text)
        var other = IPv6Network(other_text)
        var remaining = network.address_exclude(other)
        for item in remaining:
            append_line(payload, item.to_string())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_relation(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var a_text = read_string(view, cursor)
    var b_text = read_string(view, cursor)
    var relation = read_u8(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var a = IPv4Network(a_text)
        var b = IPv4Network(b_text)
        if relation == UInt8(0):
            append_field(payload, String("result"), bool_text(a.overlaps(b)))
        elif relation == UInt8(1):
            append_field(payload, String("result"), bool_text(a.subnet_of(b)))
        elif relation == UInt8(2):
            append_field(payload, String("result"), bool_text(a.supernet_of(b)))
        else:
            raise Error("request: unsupported relation")
    elif version == UInt8(6):
        var a = IPv6Network(a_text)
        var b = IPv6Network(b_text)
        if relation == UInt8(0):
            append_field(payload, String("result"), bool_text(a.overlaps(b)))
        elif relation == UInt8(1):
            append_field(payload, String("result"), bool_text(a.subnet_of(b)))
        elif relation == UInt8(2):
            append_field(payload, String("result"), bool_text(a.supernet_of(b)))
        else:
            raise Error("request: unsupported relation")
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_contains(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var network_text = read_string(view, cursor)
    var address_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(network_text)
        var address = IPv4Address(address_text)
        append_field(payload, String("contains"), bool_text(address in network))
    elif version == UInt8(6):
        var network = IPv6Network(network_text)
        var address = IPv6Address(address_text)
        append_field(payload, String("contains"), bool_text(address in network))
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_cmp(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var a_text = read_string(view, cursor)
    var b_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var a = IPv4Network(a_text)
        var b = IPv4Network(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    elif version == UInt8(6):
        var a = IPv6Network(a_text)
        var b = IPv6Network(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_reverse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text)
        append_field(
            payload, String("reverse_pointer"), network.reverse_pointer()
        )
    elif version == UInt8(6):
        var network = IPv6Network(text)
        append_field(
            payload, String("reverse_pointer"), network.reverse_pointer()
        )
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_network_exploded(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var network = IPv4Network(text)
        append_field(payload, String("exploded"), network.exploded())
    elif version == UInt8(6):
        var network = IPv6Network(text)
        append_field(payload, String("exploded"), network.exploded())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_interface_parse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var interface = IPv4Interface(text)
        append_v4_interface_fields(payload, interface)
    elif version == UInt8(6):
        var interface = IPv6Interface(text)
        append_v6_interface_fields(payload, interface)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_interface_ip(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var interface = IPv4Interface(text)
        append_field(payload, String("ip"), interface.ip().to_string())
    elif version == UInt8(6):
        var interface = IPv6Interface(text)
        append_field(payload, String("ip"), interface.ip().to_string())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_interface_with(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var interface = IPv4Interface(text)
        append_field(
            payload, String("with_prefixlen"), interface.with_prefixlen()
        )
        append_field(payload, String("with_netmask"), interface.with_netmask())
        append_field(
            payload, String("with_hostmask"), interface.with_hostmask()
        )
    elif version == UInt8(6):
        var interface = IPv6Interface(text)
        append_field(
            payload, String("with_prefixlen"), interface.with_prefixlen()
        )
        append_field(payload, String("with_netmask"), interface.with_netmask())
        append_field(
            payload, String("with_hostmask"), interface.with_hostmask()
        )
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_interface_reverse(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var interface = IPv4Interface(text)
        append_field(
            payload, String("reverse_pointer"), interface.reverse_pointer()
        )
    elif version == UInt8(6):
        var interface = IPv6Interface(text)
        append_field(
            payload, String("reverse_pointer"), interface.reverse_pointer()
        )
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_interface_cmp(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var a_text = read_string(view, cursor)
    var b_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var a = IPv4Interface(a_text)
        var b = IPv4Interface(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    elif version == UInt8(6):
        var a = IPv6Interface(a_text)
        var b = IPv6Interface(b_text)
        var consistent = True
        if a == b:
            consistent = a.__hash__() == b.__hash__()
        append_cmp_fields(payload, a == b, a < b, b < a, consistent)
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_summarize_v(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var first_text = read_string(view, cursor)
    var last_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var networks = summarize_address_range(
            IPv4Address(first_text), IPv4Address(last_text)
        )
        for network in networks:
            append_line(payload, network.to_string())
    elif version == UInt8(6):
        var networks = summarize_address_range(
            IPv6Address(first_text), IPv6Address(last_text)
        )
        for network in networks:
            append_line(payload, network.to_string())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_collapse_v(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var count = Int(read_u32(view, cursor))
    var texts = List[String](capacity=count)
    for _ in range(count):
        texts.append(read_string(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if version == UInt8(4):
        var networks = List[IPv4Network]()
        for text in texts:
            networks.append(IPv4Network(text))
        var collapsed = collapse_addresses(networks)
        for network in collapsed:
            append_line(payload, network.to_string())
    elif version == UInt8(6):
        var networks = List[IPv6Network]()
        for text in texts:
            networks.append(IPv6Network(text))
        var collapsed = collapse_addresses(networks)
        for network in collapsed:
            append_line(payload, network.to_string())
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_packed_v(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var version = read_u8(view, cursor)
    var payload = List[UInt8]()
    if version == UInt8(4):
        if len(view) - cursor != 4:
            raise Error("request: expected 4 integer bytes")
        var value = UInt32(0)
        for _ in range(4):
            value = (value << 8) | UInt32(view[cursor])
            cursor += 1
        var packed = v4_int_to_packed(value)
        append_field(payload, String("packed"), hex_of(Span(packed)))
    elif version == UInt8(6):
        if len(view) - cursor != 16:
            raise Error("request: expected 16 integer bytes")
        var value = UInt128(0)
        for _ in range(16):
            value = (value << 8) | UInt128(view[cursor])
            cursor += 1
        var packed = v6_int_to_packed(value)
        append_field(payload, String("packed"), hex_of(Span(packed)))
    else:
        raise Error("request: unsupported version")
    send_ok(stdout, payload)


def handle_factory_address(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var address = ip_address(text)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(address.version()))
    append_field(payload, String("canonical"), address.to_string())
    append_field(payload, String("packed"), hex_of(Span(address.packed())))
    append_field(
        payload, String("flags"), String(flags_of(address))
    )
    send_ok(stdout, payload)


def handle_factory_network(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    var strict = read_u8(view, cursor) != 0
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var network = ip_network(text, strict)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(network.version()))
    append_field(payload, String("canonical"), network.to_string())
    append_field(
        payload,
        String("network_address"),
        network.network_address().to_string(),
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
    append_field(
        payload, String("flags"), String(ipnetwork_flags_of(network))
    )
    send_ok(stdout, payload)


def handle_factory_interface(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var interface = ip_interface(text)
    var payload = List[UInt8]()
    append_field(payload, String("version"), String(interface.version()))
    append_field(payload, String("canonical"), interface.to_string())
    append_field(
        payload, String("network"), interface.network().to_string()
    )
    append_field(payload, String("netmask"), interface.netmask().to_string())
    append_field(
        payload, String("hostmask"), interface.hostmask().to_string()
    )
    append_field(payload, String("prefixlen"), String(interface.prefixlen()))
    append_field(payload, String("compressed"), interface.compressed())
    append_field(payload, String("exploded"), interface.exploded())
    append_field(
        payload, String("flags"), String(ipinterface_flags_of(interface))
    )
    send_ok(stdout, payload)


def append_tagged_cmp_address(
    mut payload: List[UInt8], a_text: String, b_text: String
) raises:
    var a = ip_address(a_text)
    var b = ip_address(b_text)
    append_field(payload, String("eq"), bool_text(a == b))
    append_field(payload, String("lt"), bool_text(a < b))
    append_field(payload, String("gt"), bool_text(b < a))
    append_field(payload, String("a_version"), String(a.version()))
    append_field(payload, String("b_version"), String(b.version()))


def append_tagged_cmp_network(
    mut payload: List[UInt8], a_text: String, b_text: String
) raises:
    var a = ip_network(a_text)
    var b = ip_network(b_text)
    append_field(payload, String("eq"), bool_text(a == b))
    append_field(payload, String("lt"), bool_text(a < b))
    append_field(payload, String("gt"), bool_text(b < a))
    append_field(payload, String("a_version"), String(a.version()))
    append_field(payload, String("b_version"), String(b.version()))


def append_tagged_cmp_interface(
    mut payload: List[UInt8], a_text: String, b_text: String
) raises:
    var a = ip_interface(a_text)
    var b = ip_interface(b_text)
    append_field(payload, String("eq"), bool_text(a == b))
    append_field(payload, String("lt"), bool_text(a < b))
    append_field(payload, String("gt"), bool_text(b < a))
    append_field(payload, String("a_version"), String(a.version()))
    append_field(payload, String("b_version"), String(b.version()))


def handle_tagged_cmp(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var kind = read_u8(view, cursor)
    var a_text = read_string(view, cursor)
    var b_text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if kind == UInt8(0):
        append_tagged_cmp_address(payload, a_text, b_text)
    elif kind == UInt8(1):
        append_tagged_cmp_network(payload, a_text, b_text)
    elif kind == UInt8(2):
        append_tagged_cmp_interface(payload, a_text, b_text)
    else:
        raise Error("request: unsupported kind")
    send_ok(stdout, payload)


def append_as_fields(mut payload: List[UInt8], version: Int, has_v4: Bool, v4_text: String, has_v6: Bool, v6_text: String):
    append_field(payload, String("version"), String(version))
    append_field(payload, String("as_ipv4_present"), bool_text(has_v4))
    append_field(payload, String("as_ipv4"), v4_text)
    append_field(payload, String("as_ipv6_present"), bool_text(has_v6))
    append_field(payload, String("as_ipv6"), v6_text)


def handle_tagged_as(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var kind = read_u8(view, cursor)
    var text = read_string(view, cursor)
    if cursor != len(view):
        raise Error("request: trailing bytes")
    var payload = List[UInt8]()
    if kind == UInt8(0):
        var wrapped = ip_address(text)
        var v4 = wrapped.as_ipv4()
        var v6 = wrapped.as_ipv6()
        if v4 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                True,
                v4.value().to_string(),
                False,
                String(""),
            )
        elif v6 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                False,
                String(""),
                True,
                v6.value().to_string(),
            )
        else:
            raise Error("request: tagged address had no family")
    elif kind == UInt8(1):
        var wrapped = ip_network(text)
        var v4 = wrapped.as_ipv4()
        var v6 = wrapped.as_ipv6()
        if v4 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                True,
                v4.value().to_string(),
                False,
                String(""),
            )
        elif v6 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                False,
                String(""),
                True,
                v6.value().to_string(),
            )
        else:
            raise Error("request: tagged network had no family")
    elif kind == UInt8(2):
        var wrapped = ip_interface(text)
        var v4 = wrapped.as_ipv4()
        var v6 = wrapped.as_ipv6()
        if v4 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                True,
                v4.value().to_string(),
                False,
                String(""),
            )
        elif v6 is not None:
            append_as_fields(
                payload,
                wrapped.version(),
                False,
                String(""),
                True,
                v6.value().to_string(),
            )
        else:
            raise Error("request: tagged interface had no family")
    else:
        raise Error("request: unsupported kind")
    send_ok(stdout, payload)


def handle_repeat(
    view: Span[UInt8, _], mut cursor: Int, mut stdout: RawFileDescriptor
) raises:
    var subject = read_u8(view, cursor)
    var version = read_u8(view, cursor)
    var text = read_string(view, cursor)
    var count = Int(read_u32(view, cursor))
    if cursor != len(view):
        raise Error("request: trailing bytes")
    if count < 1:
        raise Error("request: count must be positive")
    var payload = List[UInt8]()
    var canonical = String("")
    var stable = True
    if subject == UInt8(0):
        if version == UInt8(4):
            var first = IPv4Address(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv4Address(text)
                if item.to_string() != canonical:
                    stable = False
        elif version == UInt8(6):
            var first = IPv6Address(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv6Address(text)
                if item.to_string() != canonical:
                    stable = False
        else:
            raise Error("request: unsupported version")
    elif subject == UInt8(1):
        if version == UInt8(4):
            var first = IPv4Network(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv4Network(text)
                if item.to_string() != canonical:
                    stable = False
        elif version == UInt8(6):
            var first = IPv6Network(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv6Network(text)
                if item.to_string() != canonical:
                    stable = False
        else:
            raise Error("request: unsupported version")
    elif subject == UInt8(2):
        if version == UInt8(4):
            var first = IPv4Interface(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv4Interface(text)
                if item.to_string() != canonical:
                    stable = False
        elif version == UInt8(6):
            var first = IPv6Interface(text)
            canonical = first.to_string()
            for _ in range(count - 1):
                var item = IPv6Interface(text)
                if item.to_string() != canonical:
                    stable = False
        else:
            raise Error("request: unsupported version")
    else:
        raise Error("request: unsupported subject")
    append_field(payload, String("canonical"), canonical)
    append_field(payload, String("stable"), bool_text(stable))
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
    elif opcode == OP_ADDRESS_PARSE:
        handle_address_parse(view, cursor, stdout)
    elif opcode == OP_ADDRESS_EXPLODED:
        handle_address_exploded(view, cursor, stdout)
    elif opcode == OP_ADDRESS_REVERSE:
        handle_address_reverse(view, cursor, stdout)
    elif opcode == OP_ADDRESS_INT:
        handle_address_int(view, cursor, stdout)
    elif opcode == OP_ADDRESS_PACKED:
        handle_address_packed(view, cursor, stdout)
    elif opcode == OP_ADDRESS_CMP:
        handle_address_cmp(view, cursor, stdout)
    elif opcode == OP_ADDRESS_EMBEDDED:
        handle_address_embedded(view, cursor, stdout)
    elif opcode == OP_NETWORK_PARSE:
        handle_network_parse(view, cursor, stdout)
    elif opcode == OP_NETWORK_TYPED:
        handle_network_typed(view, cursor, stdout)
    elif opcode == OP_NETWORK_HOSTS:
        handle_network_hosts(view, cursor, stdout)
    elif opcode == OP_NETWORK_SUBNETS:
        handle_network_subnets(view, cursor, stdout)
    elif opcode == OP_NETWORK_SUPERNET:
        handle_network_supernet(view, cursor, stdout)
    elif opcode == OP_NETWORK_EXCLUDE:
        handle_network_exclude(view, cursor, stdout)
    elif opcode == OP_NETWORK_RELATION:
        handle_network_relation(view, cursor, stdout)
    elif opcode == OP_NETWORK_CONTAINS:
        handle_network_contains(view, cursor, stdout)
    elif opcode == OP_NETWORK_CMP:
        handle_network_cmp(view, cursor, stdout)
    elif opcode == OP_NETWORK_REVERSE:
        handle_network_reverse(view, cursor, stdout)
    elif opcode == OP_NETWORK_EXPLODED:
        handle_network_exploded(view, cursor, stdout)
    elif opcode == OP_INTERFACE_PARSE:
        handle_interface_parse(view, cursor, stdout)
    elif opcode == OP_INTERFACE_IP:
        handle_interface_ip(view, cursor, stdout)
    elif opcode == OP_INTERFACE_WITH:
        handle_interface_with(view, cursor, stdout)
    elif opcode == OP_INTERFACE_REVERSE:
        handle_interface_reverse(view, cursor, stdout)
    elif opcode == OP_INTERFACE_CMP:
        handle_interface_cmp(view, cursor, stdout)
    elif opcode == OP_SUMMARIZE_V:
        handle_summarize_v(view, cursor, stdout)
    elif opcode == OP_COLLAPSE_V:
        handle_collapse_v(view, cursor, stdout)
    elif opcode == OP_PACKED_V:
        handle_packed_v(view, cursor, stdout)
    elif opcode == OP_FACTORY_ADDRESS:
        handle_factory_address(view, cursor, stdout)
    elif opcode == OP_FACTORY_NETWORK:
        handle_factory_network(view, cursor, stdout)
    elif opcode == OP_FACTORY_INTERFACE:
        handle_factory_interface(view, cursor, stdout)
    elif opcode == OP_TAGGED_CMP:
        handle_tagged_cmp(view, cursor, stdout)
    elif opcode == OP_TAGGED_AS:
        handle_tagged_as(view, cursor, stdout)
    elif opcode == OP_REPEAT:
        handle_repeat(view, cursor, stdout)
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
