# KernelSU-Next SUSFS port notes

## Exact target

- KernelSU-Next tag: `v3.4.2`
- Tag commit: `4c706b5938665866ebe16944a481a7b91e3396af`
- Target source path in build: `kernel/aosp/KernelSU-Next/kernel`
- GrapheneOS MTE overlay: `scripts/ksu-mte-fix.py`

## Why the generic patch is reference-only

The generic SUSFS `10_enable_susfs_for_ksu.patch` is archived under
`../upstream/reference-only/` and must not be applied to this tree.

Its Kbuild diff removes the existing `lsm_hook.o`, syscall event bridge,
syscall hook manager, tracepoint marker, and architecture syscall hook objects.
Its Kconfig diff also removes the original KPROBES/EXT4 dependency from
`CONFIG_KSU`. Those changes are not a safe drop-in for this repository's
v3.4.2 integration and build assumptions.

## More recent integration reference

The inspected `pershoot/KernelSU-Next:dev-susfs` branch is at
`ca03c0f9b08dbf74694f3f5480bb39c9df3c43f2`. It is 427 commits ahead of the
v3.4.2 merge base, so replacing v3.4.2 with that branch would also import a
large set of unrelated KernelSU changes.

The specific commit that introduces built-in SUSFS v2.4.0 is
`4700b06569197ec7fcdeac5695023ad56a534f58`. Its diff changes 37 files,
including:

- Kconfig/Kbuild and core initialization;
- sucompat, setuid hooks, umount and app-profile handling;
- syscall event bridge and manager/package observer;
- SELinux SID and sepolicy handling;
- preinit, boot events and ksud integration;
- supercall dispatch and ABI.

The commit message explicitly records accommodations for earlier KernelSU
refactors and features. Therefore it is a behavioral reference, not a patch
that can safely be cherry-picked onto v3.4.2.

## Porting rules

1. Keep the v3.4.2 baseline pinned. Do not replace the complete KSU tree.
2. Add the SUSFS Kconfig menu and feature switches from the v2.4.0 integration,
   but preserve the current KSU dependency contract until the build proves
   otherwise. The existing CI explicitly enables KPROBES and KPROBE_EVENTS.
3. Adapt Kbuild narrowly. The newer reference keeps `lsm_hook.o` and the
   architecture `patch_memory.o`, while making the syscall-hook objects
   conditional on `!CONFIG_KSU_SUSFS`. This is a better starting point than
   deleting all hook objects, but each omitted hook must be checked against
   v3.4.2 call sites before changing the object list.
4. Port the SUSFS ABI and supercall dispatcher in isolation, then lifecycle
   initialization, VFS/sucompat interactions, and SELinux integration.
5. Preserve `ksu-mte-fix.py` behavior. Its edits overlap
   `runtime/ksud_integration.c`, `hook/syscall_event_bridge.c`, and
   `feature/sucompat.c`; apply MTE and SUSFS changes in a controlled order
   and assert that both sets of changes remain present.
6. Keep GrapheneOS SELinux enforcing and preserve the existing module-signing
   and ABI protections. Any SELinux hook or policy change needs separate
   review and boot-time validation.

## Proposed patch split

- `0001-ksu-susfs-kconfig-kbuild.patch`: Kconfig and object selection only.
- `0002-ksu-susfs-abi-supercall.patch`: SUSFS ABI and command dispatch.
- `0003-ksu-susfs-lifecycle-hooks.patch`: init, VFS, sucompat and setuid hooks.
- `0004-ksu-susfs-selinux.patch`: SELinux/SID integration, reviewed separately.

No KSU source patch has been applied yet. This note records the port boundary
and prevents accidental application of the incompatible reference patch.
