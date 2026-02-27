#!/usr/bin/env python3
"""
================================================================================
  copyright_manager.py — Cryptographic Copyright Protection System
================================================================================

  Author       : Hemin
  Project      : AI Resume & Cover Letter Builder
  Purpose      : Protects the COPYRIGHT.txt file with RSA-4096 digital
                 signatures. Any unauthorised edit is detected automatically
                 by this tool and by the pre-commit git hook.

  ARCHITECTURE (asymmetric RSA-4096 + PSS):
  ┌────────────────────────────────────────────────────────────────┐
  │  Private Key (AUTHOR ONLY — never committed to the repo)       │
  │    • Used to SIGN or RE-SIGN the copyright file                │
  │    • Used to GENERATE delegated edit-tokens for others         │
  │                                                                │
  │  Public Key  (committed to copyright/public_key.pem)          │
  │    • Used to VERIFY the signature — anyone can verify          │
  │    • Used to VERIFY delegated edit-tokens                      │
  └────────────────────────────────────────────────────────────────┘

  COMMANDS
  ────────
  init               Generate a brand-new RSA-4096 key pair and sign
                     copyright/COPYRIGHT.txt for the first time.

  verify             Verify the current COPYRIGHT.txt against its
                     stored signature.  Exit 0 = OK, Exit 1 = TAMPERED.

  sign               Re-sign COPYRIGHT.txt after author edits it
                     (requires --key <private_key.pem>).

  generate-token     Create a time-limited delegated edit token that
                     allows a specific person to edit the copyright once
                     (requires --key <private_key.pem>).

  use-token          Edit COPYRIGHT.txt using a delegated token
                     (requires --token <token_string> --new-content <file>).

  info               Show copyright details, signature metadata, and
                     whether the file is currently valid.

  USAGE EXAMPLES
  ──────────────
  # First-time setup (author only):
  python scripts/copyright_manager.py init

  # Verify integrity at any time:
  python scripts/copyright_manager.py verify

  # Re-sign after an authorised edit (provide path to your private key):
  python scripts/copyright_manager.py sign --key /path/to/private_key.pem

  # Generate a token to let 'alice@example.com' edit once, expires in 48 hours:
  python scripts/copyright_manager.py generate-token \\
      --key /path/to/private_key.pem \\
      --grantee "alice@example.com" \\
      --expires-hours 48

  # Alice uses the token to replace the copyright with new content:
  python scripts/copyright_manager.py use-token \\
      --token <token_string> \\
      --new-content new_copyright.txt

================================================================================
"""

import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import textwrap
from datetime import datetime, timezone, timedelta
from pathlib import Path


# ─── Dependency guard ────────────────────────────────────────────────────────
try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.backends import default_backend
    from cryptography.exceptions import InvalidSignature
except ImportError:
    print(
        "\n[ERROR] The 'cryptography' package is required.\n"
        "        Install it with:  pip install cryptography\n"
    )
    sys.exit(1)

# ─── Path constants ───────────────────────────────────────────────────────────
REPO_ROOT      = Path(__file__).resolve().parent.parent
COPYRIGHT_DIR  = REPO_ROOT / "copyright"
COPYRIGHT_FILE = COPYRIGHT_DIR / "COPYRIGHT.txt"
SIG_FILE       = COPYRIGHT_DIR / "COPYRIGHT.sig"
PUBLIC_KEY_FILE= COPYRIGHT_DIR / "public_key.pem"
META_FILE      = COPYRIGHT_DIR / "COPYRIGHT.meta.json"
USED_TOKENS    = COPYRIGHT_DIR / ".used_tokens.json"   # tracks spent tokens

# ─── RSA signature helpers ───────────────────────────────────────────────────

def _pss_padding():
    return padding.PSS(
        mgf=padding.MGF1(hashes.SHA256()),
        salt_length=padding.PSS.MAX_LENGTH,
    )


def _sign_bytes(private_key, data: bytes) -> bytes:
    return private_key.sign(data, _pss_padding(), hashes.SHA256())


