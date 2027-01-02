"""Native IPv4/IPv6 network types, lazy cursors, and the tagged IPNetwork."""

from std.collections import List, Optional
from std.io import Writable, Writer

from mojo_ipaddress.address import IPAddress
from mojo_ipaddress.classification import (
    ipv4_is_link_local,
    ipv4_is_loopback,
    ipv4_is_multicast,
    ipv4_is_reserved,
    ipv4_is_unspecified,
    ipv4_network_is_global,
    ipv4_network_is_private,
    ipv6_is_link_local,
    ipv6_is_loopback,
    ipv6_is_multicast,
    ipv6_is_reserved,
    ipv6_is_site_local,
    ipv6_is_unspecified,
    ipv6_network_is_global,
    ipv6_network_is_private,
)
from mojo_ipaddress.common import (
    ASCII_COLON,
    ASCII_DOT,
    ASCII_SLASH,
    FAMILY_IPV4,
    FAMILY_IPV6,
    IPV4LENGTH,
    IPV6LENGTH,
    append_int_decimal,
    append_text,
    ascii_from_buffer,
    check_v4_prefix,
    check_v6_prefix,
    v4_host_mask,
    v4_mask,
    v6_host_mask,
    v6_mask,
)
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.ipv6 import (
    IPv6Address,
    compressed_address_string,
    exploded_address_string,
    reverse_pointer_string,
)
from mojo_ipaddress.parsing import (
    parse_ipv4_mask_prefix,
    parse_ipv6_mask_prefix,
    split_cidr,
)


# ---------------------------------------------------------------------------
# Cursors (lazy iteration without materialising addresses or subnets)
# ---------------------------------------------------------------------------


struct IPv4HostCursor(Copyable, Movable):
    """Lazy iterator over inclusive IPv4 host range ``[start, end]``."""

    var _current: UInt64
    var _end: UInt64
    var _done: Bool

    def __init__(out self, start: UInt64, end: UInt64):
        self._current = start
        self._end = end
        self._done = start > end

    def __iter__(self) -> Self:
        return self.copy()

    def __next__(mut self) raises -> IPv4Address:
        if self._done:
            raise StopIteration()
        var value = UInt32(self._current)
        if self._current >= self._end:
            self._done = True
        else:
            self._current += 1
        return IPv4Address(value)


struct IPv4SubnetCursor(Copyable, Movable):
    """Lazy iterator over the subnets of an IPv4 network."""

    var _current: UInt64
    var _step: UInt64
    var _remaining: UInt64
    var _prefix: Int

    def __init__(
        out self,
        start: UInt64,
        step: UInt64,
        count: UInt64,
        prefix: Int,
    ):
        self._current = start
        self._step = step
        self._remaining = count
        self._prefix = prefix

    def __iter__(self) -> Self:
        return self.copy()

    def __next__(mut self) raises -> IPv4Network:
        if self._remaining == 0:
            raise StopIteration()
        var value = UInt32(self._current)
        self._current += self._step
        self._remaining -= 1
        return _make_v4_network(value, self._prefix)


struct IPv6HostCursor(Copyable, Movable):
    """Lazy iterator over inclusive IPv6 host range ``[start, end]``."""

    var _current: UInt256
    var _end: UInt256
    var _done: Bool

    def __init__(out self, start: UInt256, end: UInt256):
        self._current = start
        self._end = end
        self._done = start > end

    def __iter__(self) -> Self:
        return self.copy()

    def __next__(mut self) raises -> IPv6Address:
        if self._done:
            raise StopIteration()
        var value = UInt128(self._current)
        if self._current >= self._end:
            self._done = True
        else:
            self._current += 1
        return IPv6Address(value)


