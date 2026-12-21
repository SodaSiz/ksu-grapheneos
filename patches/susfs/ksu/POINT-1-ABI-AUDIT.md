# Point 1 — SUSFS v2.4.0 ABI audit for KernelSU-Next v3.4.2

Status: source audit completed; no ABI code has been integrated yet.

## Pinned sources

- SUSFS candidate: `Trijal08/susfs4ksu`
- Commit: `2a2b4bb2cd3ca6af8244cb281ea179255d3899b0`
- Kernel SUSFS version declared by `kernel_patches/include/linux/susfs.h`: `v2.4.0`
- KernelSU-Next target: tag `v3.4.2`
- KernelSU-Next source files inspected:
  - `kernel/supercall/dispatch.c`
  - `kernel/supercall/supercall.c`
  - `kernel/supercall/supercall.h`
  - `kernel/Kconfig`
  - `kernel/Kbuild`

The Trijal08 repository is a pinned candidate mirror/fork, not proof of the current official upstream GitLab revision.

## Confirmed transport architecture

KernelSU-Next v3.4.2 has two distinct control paths:

1. Its main manager/ksud API is an anonymous file descriptor with `.unlocked_ioctl` and `.compat_ioctl`, dispatched by `ksu_supercall_handle_ioctl()` in `kernel/supercall/supercall.c`.
2. Its legacy reboot(2) kprobe is also present in `kernel/supercall/supercall.c`. It currently handles KernelSU-specific reboot magic values such as fd installation and manager metadata operations.

Therefore, the SUSFS `reboot(2)` protocol must not be confused with the normal KernelSU ioctl API. The v2.4.0 SUSFS commands use the reboot syscall's four-argument magic protocol. A port can add a narrowly scoped SUSFS branch to the existing reboot kprobe, but it must preserve all existing KernelSU reboot handling and return semantics. Do not route SUSFS command IDs through the anonymous-fd ioctl dispatcher unless the userspace ABI is deliberately changed too.

## ABI definitions that must be copied exactly

Source of truth:
- `kernel_patches/include/linux/susfs_def.h`
- `kernel_patches/include/linux/susfs.h`

Important constants include:
- `SUSFS_MAGIC = 0xFAFAFAFA`
- `CMD_SUSFS_ADD_SUS_PATH = 0x55550`
- `CMD_SUSFS_ADD_SUS_PATH_LOOP = 0x55553`
- `CMD_SUSFS_HIDE_SUS_MNTS_FOR_NON_SU_PROCS = 0x55561`
- `CMD_SUSFS_ADD_SUS_KSTAT = 0x55570`
- `CMD_SUSFS_UPDATE_SUS_KSTAT = 0x55571`
- `CMD_SUSFS_ADD_SUS_KSTAT_STATICALLY = 0x55572`
- `CMD_SUSFS_SET_UNAME = 0x55590`
- `CMD_SUSFS_ENABLE_LOG = 0x555a0`
- `CMD_SUSFS_SET_CMDLINE_OR_BOOTCONFIG = 0x555b0`
- `CMD_SUSFS_ADD_OPEN_REDIRECT = 0x555c0`
- `CMD_SUSFS_SHOW_VERSION = 0x555e1`
- `CMD_SUSFS_SHOW_ENABLED_FEATURES = 0x555e2`
- `CMD_SUSFS_SHOW_VARIANT = 0x555e3`
- `CMD_SUSFS_ENABLE_AVC_LOG_SPOOFING = 0x60010`
- `CMD_SUSFS_ADD_SUS_MAP = 0x60020`
- `CMD_SUSFS_SET_PRIORITY_UID_FILTER = 0x60030`

The exact v2.4.0 header defines `st_susfs_sus_kstat.is_statically` as `bool`, not `int`. Do not substitute a locally invented ABI structure. Other structures are conditionally declared according to feature Kconfig symbols. Preserve field order, types, fixed buffer sizes and the trailing `err` member.

## Critical incompatibility to avoid

The previously drafted KernelSU-side ABI sketch was based on a different SUSFS revision and must not be used as the v2.4.0 ABI. In particular:
- do not use a hand-written `susfs_abi.h` copied from the pershoot GKI-LKM fork;
- do not hardcode structure sizes from that fork;
- do not change the command IDs or omit the priority UID filter command;
- do not copy its `v2.3.0` version string or GKI-LKM variant.

The actual v2.4.0 kernel header is the ABI authority for the pinned candidate.

## Integration decision

For the port:
1. Keep the upstream v2.4.0 `susfs.h` and `susfs_def.h` in the kernel tree as the shared ABI headers.
2. Add the SUSFS command dispatch to the existing reboot kprobe path in KernelSU-Next v3.4.2, keeping all existing KernelSU branches intact.
3. For each recognized command, copy the exact payload type from the shared header, call the matching SUSFS handler, and preserve the upstream `err` reporting convention.
4. Unknown SUSFS command IDs must remain unhandled by the SUSFS branch; do not falsely acknowledge them.
5. Add compile-time layout assertions only after verifying the actual aarch64 layout of the exact v2.4.0 structures, including conditional feature combinations.

## Current conclusion

Point 1 (source/transport/ABI audit) is complete. Point 2 is to implement the v2.4.0 reboot(2) dispatch bridge in KernelSU-Next v3.4.2. No kernel behavior has been changed by this audit document.
