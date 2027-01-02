"""Native Mojo implementation of the approved CPython 3.12.3 ipaddress subset."""

from mojo_ipaddress.address import IPAddress
from mojo_ipaddress.common import (
    ASCII_COLON,
    FAMILY_IPV4,
    FAMILY_IPV6,
    IPV4LENGTH,
    IPV6LENGTH,
)
from mojo_ipaddress.interface import (
    IPInterface,
    IPv4Interface,
    IPv6Interface,
)
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.ipv6 import IPv6Address, TeredoInfo
from mojo_ipaddress.network import (
    IPNetwork,
    IPv4HostCursor,
    IPv4Network,
    IPv4SubnetCursor,
    IPv6HostCursor,
    IPv6Network,
    IPv6SubnetCursor,
)
from mojo_ipaddress.utilities import (
    collapse_addresses,
    summarize_address_range,
    v4_int_to_packed,
    v6_int_to_packed,
)


def _has_colon(text: String) -> Bool:
    for byte in text.as_bytes():
        if byte == ASCII_COLON:
            return True
    return False


def ip_address(text: String) raises -> IPAddress:
    """Parse IPv4 or IPv6 text (IPv4 is tried first, as in CPython)."""
    try:
        return IPAddress(IPv4Address(text))
    except:
        pass
    try:
        return IPAddress(IPv6Address(text))
    except:
        pass
    raise Error(
        "value: '"
        + text
        + "' does not appear to be an IPv4 or IPv6 address"
    )


def ip_address(address: IPv4Address) -> IPAddress:
    return IPAddress(address)


def ip_address(address: IPv6Address) -> IPAddress:
    return IPAddress(address)


def ip_network(text: String, strict: Bool = True) raises -> IPNetwork:
    """Parse IPv4 or IPv6 network text, preserving host-bits errors."""
    var host_bits_message = String("")
    if _has_colon(text):
        try:
            return IPNetwork(IPv6Network(text, strict))
        except e:
            var message = String(e).copy()
            if message.endswith(" has host bits set"):
                host_bits_message = message
    else:
        try:
            return IPNetwork(IPv4Network(text, strict))
        except e:
            var message = String(e).copy()
            if message.endswith(" has host bits set"):
                host_bits_message = message
    if host_bits_message.byte_length() > 0:
        raise Error(host_bits_message)
    raise Error(
        "value: '"
        + text
        + "' does not appear to be an IPv4 or IPv6 network"
    )


def ip_network(network: IPv4Network) -> IPNetwork:
    return IPNetwork(network)


def ip_network(network: IPv6Network) -> IPNetwork:
    return IPNetwork(network)


def ip_interface(text: String) raises -> IPInterface:
    """Parse IPv4 or IPv6 interface text (IPv4 is tried first)."""
    try:
        return IPInterface(IPv4Interface(text))
    except:
        pass
    try:
        return IPInterface(IPv6Interface(text))
    except:
        pass
    raise Error(
        "value: '"
        + text
        + "' does not appear to be an IPv4 or IPv6 interface"
    )


def ip_interface(interface: IPv4Interface) -> IPInterface:
    return IPInterface(interface)


def ip_interface(interface: IPv6Interface) -> IPInterface:
    return IPInterface(interface)