struct IPv6SubnetCursor(Copyable, Movable):
    """Lazy iterator over the subnets of an IPv6 network."""

    var _current: UInt256
    var _step: UInt256
    var _remaining: UInt256
    var _prefix: Int

    def __init__(
        out self,
        start: UInt256,
        step: UInt256,
        count: UInt256,
        prefix: Int,
    ):
        self._current = start
        self._step = step
        self._remaining = count
        self._prefix = prefix

    def __iter__(self) -> Self:
        return self.copy()

    def __next__(mut self) raises -> IPv6Network:
        if self._remaining == 0:
            raise StopIteration()
        var value = UInt128(self._current)
        self._current += self._step
        self._remaining -= 1
        return _make_v6_network(value, self._prefix)


# ---------------------------------------------------------------------------
# IPv4Network
# ---------------------------------------------------------------------------


struct IPv4Network(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 network identified by its network address and prefix length."""

    var _address: IPv4Address
    var _prefixlen: Int

    def __init__(out self, *, _raw_value: UInt32, _raw_prefix: Int):
        self._address = IPv4Address(_raw_value)
        self._prefixlen = _raw_prefix

    def __init__(
        out self,
        address: IPv4Address,
        prefix: Int = IPV4LENGTH,
        strict: Bool = True,
    ) raises:
        var normalized = _build_v4_network(address, prefix, strict)
        self._address = normalized._address.copy()
        self._prefixlen = normalized._prefixlen

    def __init__(out self, text: String, strict: Bool = True) raises:
        var parts = split_cidr(text)
        var address = IPv4Address(parts.address)
        var prefix = IPV4LENGTH
        if parts.mask is not None:
            prefix = parse_ipv4_mask_prefix(parts.mask.value())
        var normalized = _build_v4_network(address, prefix, strict)
        self._address = normalized._address.copy()
        self._prefixlen = normalized._prefixlen

    def _broadcast_value(self) -> UInt32:
        return self._address.to_int() | v4_host_mask(self._prefixlen)

    def _first_half(self) -> IPv4Network:
        return _make_v4_network(self._address.to_int(), self._prefixlen + 1)

    def _second_half(self) -> IPv4Network:
        var new_prefix = self._prefixlen + 1
        var step = UInt32(1) << UInt32(IPV4LENGTH - new_prefix)
        return _make_v4_network(self._address.to_int() | step, new_prefix)

    def _subnet_cursor(self, new_prefix: Int) -> IPv4SubnetCursor:
        var count = UInt64(1) << UInt64(new_prefix - self._prefixlen)
        var step = UInt64(1) << UInt64(IPV4LENGTH - new_prefix)
        return IPv4SubnetCursor(
            UInt64(self._address.to_int()), step, count, new_prefix
        )

    def network_address(self) -> IPv4Address:
        return self._address.copy()

    def broadcast_address(self) -> IPv4Address:
        return IPv4Address(self._broadcast_value())

    def netmask(self) -> IPv4Address:
        return IPv4Address(v4_mask(self._prefixlen))

    def hostmask(self) -> IPv4Address:
        return IPv4Address(v4_host_mask(self._prefixlen))

    def prefixlen(self) -> Int:
        return self._prefixlen

    def num_addresses(self) -> UInt64:
        return UInt64(1) << UInt64(IPV4LENGTH - self._prefixlen)

    def version(self) -> Int:
        return 4

    def max_prefixlen(self) -> Int:
        return IPV4LENGTH

    def to_string(self) -> String:
        var out = List[UInt8](capacity=18)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        return self.to_string()

    def reverse_pointer(self) -> String:
        return self._address.reverse_pointer()

    def with_prefixlen(self) -> String:
        return self.to_string()

    def with_netmask(self) -> String:
        var out = List[UInt8](capacity=34)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.netmask().to_string())
        return ascii_from_buffer(out)

    def with_hostmask(self) -> String:
        var out = List[UInt8](capacity=34)
        append_text(out, self._address.to_string())
        out.append(ASCII_SLASH)
        append_text(out, self.hostmask().to_string())
        return ascii_from_buffer(out)

    def hosts(self) -> IPv4HostCursor:
        var value = UInt64(self._address.to_int())
        var broadcast = UInt64(self._broadcast_value())
        if self._prefixlen <= IPV4LENGTH - 2:
            return IPv4HostCursor(value + 1, broadcast - 1)
        return IPv4HostCursor(value, broadcast)

    def subnets(self) -> IPv4SubnetCursor:
        if self._prefixlen >= IPV4LENGTH:
            return self._subnet_cursor(self._prefixlen)
        return self._subnet_cursor(self._prefixlen + 1)

    def subnets(self, new_prefix: Int) raises -> IPv4SubnetCursor:
        if self._prefixlen >= IPV4LENGTH:
            return self.subnets()
        if new_prefix < self._prefixlen:
            raise Error("prefix: new prefix must be longer")
        if new_prefix > IPV4LENGTH:
            raise Error(
                "prefix: prefix length diff "
                + String(new_prefix)
                + " is invalid for netblock "
                + self.to_string()
            )
        return self._subnet_cursor(new_prefix)

    def supernet(self) -> IPv4Network:
        if self._prefixlen == 0:
            return self.copy()
        return _make_v4_network(
            self._address.to_int() & v4_mask(self._prefixlen - 1),
            self._prefixlen - 1,
        )

    def supernet(self, new_prefix: Int) raises -> IPv4Network:
        if self._prefixlen == 0:
            return self.copy()
        if new_prefix > self._prefixlen:
            raise Error("prefix: new prefix must be shorter")
        if new_prefix < 0:
            raise Error("prefix: prefix length diff is invalid")
        return _make_v4_network(
            self._address.to_int() & v4_mask(new_prefix), new_prefix
        )

    def address_exclude(self, other: IPv4Network) raises -> List[IPv4Network]:
        if not other.subnet_of(self):
            raise Error(
                "range: "
                + other.to_string()
                + " not contained in "
                + self.to_string()
            )
        var output = List[IPv4Network]()
        if other == self:
            return output^
        var s1 = self._first_half()
        var s2 = self._second_half()
        while True:
            if s1 == other:
                output.append(s2.copy())
                break
            if s2 == other:
                output.append(s1.copy())
                break
            if other.subnet_of(s1):
                output.append(s2.copy())
                var next_first = s1._first_half()
                var next_second = s1._second_half()
                s1 = next_first^
                s2 = next_second^
            elif other.subnet_of(s2):
                output.append(s1.copy())
                var next_first = s2._first_half()
                var next_second = s2._second_half()
                s1 = next_first^
                s2 = next_second^
            else:
                raise Error("range: error performing address exclusion")
        return output^

    def overlaps(self, other: IPv4Network) -> Bool:
        var self_start = self._address.to_int()
        var self_end = self._broadcast_value()
        var other_start = other._address.to_int()
        var other_end = other._broadcast_value()
        return self_start <= other_end and other_start <= self_end

    def subnet_of(self, other: IPv4Network) -> Bool:
        return other._address.to_int() <= self._address.to_int() and self._broadcast_value() <= other._broadcast_value()

    def supernet_of(self, other: IPv4Network) -> Bool:
        return other.subnet_of(self)

    def contains(self, address: IPv4Address) -> Bool:
        return (address.to_int() & v4_mask(self._prefixlen)) == self._address.to_int()

    def __contains__(self, address: IPv4Address) -> Bool:
        return self.contains(address)

    def is_private(self) -> Bool:
        return ipv4_network_is_private(
            self._address.to_int(), self._broadcast_value()
        )

    def is_global(self) -> Bool:
        return ipv4_network_is_global(
            self._address.to_int(), self._broadcast_value()
        )

    def is_reserved(self) -> Bool:
        return ipv4_is_reserved(self._address.to_int()) and ipv4_is_reserved(
            self._broadcast_value()
        )

    def is_loopback(self) -> Bool:
        return ipv4_is_loopback(self._address.to_int()) and ipv4_is_loopback(
            self._broadcast_value()
        )

    def is_link_local(self) -> Bool:
        return ipv4_is_link_local(self._address.to_int()) and ipv4_is_link_local(
            self._broadcast_value()
        )

    def is_multicast(self) -> Bool:
        return ipv4_is_multicast(self._address.to_int()) and ipv4_is_multicast(
            self._broadcast_value()
        )

    def is_unspecified(self) -> Bool:
        return ipv4_is_unspecified(self._address.to_int()) and ipv4_is_unspecified(
            self._broadcast_value()
        )

    def __eq__(self, other: Self) -> Bool:
        return self._address == other._address and self._prefixlen == other._prefixlen

    def __lt__(self, other: Self) -> Bool:
        if self._address != other._address:
            return self._address < other._address
        return v4_mask(self._prefixlen) < v4_mask(other._prefixlen)

    def __hash__(self) -> UInt:
        return (
            UInt(self._address.to_int()) * UInt(16777619)
        ) ^ UInt(v4_mask(self._prefixlen))

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())


def _make_v4_network(value: UInt32, prefix: Int) -> IPv4Network:
    return IPv4Network(_raw_value=value, _raw_prefix=prefix)


def _build_v4_network(
    address: IPv4Address, prefix: Int, strict: Bool
) raises -> IPv4Network:
    check_v4_prefix(prefix)
    var mask = v4_mask(prefix)
    var value = address.to_int()
    var masked = value & mask
    if masked != value:
        if strict:
            var text = address.to_string() + String("/") + String(prefix)
            raise Error("value: " + text + " has host bits set")
        return _make_v4_network(masked, prefix)
    return _make_v4_network(value, prefix)


# ---------------------------------------------------------------------------
# IPv6Network
# ---------------------------------------------------------------------------


struct IPv6Network(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv6 network identified by its network address and prefix length."""

    var _address: IPv6Address
    var _prefixlen: Int

    def __init__(out self, *, _raw_value: UInt128, _raw_prefix: Int):
        self._address = IPv6Address(_raw_value)
        self._prefixlen = _raw_prefix

    def __init__(
        out self,
        address: IPv6Address,
        prefix: Int = IPV6LENGTH,
        strict: Bool = True,
    ) raises:
        var normalized = _build_v6_network(address, prefix, strict)
        self._address = normalized._address.copy()
        self._prefixlen = normalized._prefixlen

    def __init__(out self, text: String, strict: Bool = True) raises:
        var parts = split_cidr(text)
        var address = IPv6Address(parts.address)
        var prefix = IPV6LENGTH
        if parts.mask is not None:
            prefix = parse_ipv6_mask_prefix(parts.mask.value())
        var normalized = _build_v6_network(address, prefix, strict)
        self._address = normalized._address.copy()
        self._prefixlen = normalized._prefixlen

    def _broadcast_value(self) -> UInt128:
        return self._address.to_int() | v6_host_mask(self._prefixlen)

    def _first_half(self) -> IPv6Network:
        return _make_v6_network(self._address.to_int(), self._prefixlen + 1)

    def _second_half(self) -> IPv6Network:
        var new_prefix = self._prefixlen + 1
        var step = UInt128(1) << UInt128(IPV6LENGTH - new_prefix)
        return _make_v6_network(self._address.to_int() | step, new_prefix)

    def _subnet_cursor(self, new_prefix: Int) -> IPv6SubnetCursor:
        var count = UInt256(1) << UInt256(new_prefix - self._prefixlen)
        var step = UInt256(1) << UInt256(IPV6LENGTH - new_prefix)
        return IPv6SubnetCursor(
            UInt256(self._address.to_int()), step, count, new_prefix
        )

    def network_address(self) -> IPv6Address:
        return self._address.copy()

    def broadcast_address(self) -> IPv6Address:
        return IPv6Address(self._broadcast_value())

    def netmask(self) -> IPv6Address:
        return IPv6Address(v6_mask(self._prefixlen))

    def hostmask(self) -> IPv6Address:
        return IPv6Address(v6_host_mask(self._prefixlen))

    def prefixlen(self) -> Int:
        return self._prefixlen

    def num_addresses(self) -> UInt256:
        return UInt256(1) << UInt256(IPV6LENGTH - self._prefixlen)

    def version(self) -> Int:
        return 6

    def max_prefixlen(self) -> Int:
        return IPV6LENGTH

    def to_string(self) -> String:
        var out = List[UInt8](capacity=45)
        append_text(out, compressed_address_string(self._address.to_int()))
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def compressed(self) -> String:
        return self.to_string()

    def exploded(self) -> String:
        var out = List[UInt8](capacity=45)
        append_text(out, exploded_address_string(self._address.to_int()))
        out.append(ASCII_SLASH)
        append_int_decimal(out, self._prefixlen)
        return ascii_from_buffer(out)

    def reverse_pointer(self) -> String:
        return reverse_pointer_string(self._address.to_int())

    def with_prefixlen(self) -> String:
        return self.to_string()

    def with_netmask(self) -> String:
        var out = List[UInt8](capacity=80)
        append_text(out, compressed_address_string(self._address.to_int()))
        out.append(ASCII_SLASH)
        append_text(out, compressed_address_string(v6_mask(self._prefixlen)))
        return ascii_from_buffer(out)

    def with_hostmask(self) -> String:
        var out = List[UInt8](capacity=80)
        append_text(out, compressed_address_string(self._address.to_int()))
        out.append(ASCII_SLASH)
        append_text(out, compressed_address_string(v6_host_mask(self._prefixlen)))
        return ascii_from_buffer(out)

    def hosts(self) -> IPv6HostCursor:
        var value = UInt256(self._address.to_int())
        var broadcast = UInt256(self._broadcast_value())
        if self._prefixlen <= IPV6LENGTH - 2:
            return IPv6HostCursor(value + 1, broadcast)
        return IPv6HostCursor(value, broadcast)

    def subnets(self) -> IPv6SubnetCursor:
        if self._prefixlen >= IPV6LENGTH:
            return self._subnet_cursor(self._prefixlen)
        return self._subnet_cursor(self._prefixlen + 1)

    def subnets(self, new_prefix: Int) raises -> IPv6SubnetCursor:
        if self._prefixlen >= IPV6LENGTH:
            return self.subnets()
        if new_prefix < self._prefixlen:
            raise Error("prefix: new prefix must be longer")
        if new_prefix > IPV6LENGTH:
            raise Error(
                "prefix: prefix length diff "
                + String(new_prefix)
                + " is invalid for netblock "
                + self.to_string()
            )
        return self._subnet_cursor(new_prefix)

    def supernet(self) -> IPv6Network:
        if self._prefixlen == 0:
            return self.copy()
        return _make_v6_network(
            self._address.to_int() & v6_mask(self._prefixlen - 1),
            self._prefixlen - 1,
        )

    def supernet(self, new_prefix: Int) raises -> IPv6Network:
        if self._prefixlen == 0:
            return self.copy()
        if new_prefix > self._prefixlen:
            raise Error("prefix: new prefix must be shorter")
        if new_prefix < 0:
            raise Error("prefix: prefix length diff is invalid")
        return _make_v6_network(
            self._address.to_int() & v6_mask(new_prefix), new_prefix
        )

    def address_exclude(self, other: IPv6Network) raises -> List[IPv6Network]:
        if not other.subnet_of(self):
            raise Error(
                "range: "
                + other.to_string()
                + " not contained in "
                + self.to_string()
            )
        var output = List[IPv6Network]()
        if other == self:
            return output^
        var s1 = self._first_half()
        var s2 = self._second_half()
        while True:
            if s1 == other:
                output.append(s2.copy())
                break
            if s2 == other:
                output.append(s1.copy())
                break
            if other.subnet_of(s1):
                output.append(s2.copy())
                var next_first = s1._first_half()
                var next_second = s1._second_half()
                s1 = next_first^
                s2 = next_second^
            elif other.subnet_of(s2):
                output.append(s1.copy())
                var next_first = s2._first_half()
                var next_second = s2._second_half()
                s1 = next_first^
                s2 = next_second^
            else:
                raise Error("range: error performing address exclusion")
        return output^

    def overlaps(self, other: IPv6Network) -> Bool:
        var self_start = self._address.to_int()
        var self_end = self._broadcast_value()
        var other_start = other._address.to_int()
        var other_end = other._broadcast_value()
        return self_start <= other_end and other_start <= self_end

    def subnet_of(self, other: IPv6Network) -> Bool:
        return other._address.to_int() <= self._address.to_int() and self._broadcast_value() <= other._broadcast_value()

    def supernet_of(self, other: IPv6Network) -> Bool:
        return other.subnet_of(self)

    def contains(self, address: IPv6Address) -> Bool:
        return (address.to_int() & v6_mask(self._prefixlen)) == self._address.to_int()

    def __contains__(self, address: IPv6Address) -> Bool:
        return self.contains(address)

    def is_private(self) -> Bool:
        return ipv6_network_is_private(
            self._address.to_int(), self._broadcast_value()
        )

    def is_global(self) -> Bool:
        return ipv6_network_is_global(
            self._address.to_int(), self._broadcast_value()
        )

    def is_reserved(self) -> Bool:
        return ipv6_is_reserved(self._address.to_int()) and ipv6_is_reserved(
            self._broadcast_value()
        )

    def is_loopback(self) -> Bool:
        return ipv6_is_loopback(self._address.to_int()) and ipv6_is_loopback(
            self._broadcast_value()
        )

    def is_link_local(self) -> Bool:
        return ipv6_is_link_local(self._address.to_int()) and ipv6_is_link_local(
            self._broadcast_value()
        )

    def is_multicast(self) -> Bool:
        return ipv6_is_multicast(self._address.to_int()) and ipv6_is_multicast(
            self._broadcast_value()
        )

    def is_unspecified(self) -> Bool:
        return ipv6_is_unspecified(self._address.to_int()) and ipv6_is_unspecified(
            self._broadcast_value()
        )

    def is_site_local(self) -> Bool:
        return ipv6_is_site_local(self._address.to_int()) and ipv6_is_site_local(
            self._broadcast_value()
        )

    def __eq__(self, other: Self) -> Bool:
        return self._address == other._address and self._prefixlen == other._prefixlen

    def __lt__(self, other: Self) -> Bool:
        if self._address != other._address:
            return self._address < other._address
        return v6_mask(self._prefixlen) < v6_mask(other._prefixlen)

    def __hash__(self) -> UInt:
        return (
            UInt(self._address.to_int() & UInt128(0xFFFFFFFFFFFFFFFF))
            * UInt(16777619)
        ) ^ self._address.__hash__() ^ UInt(v6_mask(self._prefixlen) & UInt128(0xFFFFFFFF))

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())


