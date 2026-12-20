#!/usr/bin/env python3
"""Make KernelSU-Next's execve hooks work with MTE-tagged user pointers.

GrapheneOS enables ARM MTE for the base OS, so the user pointers handed to
execve (init, zygote, app_process...) carry an allocation tag. KernelSU-Next
v3.4.2 strips that tag with untagged_addr() before reading the filename, and the
kernel's tag-checked user access then faults (observed in dmesg as
"KernelSU: Access filename failed for execve_handler_pre").
As a result KSU never sees zygote start and never initialises the manager.

Fix: read with the original (tagged) pointer first, and only fall back to the
untagged one if that fails. check_argv() also falls back to a faulting read.

Usage: ksu-mte-fix.py <path to KernelSU-Next/kernel>
Exits non-zero if an anchor is missing, so CI fails loudly on a version change.
"""

import pathlib
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "kernel")
if not (root / "runtime/ksud_integration.c").is_file():
    sys.exit(f"not a KernelSU-Next kernel dir: {root}")

MARK = "MTE-fix"


def patch(rel, old, new):
    p = root / rel
    s = p.read_text()
    if MARK in new and new in s:
        print(f"already patched: {rel}")
        return
    if s.count(old) != 1:
        sys.exit(f"patch anchor not found exactly once in {rel}:\n{old}")
    p.write_text(s.replace(old, new, 1))
    print(f"patched: {rel}")


# 1) filename read in the ksud execve hook (this is the one that blocks boot)
patch(
    "runtime/ksud_integration.c",
    """    addr = untagged_addr((unsigned long)filename_user);
    fn = (const char __user *)addr;

    memset(path, 0, sizeof(path));
    ret = strncpy_from_user(path, fn, 32);
""",
    """    /* MTE-fix: try the original (tagged) pointer first */
    memset(path, 0, sizeof(path));
    ret = strncpy_from_user(path, filename_user, 32);
    if (ret < 0) {
        addr = untagged_addr((unsigned long)filename_user);
        fn = (const char __user *)addr;
        memset(path, 0, sizeof(path));
        ret = strncpy_from_user(path, fn, 32);
    }
""",
)

# 2) argv string read: fall back to a read that may fault pages in
patch(
    "runtime/ksud_integration.c",
    """    if (strncpy_from_user_nofault(buf, p, buf_len) <= 0)
        goto fail;
""",
    """    /* MTE-fix: nofault read can fail on non-resident pages; retry with a normal one */
    if (strncpy_from_user_nofault(buf, p, buf_len) <= 0 &&
        strncpy_from_user(buf, p, buf_len) <= 0)
        goto fail;
""",
)

# 3) init marking (ksud path detection for init children)
patch(
    "hook/syscall_event_bridge.c",
    """    addr = untagged_addr((unsigned long)*filename_user);
    fn = (const char __user *)addr;
    ret = strncpy_from_user(path, fn, sizeof(path));
""",
    """    /* MTE-fix: tagged pointer first */
    ret = strncpy_from_user(path, *filename_user, sizeof(path));
    if (ret < 0) {
        addr = untagged_addr((unsigned long)*filename_user);
        fn = (const char __user *)addr;
        ret = strncpy_from_user(path, fn, sizeof(path));
    }
""",
)

# 4) su detection on execve (needed once root works, for MTE-enabled callers)
patch(
    "feature/sucompat.c",
    """\taddr = untagged_addr((unsigned long)*filename_user);
\tfn = (const char __user *)addr;
\tmemset(path, 0, sizeof(path));
\tret = strncpy_from_user(path, fn, sizeof(path));
""",
    """\t/* MTE-fix: tagged pointer first */
\tmemset(path, 0, sizeof(path));
\tret = strncpy_from_user(path, *filename_user, sizeof(path));
\tif (ret < 0) {
\t\taddr = untagged_addr((unsigned long)*filename_user);
\t\tfn = (const char __user *)addr;
\t\tmemset(path, 0, sizeof(path));
\t\tret = strncpy_from_user(path, fn, sizeof(path));
\t}
""",
)

print("KernelSU-Next MTE fixes applied")