def _verify_bytes(public_key, data: bytes, signature: bytes) -> bool:
    try:
        public_key.verify(signature, data, _pss_padding(), hashes.SHA256())
        return True
    except InvalidSignature:
        return False


def _load_private_key(path: str):
    key_path = Path(path)
    if not key_path.exists():
        _die(f"Private key not found: {path}")
    with open(key_path, "rb") as f:
        raw = f.read()
    try:
        key = serialization.load_pem_private_key(raw, password=None, backend=default_backend())
    except Exception:
        try:
            pw = input("Private key is password-protected. Enter passphrase: ").encode()
            key = serialization.load_pem_private_key(raw, password=pw, backend=default_backend())
        except Exception as exc:
            _die(f"Failed to load private key: {exc}")
    return key


def _load_public_key():
    if not PUBLIC_KEY_FILE.exists():
        _die(
            "Public key not found at copyright/public_key.pem.\n"
            "Run: python scripts/copyright_manager.py init"
        )
    with open(PUBLIC_KEY_FILE, "rb") as f:
        return serialization.load_pem_public_key(f.read(), backend=default_backend())


def _content_bytes() -> bytes:
    if not COPYRIGHT_FILE.exists():
        _die(f"COPYRIGHT.txt not found at: {COPYRIGHT_FILE}")
    return COPYRIGHT_FILE.read_bytes()


def _staged_bytes(rel_path: str) -> bytes | None:
    """
    Return the bytes of a file as it exists in the git staging area (index),
    or None if the file is not staged / git is unavailable.
    rel_path is relative to the repo root, e.g. 'copyright/COPYRIGHT.txt'
    """
    import shutil, subprocess
    git = shutil.which("git")
    if git is None:
        return None
    try:
        result = subprocess.run(
            [git, "show", f":{rel_path}"],
            capture_output=True,
            cwd=str(REPO_ROOT),
        )
        if result.returncode == 0:
            return result.stdout
        return None
    except Exception:
        return None


def _fingerprint(data: bytes) -> str:
    """SHA-256 hex digest — used as a human-readable content hash."""
    return hashlib.sha256(data).hexdigest()


def _die(msg: str):
    print(f"\n[ERROR] {msg}\n")
    sys.exit(1)


def _ok(msg: str):
    print(f"\n[OK]  {msg}\n")


def _warn(msg: str):
    print(f"\n[WARN]  {msg}\n")


# ─── Token helpers ────────────────────────────────────────────────────────────

def _encode_token(payload: dict, private_key) -> str:
    """
    Token format:   base64url(json_payload) . base64url(RSA-PSS signature)
    """
    payload_json  = json.dumps(payload, separators=(",", ":")).encode()
    payload_b64   = base64.urlsafe_b64encode(payload_json).decode()
    sig_bytes     = _sign_bytes(private_key, payload_json)
    sig_b64       = base64.urlsafe_b64encode(sig_bytes).decode()
    return f"{payload_b64}.{sig_b64}"


def _decode_token(token_str: str, public_key) -> dict:
    """Verify and decode a token. Raises ValueError on failure."""
    try:
        payload_b64, sig_b64 = token_str.rsplit(".", 1)
    except ValueError:
        raise ValueError("Malformed token: missing '.' separator.")

    payload_json = base64.urlsafe_b64decode(payload_b64 + "==")
    sig_bytes    = base64.urlsafe_b64decode(sig_b64    + "==")

    if not _verify_bytes(public_key, payload_json, sig_bytes):
        raise ValueError("Token signature is INVALID — this token was not issued by the author.")

    payload = json.loads(payload_json)
    return payload


def _load_used_tokens() -> set:
    if USED_TOKENS.exists():
        return set(json.loads(USED_TOKENS.read_text()))
    return set()


def _record_used_token(nonce: str):
    used = _load_used_tokens()
    used.add(nonce)
    USED_TOKENS.write_text(json.dumps(list(used)))


# ─── Meta file helpers ────────────────────────────────────────────────────────