def _make_v6_network(value: UInt128, prefix: Int) -> IPv6Network:
    return IPv6Network(_raw_value=value, _raw_prefix=prefix)


def _build_v6_network(
    address: IPv6Address, prefix: Int, strict: Bool
) raises -> IPv6Network:
    check_v6_prefix(prefix)
    var mask = v6_mask(prefix)
    var value = address.to_int()
    var masked = value & mask
    if masked != value:
        if strict:
            var text = address.to_string() + String("/") + String(prefix)
            raise Error("value: " + text + " has host bits set")
        return _make_v6_network(masked, prefix)
    return _make_v6_network(value, prefix)


# ---------------------------------------------------------------------------
# IPNetwork (family-tagged wrapper)
# ---------------------------------------------------------------------------


struct IPNetwork(Copyable, Movable, Equatable, Comparable, Hashable, Writable):
    """An IPv4 or IPv6 network tagged with its family."""

    var _version: Int
    var _v4: IPv4Network
    var _v6: IPv6Network

    def __init__(out self, network: IPv4Network):
        self._version = FAMILY_IPV4
        self._v4 = network.copy()
        self._v6 = _make_v6_network(UInt128(0), 0)

    def __init__(out self, network: IPv6Network):
        self._version = FAMILY_IPV6
        self._v4 = _make_v4_network(UInt32(0), 0)
        self._v6 = network.copy()

    def version(self) -> Int:
        return self._version

    def to_string(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.to_string()
        return self._v6.to_string()

    def compressed(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.compressed()
        return self._v6.compressed()

    def exploded(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.exploded()
        return self._v6.exploded()

    def reverse_pointer(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.reverse_pointer()
        return self._v6.reverse_pointer()

    def with_prefixlen(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_prefixlen()
        return self._v6.with_prefixlen()

    def with_netmask(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_netmask()
        return self._v6.with_netmask()

    def with_hostmask(self) -> String:
        if self._version == FAMILY_IPV4:
            return self._v4.with_hostmask()
        return self._v6.with_hostmask()

    def network_address(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.network_address())
        return IPAddress(self._v6.network_address())

    def broadcast_address(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.broadcast_address())
        return IPAddress(self._v6.broadcast_address())

    def netmask(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.netmask())
        return IPAddress(self._v6.netmask())

    def hostmask(self) -> IPAddress:
        if self._version == FAMILY_IPV4:
            return IPAddress(self._v4.hostmask())
        return IPAddress(self._v6.hostmask())

    def prefixlen(self) -> Int:
        if self._version == FAMILY_IPV4:
            return self._v4.prefixlen()
        return self._v6.prefixlen()

    def num_addresses(self) -> UInt256:
        if self._version == FAMILY_IPV4:
            return UInt256(self._v4.num_addresses())
        return self._v6.num_addresses()

    def is_private(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_private()
        return self._v6.is_private()

    def is_global(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_global()
        return self._v6.is_global()

    def is_reserved(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_reserved()
        return self._v6.is_reserved()

    def is_loopback(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_loopback()
        return self._v6.is_loopback()

    def is_link_local(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_link_local()
        return self._v6.is_link_local()

    def is_multicast(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_multicast()
        return self._v6.is_multicast()

    def is_unspecified(self) -> Bool:
        if self._version == FAMILY_IPV4:
            return self._v4.is_unspecified()
        return self._v6.is_unspecified()

    def is_site_local(self) -> Bool:
        if self._version == FAMILY_IPV6:
            return self._v6.is_site_local()
        return False

    def as_ipv4(self) -> Optional[IPv4Network]:
        if self._version == FAMILY_IPV4:
            return self._v4.copy()
        return None

    def as_ipv6(self) -> Optional[IPv6Network]:
        if self._version == FAMILY_IPV6:
            return self._v6.copy()
        return None

    def __eq__(self, other: Self) -> Bool:
        if self._version != other._version:
            return False
        if self._version == FAMILY_IPV4:
            return self._v4 == other._v4
        return self._v6 == other._v6

    def __lt__(self, other: Self) -> Bool:
        if self._version != other._version:
            return self._version < other._version
        if self._version == FAMILY_IPV4:
            return self._v4 < other._v4
        return self._v6 < other._v6

    def __hash__(self) -> UInt:
        if self._version == FAMILY_IPV4:
            return UInt(self._version) * UInt(1000003) + self._v4.__hash__()
        return UInt(self._version) * UInt(1000003) + self._v6.__hash__()

    def write_to(self, mut writer: Some[Writer]):
        writer.write_string(self.to_string())
