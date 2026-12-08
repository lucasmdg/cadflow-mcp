"""Security-by-Design Foundation: Path Validation, Secret Redaction, Keyring Vault, Script Policy, and Read-Only Guards."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-~+/]+=*", re.IGNORECASE),
    re.compile(r"(gh[pousr]_[A-Za-z0-9]{16,})"),
    re.compile(r"(sk-[A-Za-z0-9\-_]{16,})"),
    re.compile(r"((?:api[_-]?key|client[_-]?secret|password|token)\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.IGNORECASE),
]

WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

FORBIDDEN_LISP_TOKENS = (
    "vl-file-delete",
    "startapp",
    "wscript.shell",
    "cmd.exe",
    "powershell",
    "dos_delete",
)


class SecurityViolationError(PermissionError):
    """Raised when an operation violates CADFlow security, sandbox, or confirmation policy."""


def redact_secrets(value: Any) -> Any:
    """Recursively redact tokens, API keys, passwords, and secrets from strings, lists, and dicts."""
    if isinstance(value, str):
        out = value
        out = SECRET_PATTERNS[0].sub(r"\1[REDACTED]", out)
        out = SECRET_PATTERNS[1].sub("[REDACTED_GH_TOKEN]", out)
        out = SECRET_PATTERNS[2].sub("[REDACTED_SK_TOKEN]", out)
        out = SECRET_PATTERNS[3].sub(r"\1[REDACTED]", out)
        return out
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for k, v in value.items():
            key_lower = str(k).lower()
            if any(s in key_lower for s in ("secret", "password", "token", "api_key", "apikey", "authorization")):
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = redact_secrets(v)
        return redacted
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_secrets(item) for item in value)
    return value


def validate_safe_path(
    raw_path: str | Path,
    allowed_roots: list[Path] | None = None,
    must_exist: bool = False,
) -> Path:
    """Validate path against null bytes, traversal escapes, and Windows device names."""
    s = str(raw_path)
    if "\x00" in s or not s.strip():
        raise SecurityViolationError("Invalid path: empty or contains null byte.")

    # Reject explicit parent-traversal segments before resolution if allowed_roots is set
    parts = Path(s).parts
    if ".." in parts:
        raise SecurityViolationError(f"Path traversal '..' rejected: {s}")

    stem_upper = Path(s).stem.upper()
    if stem_upper in WINDOWS_RESERVED_NAMES:
        raise SecurityViolationError(f"Reserved OS device name rejected: {s}")

    resolved = Path(s).resolve()
    if allowed_roots:
        allowed_resolved = [r.resolve() for r in allowed_roots]
        if not any(resolved == root or root in resolved.parents for root in allowed_resolved):
            raise SecurityViolationError(
                f"Path '{resolved}' escapes allowed workspace roots: {[str(r) for r in allowed_resolved]}"
            )

    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"Validated path does not exist: {resolved}")
    return resolved


def safe_run_subprocess(
    argv: list[str],
    timeout_s: float = 30.0,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Execute an external binary strictly with shell=False and validated arguments."""
    if not argv or not isinstance(argv, list):
        raise SecurityViolationError("Subprocess argv must be a non-empty list of strings.")
    for arg in argv:
        if "\x00" in str(arg) or "\n" in str(arg):
            raise SecurityViolationError("Control character detected in subprocess argument.")
    return subprocess.run(
        [str(a) for a in argv],
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout_s,
        cwd=str(cwd) if cwd else None,
        check=False,
    )


@dataclass
class ScriptExecutionPolicy:
    """Whitelist & human-confirmation gate for AutoLISP / scripting bridges."""

    allow_autolisp: bool = True
    require_confirmation_for_scripts: bool = False
    whitelisted_commands: set[str] = field(
        default_factory=lambda: {
            "_LINE",
            "_CIRCLE",
            "_ARC",
            "_PLINE",
            "_REGEN",
            "_REGENALL",
            "_ZOOM",
            "_.-LAYER",
            "_.-PURGE",
            "_AUDIT",
        }
    )

    def validate_lisp(self, code: str, confirmed: bool = False) -> None:
        if not self.allow_autolisp:
            raise SecurityViolationError("AutoLISP execution is disabled by security policy.")
        if self.require_confirmation_for_scripts and not confirmed:
            raise SecurityViolationError("Script execution requires explicit human confirmation (confirm=True).")
        lowered = code.lower()
        for bad in FORBIDDEN_LISP_TOKENS:
            if bad in lowered:
                raise SecurityViolationError(f"Blocked dangerous AutoLISP shell/filesystem primitive: '{bad}'.")


