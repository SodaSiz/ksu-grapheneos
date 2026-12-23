#!/usr/bin/env python3
"""Apply GrapheneOS/MTE-safe user-pointer handling to pinned BakaSU sources.

The SUSFS Inline Hook path receives kernel filenames but still reads argv/envp
from userspace. Keep the original tagged pointer as the first choice; retry
untagged nofault access only as a fallback, then use a faulting read where the
call site runs in normal execve process context.
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "KernelSU/kernel")
if not (root / "runtime/ksud_integration.c").is_file():
    sys.exit(f"not a BakaSU kernel dir: {root}")

MARK = "BAKASU-MTE-FIX"


def patch(rel, old, new):
    path = root / rel
    source = path.read_text()
    if MARK in source:
        print(f"already patched: {rel}")
        return
    if source.count(old) != 1:
        sys.exit(f"patch anchor not found exactly once in {rel}:\n{old}")
    path.write_text(source.replace(old, new, 1))
    print(f"patched: {rel}")


# BakaSU's SUSFS execve hook reads argv strings through a nofault helper.
# Preserve the tagged pointer and fault pages in only if the nofault read fails.
patch(
    "runtime/ksud_integration.c",
    """    if (ksu_strncpy_from_user_nofault(buf, p, buf_len) <= 0)
        goto fail;
""",
    """    /* BAKASU-MTE-FIX: retry in process context if the nofault read fails. */
    if (ksu_strncpy_from_user_nofault(buf, p, buf_len) <= 0 &&
        strncpy_from_user(buf, p, buf_len) <= 0)
        goto fail;
""",
)

patch(
    "runtime/ksud_integration.c",
    """                    if (ksu_strncpy_from_user_nofault(env, p, sizeof(env)) < 0)
                        continue;
""",
    """                    /* BAKASU-MTE-FIX: keep the original tagged argv/envp pointer. */
                    if (ksu_strncpy_from_user_nofault(env, p, sizeof(env)) < 0 &&
                        strncpy_from_user(env, p, sizeof(env)) < 0)
                        continue;
""",
)

# The manual/SUSFS sulog path previously untagged argv pointers before access.
# Try the original tagged pointer first, then the legacy fallback, then a
# normal user read for non-resident pages.
patch(
    "sulog/event.c",
    """        copied = ksu_strncpy_from_user_nofault(arg, (const void __user *)untagged_addr((unsigned long)arg_user),
                                               sizeof(arg));
        if (copied <= 0)
            return ksu_sulog_copy_empty_string(dst);
""",
    """        /* BAKASU-MTE-FIX: prefer the tagged userspace pointer. */
        copied = ksu_strncpy_from_user_nofault(arg, arg_user, sizeof(arg));
        if (copied <= 0)
            copied = ksu_strncpy_from_user_nofault(
                arg, (const void __user *)untagged_addr((unsigned long)arg_user), sizeof(arg));
        if (copied <= 0)
            copied = strncpy_from_user(arg, arg_user, sizeof(arg));
        if (copied <= 0)
            return ksu_sulog_copy_empty_string(dst);
""",
)

# ADB-root's manual hook reads the environment pointer array. Keep its tag for
# the first copy_from_user attempt and retry the untagged address only when
# the tagged attempt could not copy any bytes.
patch(
    "feature/adb_root.c",
    """    unsigned long envp, ld_preload_p, ld_library_path_p;
""",
    """    unsigned long envp, envp_untagged, ld_preload_p, ld_library_path_p;
""",
)

patch(
    "feature/adb_root.c",
    """    envp = (unsigned long)untagged_addr((unsigned long)*envp_p);
""",
    """    /* BAKASU-MTE-FIX: retain the original allocation tag for user access. */
    envp = (unsigned long)*envp_p;
    envp_untagged = (unsigned long)untagged_addr(envp);
""",
)

patch(
    "feature/adb_root.c",
    """        ret = copy_from_user(&tmp_env_p[env_count], (const void __user *)(envp + env_count * kPtrSize),
                             kReadEnvBatch * kPtrSize);
""",
    """        ret = copy_from_user(&tmp_env_p[env_count], (const void __user *)(envp + env_count * kPtrSize),
                             kReadEnvBatch * kPtrSize);
        if (ret == kReadEnvBatch * kPtrSize && envp_untagged != envp) {
            ret = copy_from_user(&tmp_env_p[env_count],
                                 (const void __user *)(envp_untagged + env_count * kPtrSize),
                                 kReadEnvBatch * kPtrSize);
        }
""",
)

print("BakaSU MTE compatibility fixes applied")
