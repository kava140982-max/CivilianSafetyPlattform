#!/usr/bin/env python3
"""Ed25519-signed manifest envelopes with explicit trust and version binding."""
from __future__ import annotations
import base64, hashlib, json, re
from typing import Any, Mapping
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from module_registry import validate_manifest

SCHEMA = "signed-module-manifest/1.0"
_KEY = re.compile(r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$")
class SignatureError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        self.code, self.field = code, field
        super().__init__(message)

def _canonical(manifest: Mapping[str, Any]) -> bytes:
    return json.dumps(validate_manifest(manifest), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

def manifest_digest(manifest: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical(manifest)).hexdigest()

def public_key_bytes(key: Ed25519PublicKey) -> bytes:
    return key.public_bytes(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)

def private_key_bytes(key: Ed25519PrivateKey) -> bytes:
    return key.private_bytes(encoding=serialization.Encoding.Raw, format=serialization.PrivateFormat.Raw, encryption_algorithm=serialization.NoEncryption())

def sign_manifest(manifest: Mapping[str, Any], key_id: str, private_key: Ed25519PrivateKey, *, release_id: str) -> dict[str, Any]:
    if not isinstance(key_id, str) or _KEY.fullmatch(key_id) is None: raise SignatureError("INVALID_KEY_ID", "invalid key_id")
    if not isinstance(release_id, str) or not release_id: raise SignatureError("INVALID_RELEASE_ID", "release_id must be non-empty")
    normalized = validate_manifest(manifest)
    payload = {"schema": SCHEMA, "manifest": normalized, "manifest_sha256": manifest_digest(normalized), "key_id": key_id, "release_id": release_id}
    signing_bytes = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    payload["signature"] = base64.b64encode(private_key.sign(signing_bytes)).decode("ascii")
    return payload

def verify_signed_manifest(envelope: Mapping[str, Any], trusted_keys: Mapping[str, bytes | Ed25519PublicKey], *, allowed_releases: set[str] | frozenset[str] | None = None) -> dict[str, Any]:
    required = {"schema", "manifest", "manifest_sha256", "key_id", "release_id", "signature"}
    if not isinstance(envelope, Mapping) or set(envelope) != required: raise SignatureError("ENVELOPE_KEYS_INVALID", "signed envelope keys must be exact")
    if envelope["schema"] != SCHEMA: raise SignatureError("UNSUPPORTED_SIGNATURE_SCHEMA", "unsupported signed manifest schema")
    key_id = envelope["key_id"]
    if not isinstance(key_id, str) or _KEY.fullmatch(key_id) is None or key_id not in trusted_keys: raise SignatureError("UNTRUSTED_KEY", "key_id is not trusted", "key_id")
    release_id = envelope["release_id"]
    if not isinstance(release_id, str) or not release_id or (allowed_releases is not None and release_id not in allowed_releases): raise SignatureError("UNTRUSTED_RELEASE", "release identity is not trusted", "release_id")
    manifest = validate_manifest(envelope["manifest"])
    digest = manifest_digest(manifest)
    if envelope["manifest_sha256"] != digest: raise SignatureError("MANIFEST_DIGEST_MISMATCH", "manifest digest does not match")
    try: signature = base64.b64decode(envelope["signature"], validate=True)
    except Exception as exc: raise SignatureError("INVALID_SIGNATURE_ENCODING", "signature is not valid base64") from exc
    payload = {"schema": SCHEMA, "manifest": manifest, "manifest_sha256": digest, "key_id": key_id, "release_id": release_id}
    signing_bytes = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    key = trusted_keys[key_id]
    if isinstance(key, bytes): key = Ed25519PublicKey.from_public_bytes(key)
    try: key.verify(signature, signing_bytes)
    except (InvalidSignature, ValueError) as exc: raise SignatureError("SIGNATURE_INVALID", "manifest signature verification failed") from exc
    return manifest
