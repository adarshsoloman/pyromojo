"""Normalization and classification for ipaddress differential results.

Every differential case is classified as one of:

``pass``               exact compatible result (or matching error category)
``expected_deviation`` difference explained by a documented deviation
``fail``               unexplained behavioral mismatch
``error``              harness or execution failure preventing comparison

Error *messages* are compared for reporting only: API_SCOPE.md §5 row 22
documents that message wording is not a byte-for-byte contract, so the
contract compared here is the error category (value/prefix/length/range).
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Error normalization
# ---------------------------------------------------------------------------


def cpython_error_category(kind: str, args: dict[str, Any], type_name: str, message: str) -> str:
    """Map a CPython exception onto the documented Mojo error category."""
    if type_name == "TypeError":
        return "type"
    lower = message.lower()
    if type_name == "NetmaskValueError" or "is not a valid netmask" in lower:
        return "prefix"
    if type_name == "AddressValueError":
        if kind == "address_packed":
            return "length"
        return "value"
    if "has host bits set" in lower:
        return "value"
    if "not contained in" in lower or "last ip address must be greater than first" in lower:
        return "range"
    if kind in ("network_subnets", "network_supernet") and (
        "new prefix must be" in lower
        or "prefix length diff" in lower
        or "current prefixlen" in lower
    ):
        return "prefix"
    if kind == "address_packed":
        return "length"
    return "value"


def normalize_cpython_result(
    kind: str, args: dict[str, Any], result: dict[str, Any]
) -> dict[str, Any]:
    if result.get("status") == "ok":
        if "fields" in result:
            return {"status": "ok", "fields": dict(result["fields"])}
        return {"status": "ok", "lines": list(result.get("lines", []))}
    error = result.get("error", {})
    type_name = str(error.get("type", ""))
    message = str(error.get("message", ""))
    return {
        "status": "error",
        "error": {
            "type": type_name,
            "message": message,
            "category": cpython_error_category(kind, args, type_name, message),
        },
    }


def normalize_mojo_response(response: tuple[int, bytes], mode: str) -> dict[str, Any]:
    status, payload = response
    if status == 0:
        text = payload.decode("ascii")
        if mode == "lines":
            return {"status": "ok", "lines": text.splitlines() if text else []}
        fields: dict[str, str] = {}
        for line in text.splitlines():
            key, separator, value = line.partition("=")
            if not separator:
                raise ValueError(f"malformed CLI field line: {line!r}")
            fields[key] = value
        return {"status": "ok", "fields": fields}
    message = payload.decode("utf-8", "replace")
    category = message.split(":", 1)[0] if ":" in message else ""
    body = message.split(":", 1)[1].strip() if ":" in message else message
    return {
        "status": "error",
        "error": {
            "type": "MojoError",
            "message": message,
            "body": body,
            "category": category,
        },
    }


# ---------------------------------------------------------------------------
# Structural comparison
# ---------------------------------------------------------------------------


def ok_payload_equal(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("status") != "ok" or right.get("status") != "ok":
        return False
    if "fields" in left and "fields" in right:
        return left["fields"] == right["fields"]
    if "lines" in left and "lines" in right:
        return left["lines"] == right["lines"]
    return False


def describe_difference(cpython: dict[str, Any], mojo: dict[str, Any]) -> dict[str, Any]:
    if cpython.get("status") != mojo.get("status"):
        return {
            "cpython_status": cpython.get("status"),
            "mojo_status": mojo.get("status"),
            "cpython": cpython,
            "mojo": mojo,
        }
    if cpython.get("status") == "error":
        return {
            "cpython_error": cpython.get("error"),
            "mojo_error": mojo.get("error"),
        }
    if "fields" in cpython and "fields" in mojo:
        left = cpython["fields"]
        right = mojo["fields"]
        keys = sorted(set(left) | set(right))
        return {
            "field_differences": {
                key: {"cpython": left.get(key), "mojo": right.get(key)}
                for key in keys
                if left.get(key) != right.get(key)
            }
        }
    left_lines = cpython.get("lines", [])
    right_lines = mojo.get("lines", [])
    limit = max(len(left_lines), len(right_lines))
    first = None
    for index in range(limit):
        left = left_lines[index] if index < len(left_lines) else None
        right = right_lines[index] if index < len(right_lines) else None
        if left != right:
            first = {"index": index, "cpython": left, "mojo": right}
            break
    return {
        "lines_difference": {
            "cpython_count": len(left_lines),
            "mojo_count": len(right_lines),
            "first_difference": first,
        }
    }


# ---------------------------------------------------------------------------
# Documented deviation rules
# ---------------------------------------------------------------------------

DOC_ROW_5 = "docs/API_SCOPE.md §5 row 5"
DOC_ROW_6 = "docs/API_SCOPE.md §5 row 6"
DOC_ROW_20 = "docs/API_SCOPE.md §5 row 20"
DOC_ROW_21 = "docs/API_SCOPE.md §5 row 21"
DOC_SCOPED_NETWORK = (
    "docs/COMPATIBILITY_MATRIX.md §4 clarification (scoped IPv6 network/interface "
    "scope is dropped by IPv6Network)"
)
DOC_IPV4_IFACE_UNSPEC = (
    "docs/COMPATIBILITY_MATRIX.md §4 clarification "
    "(IPv4Interface.is_unspecified delegates to the address value)"
)


def _scope_of(text: str) -> str | None:
    """Return the %scope of a CIDR/address text, or None when unscoped."""
    address_part = text.split("/", 1)[0]
    if "%" not in address_part:
        return None
    scope = address_part.split("%", 1)[1]
    return scope or None


def _strip_scope(text: str) -> str:
    if "%" not in text:
        return text
    address_part, separator, mask = text.partition("/")
    address_only = address_part.split("%", 1)[0]
    if separator:
        return address_only + "/" + mask
    return address_only


def _case_has_scope(case, keys: tuple[str, ...] = ("text",)) -> bool:
    for key in keys:
        value = case.args.get(key)
        if isinstance(value, str) and "%" in value:
            return True
    return False


def _deviation_reverse(case, cpython, mojo, reference):
    if case.kind not in ("network_reverse", "interface_reverse"):
        return None
    if mojo.get("status") != "ok" or reference is None or reference.get("status") != "ok":
        return None
    mojo_pointer = mojo["fields"].get("reverse_pointer")
    reference_pointer = reference["fields"].get("reverse_pointer")
    if mojo_pointer is None or mojo_pointer != reference_pointer:
        return None
    if cpython.get("status") == "error":
        return (
            "network/interface reverse_pointer formats the address value only; "
            "CPython raises for scoped inputs and embeds the prefix in the first label",
            DOC_ROW_21,
        )
    if cpython.get("status") == "ok":
        return (
            "network/interface reverse_pointer formats the address value and ignores "
            "the prefix; CPython 3.12.3 embeds the prefix in the first label",
            DOC_ROW_21,
        )
    return None


def _deviation_scoped_interface_accessors(case, cpython, mojo, reference):
    if case.kind not in ("interface_ip", "interface_with"):
        return None
    if int(case.args.get("version", 0)) != 6:
        return None
    text = str(case.args.get("text", ""))
    scope = _scope_of(text)
    if scope is None:
        return None
    if cpython.get("status") != "ok" or mojo.get("status") != "ok":
        return None
    expected = dict(cpython["fields"])
    if case.kind == "interface_ip":
        if "ip" not in expected:
            return None
        expected["ip"] = expected["ip"] + "%" + scope
    else:
        for key in ("with_prefixlen", "with_netmask", "with_hostmask"):
            if key not in expected:
                return None
            head, separator, tail = expected[key].partition("/")
            expected[key] = head + "%" + scope + separator + tail
    if mojo["fields"] == expected:
        return (
            "scoped IPv6Interface ip()/with_* retain the scope; CPython 3.12.3 drops it",
            DOC_ROW_20,
        )
    return None


def _deviation_scoped_address_conversion(case, cpython, mojo, reference):
    if case.kind not in ("address_exploded", "address_reverse"):
        return None
    if int(case.args.get("version", 0)) != 6:
        return None
    if not _case_has_scope(case, ("text",)):
        return None
    if mojo.get("status") != "ok" or reference is None:
        return None
    if reference.get("status") != "ok":
        return None
    if ok_payload_equal(mojo, reference):
        return (
            "scoped IPv6 exploded()/reverse_pointer() ignore the scope; "
            "CPython 3.12.3 raises AddressValueError",
            DOC_ROW_5,
        )
    return None


def _deviation_scoped_ordering(case, cpython, mojo, reference):
    if case.kind not in ("address_cmp", "interface_cmp", "tagged_cmp"):
        return None
    if case.kind == "tagged_cmp":
        if str(case.args.get("subject")) != "address":
            return None
        texts = [str(case.args.get("a", "")), str(case.args.get("b", ""))]
    else:
        if int(case.args.get("version", 0)) != 6:
            return None
        texts = [str(case.args.get("a", "")), str(case.args.get("b", ""))]
    if not any("%" in text for text in texts):
        return None
    if cpython.get("status") != "ok" or mojo.get("status") != "ok":
        return None
    if set(cpython["fields"]) != set(mojo["fields"]):
        return None
    for key, value in cpython["fields"].items():
        if key in ("lt", "gt"):
            continue
        if mojo["fields"].get(key) != value:
            return None
    return (
        "scoped IPv6 ordering uses a consistent total order; CPython __lt__/__gt__ "
        "ignore scope and are inconsistent with ==",
        DOC_ROW_6,
    )


def _deviation_scoped_interface_network(case, cpython, mojo, reference):
    if case.kind not in ("interface_parse", "factory_interface"):
        return None
    text = str(case.args.get("text", ""))
    if "%" not in text:
        return None
    if cpython.get("status") != "ok" or mojo.get("status") != "ok":
        return None
    expected = dict(cpython["fields"])
    network = expected.get("network", "")
    if "%" not in network:
        return None
    expected["network"] = _strip_scope(network)
    if mojo["fields"] == expected:
        return (
            "IPv6Interface.network() drops the scope even when CPython's network "
            "construction retains it (address coincides with the network address)",
            DOC_SCOPED_NETWORK,
        )
    return None


def _deviation_ipv4_interface_unspecified(case, cpython, mojo, reference):
    if case.kind not in ("interface_parse", "factory_interface"):
        return None
    text = str(case.args.get("text", ""))
    if ":" in text:
        return None
    if cpython.get("status") != "ok" or mojo.get("status") != "ok":
        return None
    cp_flags = cpython["fields"].get("flags")
    mojo_flags = mojo["fields"].get("flags")
    if cp_flags is None or mojo_flags is None:
        return None
    if int(cp_flags) & 64:
        return None
    if int(mojo_flags) != int(cp_flags) | 64:
        return None
    expected = dict(cpython["fields"])
    expected["flags"] = mojo_flags
    if mojo["fields"] == expected:
        return (
            "IPv4Interface.is_unspecified() delegates to the address value; "
            "CPython 3.12.3 returns False for every IPv4Interface because its "
            "is_unspecified compares equality with an IPv4Address",
            DOC_IPV4_IFACE_UNSPEC,
        )
    return None


def _deviation_scoped_network(case, cpython, mojo, reference):
    if not case.metadata.get("scoped_network"):
        return None
    if reference is None:
        return None
    if mojo.get("status") == "ok" and reference.get("status") == "ok":
        if ok_payload_equal(mojo, reference):
            return (
                "IPv6Network drops the scope suffix (CPython 3.12.3 retains it "
                "only when the input address has no host bits)",
                DOC_SCOPED_NETWORK,
            )
        return None
    if (
        mojo.get("status") == "error"
        and reference.get("status") == "error"
        and mojo["error"].get("category") == reference["error"].get("category")
    ):
        return (
            "IPv6Network drops the scope suffix (CPython 3.12.3 retains it "
            "only when the input address has no host bits)",
            DOC_SCOPED_NETWORK,
        )
    return None


DEVIATION_RULES = (
    _deviation_reverse,
    _deviation_scoped_interface_accessors,
    _deviation_scoped_address_conversion,
    _deviation_scoped_interface_network,
    _deviation_ipv4_interface_unspecified,
    _deviation_scoped_ordering,
    _deviation_scoped_network,
)


# ---------------------------------------------------------------------------
# Case evaluation
# ---------------------------------------------------------------------------


def evaluate_case(
    case,
    cpython: dict[str, Any],
    mojo: dict[str, Any],
    reference: dict[str, Any] | None,
) -> dict[str, Any]:
    """Classify one case; ``cpython``/``mojo``/``reference`` are normalized."""
    if mojo.get("status") == "unsupported":
        unsupported = case.unsupported or {}
        expected_type = unsupported.get("cpython_error_type", "TypeError")
        if cpython.get("status") == "error" and cpython["error"].get("type") == expected_type:
            return {
                "outcome": "expected_deviation",
                "detail": {
                    "reason": unsupported.get("reason", "not expressible in typed Mojo API"),
                    "doc": unsupported.get("doc", ""),
                    "cpython_error": cpython["error"],
                },
            }
        return {
            "outcome": "fail",
            "detail": {
                "reason": "typed-deviation case did not produce the expected CPython error",
                "expected_cpython_error_type": expected_type,
                "cpython": cpython,
            },
        }

    cpython_status = cpython.get("status")
    mojo_status = mojo.get("status")

    if cpython_status == "error" and mojo_status == "error":
        category_equal = cpython["error"]["category"] == mojo["error"]["category"]
        mojo_body = mojo["error"].get("body", mojo["error"].get("message", ""))
        detail: dict[str, Any] = {
            "category": cpython["error"]["category"],
            "cpython_category": cpython["error"]["category"],
            "mojo_category": mojo["error"]["category"],
            "cpython_type": cpython["error"]["type"],
            "cpython_message": cpython["error"]["message"],
            "mojo_message": mojo["error"]["message"],
            "message_body_equal": cpython["error"]["message"] == mojo_body,
        }
        if category_equal:
            return {"outcome": "pass", "detail": detail, "is_error": True}
        for rule in DEVIATION_RULES:
            deviation = rule(case, cpython, mojo, reference)
            if deviation is not None:
                reason, doc = deviation
                return {
                    "outcome": "expected_deviation",
                    "detail": {**detail, "reason": reason, "doc": doc},
                }
        return {"outcome": "fail", "detail": detail}

    if cpython_status == "ok" and mojo_status == "ok":
        if ok_payload_equal(cpython, mojo):
            return {"outcome": "pass"}
        for rule in DEVIATION_RULES:
            deviation = rule(case, cpython, mojo, reference)
            if deviation is not None:
                reason, doc = deviation
                return {
                    "outcome": "expected_deviation",
                    "detail": {
                        "reason": reason,
                        "doc": doc,
                        "cpython": cpython,
                        "mojo": mojo,
                    },
                }
        return {
            "outcome": "fail",
            "detail": describe_difference(cpython, mojo),
        }

    # One side succeeded and the other failed.
    if cpython_status == "error" and mojo_status == "ok":
        for rule in DEVIATION_RULES:
            deviation = rule(case, cpython, mojo, reference)
            if deviation is not None:
                reason, doc = deviation
                return {
                    "outcome": "expected_deviation",
                    "detail": {
                        "reason": reason,
                        "doc": doc,
                        "cpython": cpython,
                        "mojo": mojo,
                    },
                }
    return {
        "outcome": "fail",
        "detail": describe_difference(cpython, mojo),
    }
