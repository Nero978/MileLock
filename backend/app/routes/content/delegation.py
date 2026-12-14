"""Resolve a direct call or a single Sepolia DelegationManager execution."""

from eth_abi import decode, encode
from eth_abi.exceptions import DecodingError
from eth_utils import keccak
from fastapi import HTTPException

SEPOLIA_MANAGER = "0xdb9b1e94b5b69df7e401ddbede43491141047db3"
REDEEM = keccak(text="redeemDelegations(bytes[],bytes32[],bytes[])")[:4]
TYPES = ["bytes[]", "bytes32[]", "bytes[]"]


def resolve_call(tx, contract, chain_id):
    """Return inner calldata, or None for an opaque legacy type-4 executor."""
    target = tx["to"].lower()
    if target == contract.lower():
        return tx.get("input", "").lower()
    if chain_id != 11155111 or target != SEPOLIA_MANAGER:
        if tx.get("type") == "0x4":
            return None
        raise HTTPException(409, "Unsupported transaction executor")

    # Only one atomic, zero-value call. Never search arbitrary input for a digest.
    error = HTTPException(409, "Invalid delegated milestone call")
    try:
        raw = bytes.fromhex(tx["input"][2:])
        if raw[:4] != REDEEM:
            raise error
        contexts, modes, calls = decode(TYPES, raw[4:])
        if len(contexts) != 1 or modes != (bytes(32),) or len(calls) != 1:
            raise error
        if encode(TYPES, [contexts, modes, calls]) != raw[4:]:
            raise error
        execution = calls[0]
        if execution[:52] != bytes.fromhex(contract[2:]) + bytes(32):
            raise error
        return "0x" + execution[52:].hex()
    except (DecodingError, ValueError, OverflowError, KeyError, TypeError) as exc:
        raise error from exc
