"""Address-range summarization, network collapsing, and packed conversions."""

from std.collections import List

from mojo_ipaddress.common import (
    IPV4LENGTH,
    IPV6LENGTH,
    v4_packed,
    v6_packed,
)
from mojo_ipaddress.ipv4 import IPv4Address
from mojo_ipaddress.ipv6 import IPv6Address
from mojo_ipaddress.network import IPv4Network, IPv6Network, _make_v4_network, _make_v6_network


def v4_int_to_packed(value: UInt32) -> List[UInt8]:
    """Convert an IPv4 integer to 4 big-endian bytes."""
    return v4_packed(value)


def v6_int_to_packed(value: UInt128) -> List[UInt8]:
    """Convert an IPv6 integer to 16 big-endian bytes."""
    return v6_packed(value)


def summarize_address_range(
    first: IPv4Address, last: IPv4Address
) raises -> List[IPv4Network]:
    """Summarize an inclusive IPv4 range into minimal aligned CIDR blocks."""
    if first > last:
        raise Error("range: last IP address must be greater than first")
    var output = List[IPv4Network]()
    var current = UInt64(first.to_int())
    var end = UInt64(last.to_int())
    while current <= end:
        var prefix = IPV4LENGTH
        var block_size = UInt64(1)
        while prefix > 0:
            var candidate = block_size << UInt64(1)
            if (current & (candidate - UInt64(1))) != UInt64(0):
                break
            if current + candidate - UInt64(1) > end:
                break
            block_size = candidate
            prefix -= 1
        output.append(_make_v4_network(UInt32(current), prefix))
        current += block_size
    return output^


def summarize_address_range(
    first: IPv6Address, last: IPv6Address
) raises -> List[IPv6Network]:
    """Summarize an inclusive IPv6 range into minimal aligned CIDR blocks."""
    if first > last:
        raise Error("range: last IP address must be greater than first")
    var output = List[IPv6Network]()
    var current = UInt256(first.to_int())
    var end = UInt256(last.to_int())
    while current <= end:
        var prefix = IPV6LENGTH
        var block_size = UInt256(1)
        while prefix > 0:
            var candidate = block_size << UInt256(1)
            if (current & (candidate - UInt256(1))) != UInt256(0):
                break
            if current + candidate - UInt256(1) > end:
                break
            block_size = candidate
            prefix -= 1
        output.append(_make_v6_network(UInt128(current), prefix))
        current += block_size
    return output^


def _merge_sort_v4(networks: List[IPv4Network]) -> List[IPv4Network]:
    """Stable bottom-up merge sort by (network address, netmask)."""
    var count = len(networks)
    var working = List[IPv4Network](capacity=count)
    for network in networks:
        working.append(network.copy())
    if count <= 1:
        return working^
    var width = 1
    while width < count:
        var output = List[IPv4Network](capacity=count)
        var left = 0
        while left < count:
            var middle = left + width
            if middle > count:
                middle = count
            var right = middle + width
            if right > count:
                right = count
            var i = left
            var j = middle
            while i < middle and j < right:
                if working[j] < working[i]:
                    output.append(working[j].copy())
                    j += 1
                else:
                    output.append(working[i].copy())
                    i += 1
            while i < middle:
                output.append(working[i].copy())
                i += 1
            while j < right:
                output.append(working[j].copy())
                j += 1
            left = right
        working = output^
        width = width * 2
    return working^


def _merge_sort_v6(networks: List[IPv6Network]) -> List[IPv6Network]:
    """Stable bottom-up merge sort by (network address, netmask)."""
    var count = len(networks)
    var working = List[IPv6Network](capacity=count)
    for network in networks:
        working.append(network.copy())
    if count <= 1:
        return working^
    var width = 1
    while width < count:
        var output = List[IPv6Network](capacity=count)
        var left = 0
        while left < count:
            var middle = left + width
            if middle > count:
                middle = count
            var right = middle + width
            if right > count:
                right = count
            var i = left
            var j = middle
            while i < middle and j < right:
                if working[j] < working[i]:
                    output.append(working[j].copy())
                    j += 1
                else:
                    output.append(working[i].copy())
                    i += 1
            while i < middle:
                output.append(working[i].copy())
                i += 1
            while j < right:
                output.append(working[j].copy())
                j += 1
            left = right
        working = output^
        width = width * 2
    return working^


def collapse_addresses(networks: List[IPv4Network]) raises -> List[IPv4Network]:
    """Sort, deduplicate, and merge adjacent/overlapping IPv4 networks."""
    var sorted_networks = _merge_sort_v4(networks)
    var deduped = List[IPv4Network]()
    for network in sorted_networks:
        if len(deduped) > 0:
            var previous = deduped[len(deduped) - 1].copy()
            if network.subnet_of(previous):
                continue
        deduped.append(network.copy())
    while True:
        var merged_any = False
        var next_level = List[IPv4Network]()
        var index = 0
        while index < len(deduped):
            if index + 1 < len(deduped):
                var left = deduped[index].copy()
                var right = deduped[index + 1].copy()
                if left.prefixlen() == right.prefixlen() and left.prefixlen() > 0:
                    var parent = left.supernet()
                    if parent == right.supernet() and left != right:
                        next_level.append(parent.copy())
                        index += 2
                        merged_any = True
                        continue
            next_level.append(deduped[index].copy())
            index += 1
        deduped = next_level^
        if not merged_any:
            break
    return deduped^


def collapse_addresses(networks: List[IPv6Network]) raises -> List[IPv6Network]:
    """Sort, deduplicate, and merge adjacent/overlapping IPv6 networks."""
    var sorted_networks = _merge_sort_v6(networks)
    var deduped = List[IPv6Network]()
    for network in sorted_networks:
        if len(deduped) > 0:
            var previous = deduped[len(deduped) - 1].copy()
            if network.subnet_of(previous):
                continue
        deduped.append(network.copy())
    while True:
        var merged_any = False
        var next_level = List[IPv6Network]()
        var index = 0
        while index < len(deduped):
            if index + 1 < len(deduped):
                var left = deduped[index].copy()
                var right = deduped[index + 1].copy()
                if left.prefixlen() == right.prefixlen() and left.prefixlen() > 0:
                    var parent = left.supernet()
                    if parent == right.supernet() and left != right:
                        next_level.append(parent.copy())
                        index += 2
                        merged_any = True
                        continue
            next_level.append(deduped[index].copy())
            index += 1
        deduped = next_level^
        if not merged_any:
            break
    return deduped^
