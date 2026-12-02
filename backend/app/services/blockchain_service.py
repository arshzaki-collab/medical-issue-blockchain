"""Web3 blockchain integration service for MedicalRecords.sol."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from eth_account import Account
from web3 import Web3
from web3.exceptions import ContractLogicError, Web3Exception

from app.core.config import get_settings


class BlockchainUnavailableError(RuntimeError):
    """Raised when the local Ethereum/Hardhat RPC node or contract is unavailable."""


class BlockchainService:
    """Interacts with the deployed MedicalRecords.sol smart contract via Web3."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _load_deployment(self) -> Dict[str, Any]:
        deploy_path = Path(self.settings.BLOCKCHAIN_DEPLOYMENT_FILE)
        if not deploy_path.is_file():
            raise BlockchainUnavailableError(
                f"Smart contract deployment file not found at {deploy_path}. "
                "Deploy the contract first with `cd blockchain && npx hardhat run scripts/deploy.ts --network localhost`."
            )
        return json.loads(deploy_path.read_text(encoding="utf-8"))

    def _get_client(self):
        deployment = self._load_deployment()
        address = self.settings.MEDICAL_RECORDS_CONTRACT_ADDRESS or deployment.get("address")
        if not address:
            raise BlockchainUnavailableError("Contract address is not configured.")

        w3 = Web3(Web3.HTTPProvider(self.settings.BLOCKCHAIN_RPC_URL, request_kwargs={"timeout": 10}))
        if not w3.is_connected():
            raise BlockchainUnavailableError(
                f"Blockchain RPC node is unreachable at {self.settings.BLOCKCHAIN_RPC_URL}."
            )

        checksum_addr = Web3.to_checksum_address(address)
        code = w3.eth.get_code(checksum_addr)
        if not code or code == b"\x00":
            raise BlockchainUnavailableError(
                f"No contract bytecode found at {checksum_addr} on {self.settings.BLOCKCHAIN_RPC_URL}."
            )

        contract = w3.eth.contract(address=checksum_addr, abi=deployment["abi"])
        signer = Account.from_key(self.settings.BLOCKCHAIN_SIGNER_PRIVATE_KEY)
        return w3, contract, signer, checksum_addr

    @staticmethod
    def to_bytes32_from_text(value: str) -> bytes:
        return Web3.keccak(text=value)

    @staticmethod
    def to_bytes32_from_sha256_hex(hex_digest: str) -> bytes:
        clean = hex_digest.removeprefix("0x")
        raw = bytes.fromhex(clean)
        if len(raw) != 32:
            raise ValueError(f"Expected 32-byte SHA-256 hex digest, got {len(raw)} bytes.")
        return raw

    def get_status(self) -> Dict[str, Any]:
        try:
            w3, contract, signer, addr = self._get_client()
            block_number = int(w3.eth.block_number)
            record_count = int(contract.functions.getRecordCount().call())
            authorized, org_id = contract.functions.isDoctorAuthorized(signer.address).call()
            return {
                "connected": True,
                "rpc_url": self.settings.BLOCKCHAIN_RPC_URL,
                "chain_id": int(w3.eth.chain_id),
                "block_number": block_number,
                "contract_address": addr,
                "signer_address": signer.address,
                "signer_authorized": bool(authorized),
                "signer_org_id": "0x" + org_id.hex(),
                "onchain_record_count": record_count,
                "error": None,
            }
        except Exception as exc:
            return {
                "connected": False,
                "rpc_url": self.settings.BLOCKCHAIN_RPC_URL,
                "chain_id": self.settings.BLOCKCHAIN_CHAIN_ID,
                "block_number": None,
                "contract_address": self.settings.MEDICAL_RECORDS_CONTRACT_ADDRESS or None,
                "signer_address": None,
                "signer_authorized": False,
                "signer_org_id": None,
                "onchain_record_count": None,
                "error": str(exc),
            }

    def store_medical_record(
        self,
        record_id_str: str,
        patient_pseudo_id: str,
        record_hash_hex: str,
        model_version: str,
    ) -> Dict[str, Any]:
        w3, contract, signer, contract_addr = self._get_client()

        chain_record_id = self.to_bytes32_from_text(record_id_str)
        patient_pseudo_hash = self.to_bytes32_from_text(patient_pseudo_id)
        record_hash_bytes = self.to_bytes32_from_sha256_hex(record_hash_hex)
        model_version_hash = self.to_bytes32_from_text(model_version)

        try:
            nonce = w3.eth.get_transaction_count(signer.address)
            fn = contract.functions.storeMedicalRecord(
                chain_record_id,
                patient_pseudo_hash,
                record_hash_bytes,
                model_version_hash,
            )
            tx = fn.build_transaction(
                {
                    "from": signer.address,
                    "nonce": nonce,
                    "chainId": int(w3.eth.chain_id),
                    "gas": 500000,
                    "gasPrice": w3.eth.gas_price,
                }
            )
            signed = signer.sign_transaction(tx)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)

            if int(receipt.status) != 1:
                raise RuntimeError("Blockchain transaction reverted during execution.")

            meta = contract.functions.getRecordMetadata(chain_record_id).call()
            onchain_timestamp = int(meta[6])

            return {
                "tx_hash": "0x" + tx_hash.hex().removeprefix("0x"),
                "block_number": int(receipt.blockNumber),
                "gas_used": int(receipt.gasUsed),
                "contract_address": contract_addr,
                "chain_record_id_hex": "0x" + chain_record_id.hex(),
                "patient_pseudo_id_hash_hex": "0x" + patient_pseudo_hash.hex(),
                "record_hash_hex": "0x" + record_hash_bytes.hex(),
                "submitted_by_address": signer.address,
                "onchain_timestamp": onchain_timestamp,
                "status": "CONFIRMED",
            }
        except ContractLogicError as exc:
            raise RuntimeError(f"Smart contract rejected transaction: {exc}") from exc
        except Web3Exception as exc:
            raise BlockchainUnavailableError(f"Web3 communication failed: {exc}") from exc

    def verify_medical_record(
        self,
        record_id_str: str,
        recomputed_record_hash_hex: str,
    ) -> Dict[str, Any]:
        w3, contract, _signer, contract_addr = self._get_client()
        chain_record_id = self.to_bytes32_from_text(record_id_str)
        expected_bytes = self.to_bytes32_from_sha256_hex(recomputed_record_hash_hex)

        try:
            valid, stored_hash_bytes, onchain_ts, submitted_by = (
                contract.functions.verifyMedicalRecord(
                    chain_record_id, expected_bytes
                ).call()
            )
            return {
                "onchain_exists": True,
                "integrity_valid": bool(valid),
                "stored_hash_hex": "0x" + stored_hash_bytes.hex(),
                "recomputed_hash_hex": "0x" + expected_bytes.hex(),
                "onchain_timestamp": int(onchain_ts),
                "submitted_by": submitted_by,
                "contract_address": contract_addr,
            }
        except ContractLogicError as exc:
            return {
                "onchain_exists": False,
                "integrity_valid": False,
                "stored_hash_hex": None,
                "recomputed_hash_hex": "0x" + expected_bytes.hex(),
                "onchain_timestamp": None,
                "submitted_by": None,
                "contract_address": contract_addr,
                "error": str(exc),
            }