def _save_meta(extra: dict = None):
    content = _content_bytes()
    meta = {
        "author"       : "Hemin",
        "project"      : "AI Resume & Cover Letter Builder",
        "signed_at"    : datetime.now(timezone.utc).isoformat(),
        "sha256"       : _fingerprint(content),
        "key_algorithm": "RSA-4096 / PSS / SHA-256",
        "sig_file"     : "COPYRIGHT.sig",
        "public_key"   : "public_key.pem",
    }
    if extra:
        meta.update(extra)
    COPYRIGHT_DIR.mkdir(parents=True, exist_ok=True)
    META_FILE.write_text(json.dumps(meta, indent=2))


def _load_meta() -> dict:
    if not META_FILE.exists():
        return {}
    return json.loads(META_FILE.read_text())


# ═══════════════════════════════════════════════════════════════════════════════
#  COMMAND IMPLEMENTATIONS
# ═══════════════════════════════════════════════════════════════════════════════

def cmd_init(args):
    """Generate RSA-4096 key pair and sign COPYRIGHT.txt for the first time."""
    print("\n" + "=" * 72)
    print("  COPYRIGHT SYSTEM — INITIALISATION")
    print("=" * 72)

    if SIG_FILE.exists() or PUBLIC_KEY_FILE.exists():
        confirm = input(
            "\n  Keys / signature already exist. Re-initialising will invalidate\n"
            "  any currently stored signature. Type YES to continue: "
        ).strip()
        if confirm != "YES":
            print("  Aborted.")
            return

    # --- Generate RSA-4096 key pair ---
    print("\n  Generating RSA-4096 key pair …")
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=4096,
        backend=default_backend(),
    )
    public_key = private_key.public_key()

    # --- Optionally password-protect the private key ---
    protect = input("\n  Password-protect the private key? (recommended) [Y/n]: ").strip().lower()
    enc_algo = serialization.NoEncryption()
    if protect not in ("n", "no"):
        import getpass
        pw1 = getpass.getpass("  Enter passphrase for private key: ")
        pw2 = getpass.getpass("  Confirm passphrase               : ")
        if pw1 != pw2:
            _die("Passphrases do not match.")
        enc_algo = serialization.BestAvailableEncryption(pw1.encode())
        print("  Private key will be encrypted with your passphrase.")

    # --- Serialise keys ---
    priv_pem = private_key.private_bytes(
        encoding  = serialization.Encoding.PEM,
        format    = serialization.PrivateFormat.PKCS8,
        encryption_algorithm = enc_algo,
    )
    pub_pem = public_key.public_bytes(
        encoding = serialization.Encoding.PEM,
        format   = serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    # --- Save public key to repo ---
    COPYRIGHT_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_KEY_FILE.write_bytes(pub_pem)
    print(f"\n  Public key  → {PUBLIC_KEY_FILE}  (commit this file)")

    # --- Save private key NEXT TO repo root (NOT inside it) ---
    priv_key_path = REPO_ROOT.parent / "resume_builder_PRIVATE_KEY.pem"
    priv_key_path.write_bytes(priv_pem)
    print(f"\n  Private key → {priv_key_path}")
    print(  "               *** KEEP THIS SECRET — DO NOT COMMIT ***")
    print(  "               *** Store it in a password manager     ***")

    # --- Sign COPYRIGHT.txt ---
    content = _content_bytes()
    sig = _sign_bytes(private_key, content)
    SIG_FILE.write_bytes(sig)
    _save_meta()

    # --- Key fingerprint ---
    pub_der = public_key.public_bytes(
        encoding = serialization.Encoding.DER,
        format   = serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    fp = hashlib.sha256(pub_der).hexdigest()
    print(f"\n  Public key fingerprint (SHA-256 of DER):")
    print(f"    {fp}")
    print(f"\n  COPYRIGHT.txt signed at: {datetime.now(timezone.utc).isoformat()}")
    print(f"  Content SHA-256: {_fingerprint(content)}")
    print("\n  ✓ Initialisation complete.\n")
    print("  NEXT STEPS:")
    print("  1. Commit copyright/ directory (public_key.pem, COPYRIGHT.txt,")
    print("     COPYRIGHT.sig, COPYRIGHT.meta.json).")
    print("  2. Add .gitignore rule to exclude copyright/.used_tokens.json")
    print("     from public view (it is already in .gitignore if you ran")
    print("     install_hooks.py).")
    print("  3. Run: python scripts/install_hooks.py  to install the git hook.")
    print("=" * 72 + "\n")


def cmd_verify(args):
    """Verify COPYRIGHT.txt against its stored signature. Exit 1 if tampered."""
    if not SIG_FILE.exists():
        _die("No signature file found. Run: python scripts/copyright_manager.py init")

    public_key = _load_public_key()
    signature  = SIG_FILE.read_bytes()

    # When --staged is set (called from the git pre-commit hook) verify the
    # bytes as they exist in the git index rather than the working directory.
    # This prevents staging a tampered file while keeping a clean copy on disk.
    staged = getattr(args, "staged", False)
    if staged:
        staged_content = _staged_bytes("copyright/COPYRIGHT.txt")
        staged_sig     = _staged_bytes("copyright/COPYRIGHT.sig")
        if staged_content is not None:
            content   = staged_content
            signature = staged_sig if staged_sig is not None else signature
        else:
            content = _content_bytes()  # fallback to disk
    else:
        content = _content_bytes()

    if signature == b"PENDING_AUTHOR_RESIGN":
        print("\n  [VERIFY] Signature is marked PENDING -- author must re-sign before committing.\n")
        sys.exit(1)

    source = "staged (index)" if staged else "working directory"

    if _verify_bytes(public_key, content, signature):
        meta  = _load_meta()
        signed_at = meta.get("signed_at", "unknown")
        sha256    = meta.get("sha256",    "unknown")
        print("\n  +----------------------------------------------------------+")
        print(  "  |     COPYRIGHT INTEGRITY VERIFICATION: PASSED            |")
        print(  "  +----------------------------------------------------------+")
        print(f"\n  Source   : {source}")
        print(f"  File     : {COPYRIGHT_FILE}")
        print(f"  Signed at: {signed_at}")
        print(f"  SHA-256  : {sha256}")
        print(f"  Algorithm: RSA-4096 / PSS / SHA-256\n")
        sys.exit(0)
    else:
        print("\n  +----------------------------------------------------------+")
        print(  "  |  COPYRIGHT INTEGRITY VERIFICATION: *** FAILED ***       |")
        print(  "  +----------------------------------------------------------+")
        print(f"  Source: {source}")
        print(  "  The COPYRIGHT.txt has been modified without authority.")
        print(  "  This commit is REJECTED.\n")
        sys.exit(1)


def cmd_sign(args):
    """Re-sign COPYRIGHT.txt after an authorised manual edit."""
    if not args.key:
        _die("--key <path/to/private_key.pem> is required for the 'sign' command.")

    private_key = _load_private_key(args.key)
    content     = _content_bytes()
    sig         = _sign_bytes(private_key, content)
    SIG_FILE.write_bytes(sig)
    _save_meta()

    print(f"\n  COPYRIGHT.txt re-signed successfully.")
    print(f"  Content SHA-256: {_fingerprint(content)}")
    print(f"  Signed at      : {datetime.now(timezone.utc).isoformat()}\n")


def cmd_generate_token(args):
    """Generate a delegated edit token for a grantee."""
    if not args.key:
        _die("--key <path/to/private_key.pem> is required.")
    if not args.grantee:
        _die("--grantee <identifier> is required (e.g. an email address).")

    private_key  = _load_private_key(args.key)
    hours        = args.expires_hours or 48
    issued_at    = datetime.now(timezone.utc)
    expires_at   = issued_at + timedelta(hours=hours)
    nonce        = secrets.token_hex(24)   # one-use ID

    payload = {
        "version"    : 1,
        "type"       : "copyright-edit-token",
        "author"     : "Hemin",
        "project"    : "AI Resume & Cover Letter Builder",
        "grantee"    : args.grantee,
        "issued_at"  : issued_at.isoformat(),
        "expires_at" : expires_at.isoformat(),
        "note"       : args.note or "",
        "nonce"      : nonce,
    }

    token = _encode_token(payload, private_key)

    print("\n" + "=" * 72)
    print("  DELEGATED EDIT TOKEN GENERATED")
    print("=" * 72)
    print(f"\n  Grantee   : {args.grantee}")
    print(f"  Issued    : {issued_at.isoformat()}")
    print(f"  Expires   : {expires_at.isoformat()}  ({hours}h)")
    print(f"  Nonce     : {nonce}")
    if args.note:
        print(f"  Note      : {args.note}")
    print("\n  ── TOKEN (share this with the grantee) ──────────────────────")
    # Pretty-print in 72-char chunks
    for i in range(0, len(token), 72):
        print("  " + token[i:i+72])
    print("  ─────────────────────────────────────────────────────────────")
    print("\n  INSTRUCTIONS FOR GRANTEE:")
    print("  1. Edit your new copyright text and save it to a file, e.g.:")
    print("       new_copyright.txt")
    print("  2. Run:")
    print("       python scripts/copyright_manager.py use-token \\")
    print("           --token <TOKEN> \\")
    print("           --new-content new_copyright.txt")
    print("  3. Token is single-use and expires after the deadline above.")
    print("=" * 72 + "\n")

    # Optionally save token to file
    if args.out:
        Path(args.out).write_text(token)
        print(f"  Token also saved to: {args.out}\n")


def cmd_use_token(args):
    """Edit COPYRIGHT.txt using a valid delegated token."""
    if not args.token:
        _die("--token <token_string> is required.")
    if not args.new_content:
        _die("--new-content <file> is required (path to file with new copyright text).")

    new_content_path = Path(args.new_content)
    if not new_content_path.exists():
        _die(f"New content file not found: {args.new_content}")

    public_key = _load_public_key()

    # Decode & verify token
    try:
        payload = _decode_token(args.token.strip(), public_key)
    except ValueError as exc:
        _die(str(exc))

    # Check token type
    if payload.get("type") != "copyright-edit-token":
        _die("This token is not a copyright-edit-token.")

    # Check expiry
    expires_at = datetime.fromisoformat(payload["expires_at"])
    now = datetime.now(timezone.utc)
    if now > expires_at:
        _die(
            f"Token has EXPIRED.\n"
            f"  Expired at : {payload['expires_at']}\n"
            f"  Current UTC: {now.isoformat()}"
        )

    # Check one-use
    nonce = payload["nonce"]
    used  = _load_used_tokens()
    if nonce in used:
        _die(
            "This token has ALREADY BEEN USED.\n"
            "Each token is single-use. Contact the author for a new token."
        )

    # Apply new content
    new_bytes = new_content_path.read_bytes()
    COPYRIGHT_FILE.write_bytes(new_bytes)

    # Re-sign with the public key? NO — we cannot re-sign without private key.
    # Instead we store a "pending" state. The AUTHOR must run 'sign' next.
    # We clear the old sig so verify() correctly shows it needs author re-sign.
    SIG_FILE.write_bytes(b"PENDING_AUTHOR_RESIGN")

    _record_used_token(nonce)

    _save_meta({
        "pending_resign"  : True,
        "edited_by_token" : True,
        "grantee"         : payload.get("grantee"),
        "token_issued_at" : payload.get("issued_at"),
        "edit_applied_at" : now.isoformat(),
    })

    print("\n  ✓ New copyright content applied successfully.")
    print(f"\n  Grantee  : {payload.get('grantee')}")
    print(f"  Applied  : {now.isoformat()}")
    print(f"  Token    : single-use — now recorded as SPENT")
    print("\n  *** IMPORTANT ***")
    print("  The signature has been marked PENDING.")
    print("  The AUTHOR must now run the following to re-sign before committing:")
    print("    python scripts/copyright_manager.py sign --key /path/to/private_key.pem\n")


def cmd_info(args):
    """Show detailed copyright and signature metadata."""
    meta  = _load_meta()
    valid = False

    if SIG_FILE.exists() and PUBLIC_KEY_FILE.exists():
        try:
            public_key = _load_public_key()
            content    = _content_bytes()
            sig        = SIG_FILE.read_bytes()
            if sig == b"PENDING_AUTHOR_RESIGN":
                status = "PENDING — awaiting author re-sign"
            elif _verify_bytes(public_key, content, sig):
                valid  = True
                status = "VALID ✓"
            else:
                status = "INVALID ✗ — FILE HAS BEEN TAMPERED"
        except Exception as exc:
            status = f"ERROR — {exc}"
    else:
        status = "NOT INITIALISED"

    print("\n" + "=" * 72)
    print("  COPYRIGHT SYSTEM INFO")
    print("=" * 72)
    print(f"  File          : {COPYRIGHT_FILE}")
    print(f"  Signature     : {SIG_FILE}")
    print(f"  Public key    : {PUBLIC_KEY_FILE}")
    print(f"  Author        : {meta.get('author', 'Hemin')}")
    print(f"  Project       : {meta.get('project', 'AI Resume & Cover Letter Builder')}")
    print(f"  Algorithm     : {meta.get('key_algorithm', 'RSA-4096 / PSS / SHA-256')}")
    print(f"  Last signed   : {meta.get('signed_at', 'N/A')}")
    print(f"  Content SHA-256:{meta.get('sha256', 'N/A')}")
    print(f"  Status        : {status}")
    if meta.get("pending_resign"):
        print(f"  Edited by     : {meta.get('grantee', '?')}")
        print(f"  Edit applied  : {meta.get('edit_applied_at', '?')}")
    print("=" * 72 + "\n")


# ═══════════════════════════════════════════════════════════════════════════════
#  CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def build_parser():
    parser = argparse.ArgumentParser(
        prog="copyright_manager.py",
        description=textwrap.dedent("""\
            Cryptographic Copyright Protection Manager
            ─────────────────────────────────────────
            Protects COPYRIGHT.txt with RSA-4096 digital signatures.
            Only the author (private key holder) can sign updates.
            Delegates can be granted one-time edit tokens.
        """),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # init
    sub.add_parser("init", help="First-time setup: generate keys and sign COPYRIGHT.txt")

    # verify
    p_verify = sub.add_parser("verify", help="Verify COPYRIGHT.txt integrity (used by git hook)")
    p_verify.add_argument(
        "--staged", action="store_true", default=False,
        help="Verify against git-staged (index) content instead of working directory"
    )

    # sign
    p_sign = sub.add_parser("sign", help="Re-sign COPYRIGHT.txt after author edits it")
    p_sign.add_argument("--key", required=True, metavar="PRIVATE_KEY_PEM",
                        help="Path to your RSA private key PEM file")

    # generate-token
    p_tok = sub.add_parser("generate-token",
                            help="Issue a delegated single-use edit token for someone")
    p_tok.add_argument("--key",           required=True,  metavar="PRIVATE_KEY_PEM")
    p_tok.add_argument("--grantee",       required=True,  metavar="EMAIL_OR_NAME",
                       help="Identifier of the person receiving the token")
    p_tok.add_argument("--expires-hours", type=int, default=48, metavar="HOURS",
                       help="Token lifetime in hours (default: 48)")
    p_tok.add_argument("--note",          default="", metavar="TEXT",
                       help="Optional reason/note embedded in the token")
    p_tok.add_argument("--out",           metavar="FILE",
                       help="Save the token string to a file")

    # use-token
    p_use = sub.add_parser("use-token",
                            help="Edit COPYRIGHT.txt using a delegated token")
    p_use.add_argument("--token",       required=True, metavar="TOKEN_STRING")
    p_use.add_argument("--new-content", required=True, metavar="FILE",
                       help="Path to file containing the new copyright text")

    # info
    sub.add_parser("info", help="Show copyright metadata and current signature status")

    return parser


def main():
    parser = build_parser()
    args   = parser.parse_args()

    dispatch = {
        "init"           : cmd_init,
        "verify"         : cmd_verify,
        "sign"           : cmd_sign,
        "generate-token" : cmd_generate_token,
        "use-token"      : cmd_use_token,
        "info"           : cmd_info,
    }

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    handler(args)


if __name__ == "__main__":
    main()
