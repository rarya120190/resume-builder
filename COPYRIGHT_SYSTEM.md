# Copyright Protection System

## Overview

The copyright notice for this project is cryptographically locked using **RSA-4096 digital signatures**.
Any modification to `copyright/COPYRIGHT.txt` — even a single byte — is detected immediately.
A **git pre-commit hook** automatically rejects commits that contain a tampered or unsigned copyright file.

---

## How It Works (Architecture)

```
  Author holds                     Repo contains
  ┌──────────────────┐             ┌──────────────────────────────────┐
  │  private_key.pem │             │  copyright/                      │
  │  (secret, ~4KB)  │  ──sign──>  │    COPYRIGHT.txt   (the notice)  │
  └──────────────────┘             │    COPYRIGHT.sig   (signature)   │
                                   │    COPYRIGHT.meta.json           │
                                   │    public_key.pem  (public key)  │
                                   └──────────────────────────────────┘
                                              │
                                        verify (anyone)
                                              │
                                    ┌─────────▼────────┐
                                    │  pre-commit hook  │
                                    │  BLOCKS commit if │
                                    │  sig is invalid   │
                                    └───────────────────┘
```

| Component | Algorithm | Purpose |
|---|---|---|
| Key pair | RSA-4096 | Asymmetric signature scheme |
| Signature | PSS + SHA-256 | Signs raw bytes of COPYRIGHT.txt |
| Token system | RSA-signed JSON | Delegates single-use edit rights |
| Git hook | Bash + Python | Blocks tampered commits |

---

## File Inventory

| Path | Commit? | Description |
|---|---|---|
| `copyright/COPYRIGHT.txt` | YES | Human-readable copyright notice |
| `copyright/COPYRIGHT.sig` | YES | Binary RSA-4096 signature |
| `copyright/public_key.pem` | YES | Public key — safe to share |
| `copyright/COPYRIGHT.meta.json` | YES | Signature metadata (timestamp, SHA-256) |
| `copyright/.used_tokens.json` | NO (.gitignore) | Spent token nonce ledger |
| `resume_builder_PRIVATE_KEY.pem` | **NEVER** | Author private key — stored outside repo |
| `scripts/copyright_manager.py` | YES | Main CLI tool |
| `scripts/install_hooks.py` | YES | Hook installer |
| `.githooks/pre-commit` | YES | Git hook source |

---

## Quick Reference

```bash
# Verify integrity (exit 0 = OK, exit 1 = tampered)
python scripts/copyright_manager.py verify

# Show status and metadata
python scripts/copyright_manager.py info

# Re-sign after an authorised edit (author only)
python scripts/copyright_manager.py sign --key /path/to/private_key.pem

# Generate a delegated edit token
python scripts/copyright_manager.py generate-token \
    --key /path/to/private_key.pem \
    --grantee "alice@example.com" \
    --expires-hours 48

# Edit copyright with a delegated token (grantee)
python scripts/copyright_manager.py use-token \
    --token <TOKEN> \
    --new-content new_copyright.txt
```

---

## Author: Managing Your Private Key

### Where Is the Private Key?

During `init`, the private key was saved **outside the repo** at:

```
C:\Users\hemin\OneDrive\Desktop\resume_builder_PRIVATE_KEY.pem
```

> **CRITICAL**: Back this file up in a password manager (e.g. 1Password, Bitwarden) or secure vault.
> Losing it means no one can ever re-sign the copyright. You would need to regenerate everything.

### Re-Signing After You Edit the Copyright

1. Edit `copyright/COPYRIGHT.txt` however you wish.
2. Run:
   ```bash
   python scripts/copyright_manager.py sign --key C:\path\to\resume_builder_PRIVATE_KEY.pem
   ```
3. Commit `copyright/COPYRIGHT.txt`, `copyright/COPYRIGHT.sig`, and `copyright/COPYRIGHT.meta.json`.

---

## Sharing Edit Access: The Token System

If someone else (e.g. a co-author, legal team) needs to edit the copyright, you issue them a
**single-use, time-limited edit token** — signed by your private key.

### Generating a Token

```bash
python scripts/copyright_manager.py generate-token \
    --key C:\path\to\resume_builder_PRIVATE_KEY.pem \
    --grantee "alice@example.com" \
    --expires-hours 48 \
    --note "Legal revision for GDPR compliance" \
    --out alice_token.txt
```

This prints (and optionally saves) a long base64url string like:

```
eyJ2ZXJzaW9uIjogMSwgInR5cGUiOiAiY29weXJpZ2h0LWVkaXQtdG9rZW4iLCAi...
.RSAPSS_SIGNATURE_BASE64URL...
```

The token encodes:
- Grantee identity
- Issued / expiry timestamps
- A unique one-use nonce
- RSA-PSS signature over all of the above

**Security properties of a token:**
- Cannot be forged (signed by private key; verified against committed public key)
- Cannot be reused (nonce recorded in `.used_tokens.json` after first use)
- Self-expires (encoded expiry timestamp is verified at use time)
- Can be shared over any channel (email, Slack) — verification happens locally

### Grantee Using the Token

The grantee writes their new copyright text to a file, then runs:

```bash
python scripts/copyright_manager.py use-token \
    --token eyJ2ZXJzaW9uIjogMSwgInR5cGUiOiAiY29... \
    --new-content new_copyright.txt
```

This:
1. Verifies the token signature against the public key file in the repo.
2. Checks the token has not expired and has not been used before.
3. Replaces `copyright/COPYRIGHT.txt` with the new content.
4. Marks the signature file as `PENDING_AUTHOR_RESIGN`.
5. Records the token nonce as spent.

> The grantee **cannot complete the commit** because the pendingsignature will fail `verify`.
> They must send their changes back to the author, who runs `sign` before committing.

---

## Git Pre-Commit Hook Behaviour

Every `git commit` runs `scripts/copyright_manager.py verify`.

| Situation | Hook result |
|---|---|
| COPYRIGHT.txt matches signature | PASS — commit proceeds |
| COPYRIGHT.txt edited without re-signing | FAIL — commit REJECTED |
| Signature file missing | FAIL — commit REJECTED |
| Token used but author hasn't re-signed | FAIL — commit REJECTED |

---

## Setting Up on a Fresh Clone

```bash
# 1. Clone the repo (public key + signature are already in it)
git clone <repo-url>
cd resume-builder

# 2. Install the copyright hook
python scripts/install_hooks.py

# 3. Verify the copyright is intact
python scripts/copyright_manager.py verify
# Expected: "COPYRIGHT INTEGRITY VERIFICATION: PASSED"
```

---

## Regenerating Keys (Nuclear Option)

If the private key is ever lost or compromised:

```bash
python scripts/copyright_manager.py init
# Answer YES to confirm overwrite
# Choose a strong passphrase this time
# Commit the new public_key.pem and COPYRIGHT.sig
```

All previously issued tokens become **invalid** (they were signed with the old private key).

---

## Encryption Details

```
Key Algorithm  : RSA-4096
Padding        : PSS (Probabilistic Signature Scheme)
Hash           : SHA-256
MGF            : MGF1 with SHA-256
Salt length    : Maximum (auto)
Key encoding   : PEM / PKCS#8
Token format   : base64url(JSON payload) . base64url(RSA-PSS sig over payload)
Library        : Python cryptography >= 42.0 (pyca/cryptography)
```

RSA-4096 + PSS is the same scheme used in TLS certificates. With a 4096-bit key and PSS padding,
brute-force attacks are computationally infeasible (estimated 2^140+ operations to break).
