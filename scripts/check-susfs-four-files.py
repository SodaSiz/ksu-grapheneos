#!/usr/bin/env python3
import pathlib
import subprocess
import sys
import tempfile

kernel_root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "kernel").resolve()
ack = kernel_root / "common" / "ack"
patch = pathlib.Path(
    sys.argv[2] if len(sys.argv) > 2
    else "patches/susfs/upstream/50_add_susfs_in_gki-android14-6.1.patch"
).resolve()
targets = [
    "fs/exec.c",
    "fs/namespace.c",
    "fs/stat.c",
    "security/selinux/selinuxfs.c",
]
optional_targets = {
    # KernelSU-Next v3.4.2 already handles execve/execveat through
    # syscall_event_bridge.c; the generic SUSFS exec hunk only duplicated
    # incompatible legacy KSU hooks and is intentionally absent.
    "fs/exec.c": "delegated to KernelSU syscall_event_bridge",
}
data = patch.read_text()
sections = {}
current = None
chunks = []
for line in data.splitlines(keepends=True):
    if line.startswith("diff --git "):
        if current is not None:
            sections[current] = "".join(chunks)
        parts = line.strip().split()
        current = parts[2][2:] if len(parts) >= 4 else None
        chunks = [line]
    elif current is not None:
        chunks.append(line)
if current is not None:
    sections[current] = "".join(chunks)

failed = False
with tempfile.TemporaryDirectory(prefix="susfs-hunks-") as tmp:
    for target in targets:
        section = sections.get(target)
        if not section:
            if target in optional_targets:
                print(f"\n=== {target}: SKIP ({optional_targets[target]}) ===")
                continue
            print(f"MISSING PATCH SECTION: {target}")
            failed = True
            continue
        p = pathlib.Path(tmp) / (target.replace("/", "_") + ".patch")
        p.write_text(section)
        result = subprocess.run(
            ["git", "-C", str(ack), "apply", "--check", str(p)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        print(f"\n=== {target}: {'PASS' if result.returncode == 0 else 'FAIL'} ===")
        if result.stdout:
            print(result.stdout.rstrip())
        failed |= result.returncode != 0

sys.exit(1 if failed else 0)
