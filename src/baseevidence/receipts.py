"""Structural provenance-receipt validation; no re-retrieval or authentication."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from baseevidence.audit import parse_json

HEX64 = re.compile(r"[0-9a-f]{64}")
SUMMARY_SCHEMA = "baseevidence-receipt-verification/1"
LIMITS = ["Structural validation checks declared retrieval URLs, digests and record fields.",
          "A receipt hash proves which response was retrieved, never that an interpretation of it is correct.",
          "Record-to-study-card binding and source truth are not authenticated by this report."]


def _retrieval_urls(receipt, name):
    listed = receipt.get("queries") or receipt.get("urls") or []
    urls = ([receipt["url"]] if isinstance(receipt.get("url"), str) else []) + [u for u in listed if isinstance(u, str)]
    if not urls:
        raise ValueError(f"{name}: needs a retrieval URL")
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "www.ebi.ac.uk" or "/europepmc/webservices/rest/" not in parsed.path:
            raise ValueError(f"{name}: retrieval must be an HTTPS Europe PMC REST URL")
    return urls


def validate_receipt(receipt, name, base_dir=None):
    """Structural checks on one provenance receipt; never re-retrieval.

    A hash proves which response was retrieved, not that any interpretation of
    it is correct. Record-to-card binding and source truth are not
    authenticated. Receipts that retain response bytes are bound by a local
    hash check against response_path; no network retrieval occurs here.
    """
    if not isinstance(receipt, dict):
        raise ValueError(f"{name}: receipt must be an object")  # noqa: TRY004 -- malformed external data is a CLI validation error
    _retrieval_urls(receipt, name)
    digest_fields = [key for key in ("response_sha256", "records_sha256") if key in receipt]
    if not digest_fields:
        raise ValueError(f"{name}: needs a 64-hex response or records SHA-256")
    for key in digest_fields:
        if not isinstance(receipt[key], str) or not HEX64.fullmatch(receipt[key]):
            raise ValueError(f"{name}: {key} must be a lowercase 64-hex SHA-256")
    response_path = receipt.get("response_path")
    if response_path is not None:
        if not isinstance(response_path, str) or not response_path.strip():
            raise ValueError(f"{name}: response_path must be a nonempty relative path")
        if "response_sha256" not in receipt:
            raise ValueError(f"{name}: response_path receipts need a 64-hex response_sha256")
        if base_dir is None:
            raise ValueError(f"{name}: response_path needs the receipt directory for local verification")
        retained = Path(base_dir) / response_path
        if not retained.is_file():
            raise ValueError(f"{name}: retained response bytes not found at {response_path}")
        if hashlib.sha256(retained.read_bytes()).hexdigest() != receipt["response_sha256"]:
            raise ValueError(f"{name}: response_sha256 does not bind the retained response bytes")
    scope = receipt.get("scope")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError(f"{name}: needs a scope statement")
    if "retrieved_utc" not in receipt:
        raise ValueError(f"{name}: needs retrieved_utc")
    try:
        datetime.fromisoformat(receipt["retrieved_utc"])
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name}: retrieved_utc must be ISO format") from error
    records = receipt.get("records")
    if records is None:
        if "records_sha256" in receipt:
            raise ValueError(f"{name}: records_sha256 requires the committed records block")
        return
    if not isinstance(records, list) or not records:
        raise ValueError(f"{name}: records must be a nonempty list")
    for record in records:
        if not isinstance(record, dict) or not str(record.get("id", "")).strip() or not str(record.get("title", "")).strip():
            raise ValueError(f"{name}: every record needs id and title")  # noqa: TRY004 -- malformed external data is a CLI validation error
    if "records_sha256" in receipt:
        if _records_digest(records) != receipt["records_sha256"]:
            raise ValueError(f"{name}: records_sha256 does not bind the committed record block")


def _records_digest(records):
    encoded = json.dumps(records, indent=2, allow_nan=False) + "\n"
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _unique_paths(paths):
    paths = [Path(path) for path in paths]
    basename_counts = Counter(path.name for path in paths)
    duplicates = sorted(name for name, count in basename_counts.items() if count > 1)
    if duplicates:
        names = ", ".join(repr(name) for name in duplicates)
        raise ValueError(f"Duplicate receipt basename(s): {names}; receipt paths must have unique basenames")
    return paths


def _inspect_receipt(path):
    """Per-file facts for the machine-readable summary; never re-retrieval."""
    entry = {"file": path.name, "sha256": None, "format_ok": False,
             "records_block_ok": None, "status": ""}
    try:
        raw = path.read_bytes()
    except OSError as error:
        entry["status"] = str(error)
        return entry
    entry["sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        receipt = parse_json(raw)
    except (ValueError, OSError) as error:
        entry["status"] = str(error)
        return entry
    if isinstance(receipt, dict) and "records_sha256" in receipt:
        records = receipt.get("records")
        declared = receipt.get("records_sha256")
        try:
            binds = (isinstance(records, list) and bool(records)
                     and isinstance(declared, str) and HEX64.fullmatch(declared) is not None
                     and _records_digest(records) == declared)
        except (TypeError, ValueError):
            binds = False
        entry["records_block_ok"] = bool(binds)
    try:
        validate_receipt(receipt, path.name, base_dir=path.parent)
    except (ValueError, OSError) as error:
        entry["status"] = str(error)
        return entry
    entry["format_ok"] = True
    entry["status"] = "verified"
    return entry


def verify_receipts(paths):
    """Validate receipt files structurally and report names, not source truth."""
    results = {entry["file"]: entry["status"] for entry in map(_inspect_receipt, _unique_paths(paths))}
    return {"schema_version": 1, "status": "receipt_integrity_reported_not_retrieved",
            "receipts": dict(sorted(results.items())),
            "failures": sorted(name for name, result in results.items() if result != "verified"),
            "limits": list(LIMITS)}


def verification_summary(paths):
    """Deterministic machine-readable receipt verification; no source-truth claim."""
    entries = sorted((_inspect_receipt(path) for path in _unique_paths(paths)),
                     key=lambda entry: entry["file"])
    verified = sum(1 for entry in entries if entry["format_ok"])
    return {"schema": SUMMARY_SCHEMA,
            "status": "receipt_integrity_reported_not_retrieved",
            "totals": {"receipts": len(entries), "verified": verified,
                       "failed": len(entries) - verified},
            "receipts": entries,
            "limits": list(LIMITS)}