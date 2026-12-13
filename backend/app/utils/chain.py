"""Sepolia JSON-RPC helpers for project role checks and receipt validation."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from eth_abi import decode, encode
from eth_utils import keccak, to_checksum_address
from fastapi import HTTPException

from app.core.config import Settings, get_settings

GET_PROJECT_SELECTOR = keccak(text="getProject(uint256)")[:4]
PROJECT_COUNT_SELECTOR = keccak(text="projectCount()")[:4]
PROJECT_ROLES = ("client", "freelancer", "arbitrator")


def rpc_call(method: str, params: list[Any], settings: Settings | None = None) -> Any:
    config = settings or get_settings()
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(
        config.chain_rpc_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail="Chain RPC unavailable") from exc
    if "error" in body:
        raise HTTPException(status_code=503, detail="Chain RPC request failed")
    return body.get("result")


def read_project_roles(
    registry_address: str, project_id: int, settings: Settings | None = None
) -> dict[str, Any]:
    config = settings or get_settings()
    registry = to_checksum_address(registry_address)
    data = "0x" + GET_PROJECT_SELECTOR.hex() + encode(["uint256"], [project_id]).hex()
    result = rpc_call("eth_call", [{"to": registry, "data": data}, "latest"], config)
    if not isinstance(result, str) or result in ("0x", "0x0"):
        raise HTTPException(status_code=404, detail="On-chain project not found")
    try:
        client, freelancer, arbitrator, accepted, milestone_count = decode(
            ["address", "address", "address", "bool", "uint256"],
            bytes.fromhex(result.removeprefix("0x")),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Invalid on-chain project data") from exc
    zero = "0x0000000000000000000000000000000000000000"
    if to_checksum_address(client) == zero:
        raise HTTPException(status_code=404, detail="On-chain project not found")
    return {
        "client": to_checksum_address(client),
        "freelancer": to_checksum_address(freelancer),
        "arbitrator": to_checksum_address(arbitrator),
        "accepted": bool(accepted),
        "milestone_count": int(milestone_count),
    }


def read_project_count(registry_address: str, settings: Settings | None = None) -> int:
    config = settings or get_settings()
    registry = to_checksum_address(registry_address)
    data = "0x" + PROJECT_COUNT_SELECTOR.hex()
    result = rpc_call("eth_call", [{"to": registry, "data": data}, "latest"], config)
    if not isinstance(result, str):
        raise HTTPException(status_code=502, detail="Invalid on-chain project count")
    try:
        return decode(["uint256"], bytes.fromhex(result.removeprefix("0x")))[0]
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Invalid on-chain project count") from exc


def role_of(project: dict[str, Any], wallet: str) -> str | None:
    account = to_checksum_address(wallet)
    for role in PROJECT_ROLES:
        if to_checksum_address(project[role]) == account:
            return role
    return None


def require_participant(
    registry_address: str, project_id: int, wallet: str, settings: Settings | None = None
) -> tuple[str, dict[str, Any]]:
    project = read_project_roles(registry_address, project_id, settings)
    role = role_of(project, wallet)
    if role is None:
        raise HTTPException(status_code=403, detail="Wallet is not a project participant")
    return role, project


def require_client(
    registry_address: str, project_id: int, wallet: str, settings: Settings | None = None
) -> dict[str, Any]:
    role, project = require_participant(registry_address, project_id, wallet, settings)
    if role != "client":
        raise HTTPException(status_code=403, detail="Only the project client may edit details")
    return project


def fetch_receipt(tx_hash: str, settings: Settings | None = None) -> dict[str, Any]:
    if not isinstance(tx_hash, str) or not tx_hash.startswith("0x") or len(tx_hash) != 66:
        raise HTTPException(status_code=400, detail="Invalid transaction hash")
    result = rpc_call("eth_getTransactionReceipt", [tx_hash], settings)
    if result is None:
        raise HTTPException(status_code=400, detail="Transaction receipt not found")
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Invalid transaction receipt")
    return result


def assert_successful_receipt(
    receipt: dict[str, Any],
    *,
    chain_id: int,
    contract_address: str,
    content_hash: str,
    settings: Settings | None = None,
) -> None:
    config = settings or get_settings()
    if chain_id != config.chain_id:
        raise HTTPException(status_code=400, detail="Unexpected chain id")
    status = receipt.get("status")
    if status not in (1, "0x1", "1"):
        raise HTTPException(status_code=400, detail="Transaction was not successful")
    expected = to_checksum_address(contract_address).lower()
    to_address = receipt.get("to")
    if isinstance(to_address, str) and to_checksum_address(to_address).lower() == expected:
        return
    for entry in receipt.get("logs") or []:
        address = entry.get("address")
        topics = entry.get("topics") or []
        data = entry.get("data") or ""
        if isinstance(address, str) and to_checksum_address(address).lower() == expected:
            blob = " ".join([*topics, data]).lower()
            if content_hash.lower() in blob:
                return
            return
    raise HTTPException(
        status_code=400, detail="Transaction does not involve the expected contract"
    )
