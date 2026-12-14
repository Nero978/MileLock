"""Resolve IDs from mined events, never from predicted counters or draft numbers."""

from eth_abi import decode, encode
from eth_abi.exceptions import DecodingError
from eth_utils import keccak, to_checksum_address
from fastapi import HTTPException

from app.routes.content.delegation import resolve_call
from app.utils.chain import require_participant, rpc_call


def selector(signature):
    return "0x" + keccak(text=signature)[:4].hex()


def check(condition):
    if not condition:
        raise HTTPException(409, "Transaction does not match the milestone terms")


def read(contract, signature, args, outputs, settings, *, block="latest"):
    data = selector(signature) + encode(["uint256"] * len(args), args).hex()
    raw = rpc_call("eth_call", [{"to": contract, "data": data}, block], settings)
    try:
        return decode(outputs, bytes.fromhex(raw[2:]))
    except (DecodingError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Invalid contract response") from exc


def verify_terms(row, request, receipt, wallet, settings):
    registry = to_checksum_address(request.terms.registry)
    project_id = request.terms.project_id
    role, _ = require_participant(registry, project_id, wallet, settings)
    change = row["kind"] == "change_order"
    check(change or row["kind"] == "milestone_terms")
    if role not in (("client", "freelancer") if change else ("client",)):
        raise HTTPException(403, "Not authorized to publish these terms")

    contract = row["contract_address"]
    if change:
        # Check both directions so an unrelated registry cannot claim a proposal.
        (manager,) = read(registry, "changeOrders()", [], ["address"], settings)
        check(to_checksum_address(manager) == contract)
        (owner,) = read(contract, "registry()", [], ["address"], settings)
        check(to_checksum_address(owner) == registry)
    else:
        check(contract == registry)

    tx = rpc_call("eth_getTransactionByHash", [request.tx_hash], settings)
    check(tx and tx.get("hash", "").lower() == request.tx_hash.lower())
    check(receipt.get("transactionHash", "").lower() == request.tx_hash.lower())
    target = (tx.get("to") or "").lower()
    check(target and target == (receipt.get("to") or "").lower())
    check(tx.get("from", "").lower() == wallet.lower())
    check(int(tx.get("chainId", "0x0"), 16) == settings.chain_id)
    wrapped = target != contract.lower()
    digest = bytes.fromhex(row["content_hash"][2:])
    calldata = resolve_call(tx, contract, settings.chain_id)
    if calldata is not None:
        method = "propose" if change else "addMilestone"
        check(calldata.startswith(selector(method + "(uint256,uint256,uint64,bytes32)")))
        check(len(calldata) == 266)
        try:
            subject, amount, due, supplied = decode(
                ["uint256", "uint256", "uint64", "bytes32"], bytes.fromhex(calldata[10:])
            )
        except DecodingError as exc:
            raise HTTPException(409, "Invalid terms calldata") from exc
        check(supplied == digest)

    event = "Proposed(uint256,uint256)" if change else "TermsRecorded(uint256,uint64)"
    topic = "0x" + keccak(text=event).hex()
    logs = [
        log
        for log in receipt.get("logs", [])
        if not log.get("removed")
        and log["address"].lower() == contract.lower()
        and log.get("topics")
        and log["topics"][0] == topic
    ]
    check(len(logs) == 1)
    log = logs[0]
    topics = log["topics"]
    check(len(topics) == (3 if change else 2))
    milestone = int(topics[-1], 16)
    proposal = 0
    base = 0
    if change:
        proposal = int(topics[1], 16)
        if wrapped:
            # propose emits ApprovalSet immediately after Proposed for msg.sender.
            logs = receipt["logs"]
            index = logs.index(log) + 1
            check(index < len(logs))
            approval = logs[index]
            check(not approval.get("removed") and approval["address"].lower() == contract.lower())
            check(
                approval["topics"]
                == [
                    "0x" + keccak(text="ApprovalSet(uint256,address,bool)").hex(),
                    f"0x{proposal:064x}",
                    f"0x{int(wallet, 16):064x}",
                ]
                and int(approval["data"], 16) == 1
            )
        if calldata is not None:
            check(milestone == subject)
        values = read(
            contract,
            "proposals(uint256)",
            [proposal],
            ["uint256", "uint256", "uint64", "uint64", "bytes32", "bool", "bool", "bool"],
            settings,
        )
        if calldata is None:
            amount, due = values[1], values[3]
        base = values[2]
        check(values[:5] == (milestone, amount, base, due, digest))
        terms = read(
            registry,
            "getTerms(uint256)",
            [milestone],
            ["uint256", "uint256", "uint64", "uint64", "bytes32"],
            settings,
        )
        check(terms[0] == project_id)
    else:
        check(int(log["data"], 16) == 1)
        if calldata is None:
            # Fail closed if the node lacks historical state or a later change
            # in this same block has already overwritten the initial terms.
            check(bool(receipt.get("blockNumber")))
            subject, amount, due, version, recorded = read(
                registry,
                "getTerms(uint256)",
                [milestone],
                ["uint256", "uint256", "uint64", "uint64", "bytes32"],
                settings,
                block=receipt["blockNumber"],
            )
            check(version == 1 and recorded == digest)
        check(subject == project_id)
    return dict(
        content_id=row["id"],
        chain_id=settings.chain_id,
        registry=registry,
        project_id=str(project_id),
        milestone_id=str(milestone),
        proposal_id=str(proposal),
        base_version=str(base),
        amount=str(amount),
        due_at=str(due),
    )
