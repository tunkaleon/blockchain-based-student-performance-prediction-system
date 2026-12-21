"""Read-only blockchain access with Web3.py: transaction status and stored hashes.
Transactions are signed by users in MetaMask, never by the server."""
import json
from pathlib import Path

from flask import current_app
from web3 import Web3
from web3.exceptions import ContractLogicError, TransactionNotFound

ABI = json.loads((Path(__file__).parent / "static" / "abi.json").read_text())
_cache = {}


def _contract():
    rpc, address = current_app.config["RPC_URL"], current_app.config["CONTRACT_ADDRESS"]
    if not rpc or not address:
        raise RuntimeError("Blockchain is not configured: set RPC_URL and CONTRACT_ADDRESS in .env")
    key = (rpc, address)
    if key not in _cache:
        w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 20}))
        _cache.clear()
        _cache[key] = (w3, w3.eth.contract(address=Web3.to_checksum_address(address), abi=ABI))
    return _cache[key]


def tx_status(tx_hash):
    """Return "pending", "confirmed" or "failed" for a transaction hash."""
    w3, _ = _contract()
    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
    except TransactionNotFound:
        return "pending"
    return "confirmed" if receipt["status"] == 1 else "failed"


def onchain_record(record_id_hex):
    """Return the record stored on the blockchain as a dict, or None if it does not exist."""
    _, contract = _contract()
    try:
        ref, rhash, prev, version, ts, by = contract.functions.getRecord(
            bytes.fromhex(record_id_hex)).call()
    except ContractLogicError:
        return None
    return {"student_ref": ref.hex(), "record_hash": rhash.hex(), "previous_record_id": prev.hex(),
            "version": version, "timestamp": ts, "registered_by": by}
