"""Verify a milestone action against the deployed contracts before sharing its original."""

from eth_abi import decode, encode
from eth_utils import keccak, to_checksum_address
from fastapi import HTTPException

from app.routes.content.delegation import resolve_call
from app.routes.content.terms import read, selector
from app.utils.chain import require_participant, rpc_call

ROLES = {
    "delivery": ("freelancer",),
    "rework": ("client",),
    "approval": ("client",),
    "evidence": ("client", "freelancer"),
    "ruling": ("arbitrator",),
}


def check(valid):
    if not valid:
        raise HTTPException(409, "Transaction does not match the milestone action")


def verify_activity(row, request, receipt, wallet, fields, settings):
    context = request.activity
    registry = to_checksum_address(context.registry)
    mid = context.milestone_id
    kind = row["kind"]
    role, _ = require_participant(registry, context.project_id, wallet, settings)
    if role not in ROLES.get(kind, ()):
        raise HTTPException(403, "Not authorized for this milestone action")

    def address(owner, getter):
        return to_checksum_address(read(owner, getter + "()", [], ["address"], settings)[0])

    # The configured change manager points to this deployment's escrow.
    escrow = address(address(registry, "changeOrders"), "escrow")
    check(address(escrow, "registry") == registry)
    contract = address(escrow, "disputeResolution") if kind in ("evidence", "ruling") else escrow
    check(contract == row["contract_address"])
    terms = read(
        registry,
        "getTerms(uint256)",
        [mid],
        ["uint256", "uint256", "uint64", "uint64", "bytes32"],
        settings,
    )
    check(terms[0] == context.project_id)
    tx = rpc_call("eth_getTransactionByHash", [request.tx_hash], settings)
    check(
        tx and tx["hash"].lower() == receipt["transactionHash"].lower() == request.tx_hash.lower()
    )
    check(tx["from"].lower() == wallet.lower() and int(tx["chainId"], 16) == settings.chain_id)
    target = (tx.get("to") or "").lower()
    check(target and target == (receipt.get("to") or "").lower())
    # A type-4 wallet can route rule() through an executor. Only the registered
    # arbitrator can trigger RulingIssued, and resolve emits the matching Settled.
    calldata = resolve_call(tx, contract, settings.chain_id)
    check(calldata is not None or kind == "ruling")

    def call(method, types, values):
        signature = method + "(uint256," + ",".join(types) + ")"
        expected = selector(signature) + encode(["uint256", *types], [mid, *values]).hex()
        return calldata == expected

    def event(owner, signature, participant=False):
        topics = ["0x" + keccak(text=signature).hex(), f"0x{mid:064x}"]
        if participant:
            topics.append(f"0x{int(wallet, 16):064x}")
        logs = [
            log
            for log in receipt["logs"]
            if not log.get("removed")
            and log["address"].lower() == owner.lower()
            and log["topics"] == topics
        ]
        check(len(logs) == 1)
        return logs[0]["data"].lower()

    digest = row["content_hash"]
    client = freelancer = None
    if kind == "delivery":
        check(call("submit", ["uint64", "bytes32"], [terms[3], bytes.fromhex(digest[2:])]))
        check(event(escrow, "Delivered(uint256,bytes32)") == digest)
    elif kind == "evidence":
        check(
            any(
                call(method, ["bytes32"], [bytes.fromhex(digest[2:])])
                for method in ("openDispute", "submitEvidence")
            )
        )
        check(event(contract, "EvidenceSubmitted(uint256,address,bytes32)", True) == digest)
    elif kind in ("rework", "approval"):
        # The contract takes the reviewed delivery digest, not a hash of the feedback.
        digest = fields["deliveryHash"]
        check(len(digest) == 66 and digest.startswith("0x"))
        check(
            call(
                "requestRework" if kind == "rework" else "approve",
                ["bytes32"],
                [bytes.fromhex(digest[2:])],
            )
        )
        if kind == "rework":
            check(event(escrow, "ReworkRequested(uint256)") == "0x")
    if kind in ("ruling", "approval"):
        data = event(escrow, "Settled(uint256,uint256,uint256)")
        check(len(data) == 130)
        client, freelancer = decode(["uint256", "uint256"], bytes.fromhex(data[2:]))
        check(client + freelancer == terms[1])
        if kind == "ruling":
            check(fields["share"] == str(freelancer))
            if calldata is not None:
                check(call("rule", ["uint256"], [freelancer]))
            check(event(contract, "RulingIssued(uint256,uint256)") == f"0x{freelancer:064x}")
            digest = None
        else:
            check(client == 0)
    return dict(
        content_id=row["id"],
        chain_id=settings.chain_id,
        registry=registry,
        project_id=str(context.project_id),
        milestone_id=str(mid),
        tx=request.tx_hash.lower(),
        block_no=int(receipt["blockNumber"], 16),
        tx_index=int(receipt["transactionIndex"], 16),
        chain_digest=digest,
        client_share=None if client is None else str(client),
        freelancer_share=None if freelancer is None else str(freelancer),
    )
