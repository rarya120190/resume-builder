#!/usr/bin/env python3
"""
install_hooks.py — Install git hooks and set up .gitignore rules
                    for the copyright protection system.

Run this once after cloning the repo:
    python scripts/install_hooks.py
"""

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT    = Path(__file__).resolve().parent.parent
GIT_DIR      = REPO_ROOT / ".git"
HOOKS_SRC    = REPO_ROOT / ".githooks"
HOOKS_DEST   = GIT_DIR   / "hooks"
GITIGNORE    = REPO_ROOT / ".gitignore"

GITIGNORE_BLOCK = """
# ---- Copyright protection system --------------------------------
# Private key -- NEVER commit
resume_builder_PRIVATE_KEY.pem
*_PRIVATE_KEY.pem
# Used-tokens ledger (contains security-sensitive nonces)
copyright/.used_tokens.json
# Editor/OS noise
*.swp
.DS_Store
"""


def find_git() -> str | None:
    """Return path to git executable, or None if not found."""
    git_cmd = shutil.which("git")
    if git_cmd:
        return git_cmd
    # Common Windows paths
    candidates = [
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files\Git\bin\git.exe",
        r"C:\Program Files (x86)\Git\cmd\git.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def install_hooks():
    git = find_git()

    if not GIT_DIR.exists():
        if git is None:
            print("  [INFO] Git not found — creating .git/hooks/ stub for future use.")
            HOOKS_DEST.mkdir(parents=True, exist_ok=True)
        else:
            print("  [INFO] Not a git repo yet — run 'git init' first, then re-run this script.")
            HOOKS_DEST.mkdir(parents=True, exist_ok=True)
    else:
        HOOKS_DEST.mkdir(exist_ok=True)

    hooks_installed = 0
    for hook_src in HOOKS_SRC.iterdir():
        if hook_src.is_file():
            hook_dest = HOOKS_DEST / hook_src.name
            shutil.copy2(hook_src, hook_dest)
            st = os.stat(hook_dest)
            os.chmod(hook_dest, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
            print(f"  Installed hook : {hook_dest}")
            hooks_installed += 1

    if hooks_installed == 0:
        print("  [WARN] No hooks found in .githooks/ — nothing installed.")
    else:
        print(f"  {hooks_installed} hook(s) staged in .git/hooks/")


def patch_gitignore():
    existing = GITIGNORE.read_text() if GITIGNORE.exists() else ""
    if "resume_builder_PRIVATE_KEY.pem" in existing:
        print("  .gitignore already patched — skipping.")
        return
    with open(GITIGNORE, "a", encoding="utf-8") as f:
        f.write(GITIGNORE_BLOCK)
    print(f"  Patched .gitignore with copyright protection rules.")


def configure_git_hooks_path():
    """Tell git to look for hooks in .githooks/ (git 2.9+)."""
    git = find_git()
    if git is None:
        print("  [WARN] Git not found in PATH — skipping core.hooksPath config.")
        print("         After installing Git, run:")
        print(f"           git -C \"{REPO_ROOT}\" config core.hooksPath .githooks")
        return
    result = subprocess.run(
        [git, "-C", str(REPO_ROOT), "config", "core.hooksPath", ".githooks"],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print("  Set git config core.hooksPath = .githooks")
    else:
        err = result.stderr.strip()
        print(f"  [WARN] Could not set core.hooksPath: {err if err else 'unknown error'}")
        print("         Hooks are installed in .git/hooks/ as fallback.")


def main():
    print("\n" + "=" * 60)
    print("  Copyright Hook Installer")
    print("=" * 60)
    configure_git_hooks_path()
    install_hooks()
    patch_gitignore()
    print("\n  ✓ Setup complete.\n")
    print("  The pre-commit hook will automatically verify COPYRIGHT.txt")
    print("  before every git commit (once git is initialised).\n")
    print("  To finish setup, initialise the copyright system:")
    print("    python scripts/copyright_manager.py init\n")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