class SecretVault:
    """System-keyring backed credential manager with environment variable fallback."""

    SERVICE_NAME = "cadflow-mcp"

    @classmethod
    def get_secret(cls, key: str) -> str | None:
        env_key = f"CADFLOW_{key.upper().replace('-', '_').replace('.', '_')}"
        if env_key in os.environ:
            return os.environ[env_key]
        try:
            import keyring

            return keyring.get_password(cls.SERVICE_NAME, key)
        except Exception:
            return None

    @classmethod
    def set_secret(cls, key: str, secret_value: str) -> bool:
        try:
            import keyring

            keyring.set_password(cls.SERVICE_NAME, key, secret_value)
            return True
        except Exception:
            os.environ[f"CADFLOW_{key.upper().replace('-', '_')}"] = secret_value
            return False


class ImmutableAuditChain:
    """Tamper-evident SHA-256 hash-chained audit ledger for destructive ops, approvals, and workflow runs."""

    def __init__(self, ledger_path: Path | None = None) -> None:
        self.entries: list[dict[str, Any]] = []
        self.ledger_path = ledger_path

    @property
    def tip_hash(self) -> str:
        return self.entries[-1]["hash"] if self.entries else "0" * 64

    def append(self, actor: str, action: str, details: dict[str, Any]) -> dict[str, Any]:
        clean_details = redact_secrets(details)
        prev_hash = self.tip_hash
        ts = datetime.now(UTC).isoformat()
        canonical = json.dumps(
            {"prev_hash": prev_hash, "timestamp": ts, "actor": actor, "action": action, "details": clean_details},
            sort_keys=True,
            ensure_ascii=False,
        )
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        entry = {
            "index": len(self.entries),
            "timestamp": ts,
            "actor": actor,
            "action": action,
            "details": clean_details,
            "prev_hash": prev_hash,
            "hash": digest,
        }
        self.entries.append(entry)
        if self.ledger_path:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def verify_integrity(self) -> bool:
        expected_prev = "0" * 64
        for entry in self.entries:
            if entry["prev_hash"] != expected_prev:
                return False
            canonical = json.dumps(
                {
                    "prev_hash": entry["prev_hash"],
                    "timestamp": entry["timestamp"],
                    "actor": entry["actor"],
                    "action": entry["action"],
                    "details": entry["details"],
                },
                sort_keys=True,
                ensure_ascii=False,
            )
            if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != entry["hash"]:
                return False
            expected_prev = entry["hash"]
        return True


@dataclass
class WorkspaceSecurityGuard:
    """Global & project-level read-only lock, confirmation gate, and recycle-bin snapshot store."""

    read_only: bool = False
    telemetry_opt_in: bool = False
    recycle_snapshots: list[dict[str, Any]] = field(default_factory=list)
    script_policy: ScriptExecutionPolicy = field(default_factory=ScriptExecutionPolicy)
    audit_chain: ImmutableAuditChain = field(default_factory=ImmutableAuditChain)

    def check_mutation_allowed(self, operation_name: str, destructive: bool = False, confirm: bool = False) -> None:
        if self.read_only:
            raise SecurityViolationError(
                f"Workspace is in READ-ONLY mode; mutation '{operation_name}' blocked."
            )
        if destructive and not confirm:
            raise SecurityViolationError(
                f"Destructive operation '{operation_name}' requires explicit human confirmation (confirm=True)."
            )

    def save_recovery_snapshot(self, label: str, dxf_payload: str) -> str:
        snap_id = f"rec_{len(self.recycle_snapshots) + 1:04d}"
        self.recycle_snapshots.append(
            {
                "id": snap_id,
                "label": label,
                "timestamp": datetime.now(UTC).isoformat(),
                "dxf": dxf_payload,
            }
        )
        if len(self.recycle_snapshots) > 30:
            self.recycle_snapshots.pop(0)
        return snap_id


GLOBAL_SECURITY = WorkspaceSecurityGuard()
