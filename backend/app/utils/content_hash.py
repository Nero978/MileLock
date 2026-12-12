"""Canonical MileLock content hashing shared with the frontend.

Encoding rule (v1):
- Kind is the first ABI ``string`` value.
- Remaining fields follow the fixed order for that kind.
- Each string is Unicode NFC, then stripped of leading/trailing whitespace.
- Hash = keccak256(abi.encode(string...)).
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping

from eth_abi import encode
from eth_utils import keccak

CONTENT_KINDS: dict[str, tuple[str, ...]] = {
    "milestone_terms": ("name", "scope", "acceptance", "links"),
    "rework": ("summary", "deliveryHash"),
    "approval": ("deliveryHash",),
    "ruling": ("summary", "share"),
    "delivery": ("summary", "links", "notes"),
    "change_order": ("reason", "scope", "acceptance", "links"),
    "evidence": ("summary", "links", "notes"),
}


def normalize_field(value: object) -> str:
    if value is None:
        return ""
    return unicodedata.normalize("NFC", str(value)).strip()


def canonical_values(kind: str, payload: Mapping[str, object]) -> list[str]:
    fields = CONTENT_KINDS.get(kind)
    if fields is None:
        raise ValueError(f"Unsupported content kind: {kind}")
    return [kind, *[normalize_field(payload.get(name, "")) for name in fields]]


def content_hash(kind: str, payload: Mapping[str, object]) -> str:
    values = canonical_values(kind, payload)
    digest = keccak(encode(["string"] * len(values), values))
    return "0x" + digest.hex()


def require_nonempty_hash_input(kind: str, payload: Mapping[str, object]) -> list[str]:
    values = canonical_values(kind, payload)
    if not any(values[1:]):
        raise ValueError("Content payload is empty")
    return values
