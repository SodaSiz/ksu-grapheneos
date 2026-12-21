# Point 2 — deferred SUSFS reboot supercall bridge

Patch: `0002-ksu-susfs-reboot-task-work.patch`

The KernelSU-Next reboot kprobe is an entry hook. SUSFS handlers must not run
from its pre-handler because they perform user-memory access and VFS work.
The patch queues recognized commands with `task_work_add(..., TWA_RESUME)`,
then dispatches them from the task-work callback in process context.

The ABI uses the v2.4.0 shared declarations from the kernel tree:
- `KSU_INSTALL_MAGIC1` from KernelSU-Next `uapi/supercall.h`
- `SUSFS_MAGIC` and `CMD_SUSFS_*` from `linux/susfs_def.h`
- command payload structures and handler prototypes from `linux/susfs.h`

Only root callers with a recognized, enabled command are intercepted.
Unknown commands and failures to queue work continue through the original
reboot syscall path. The arm64 wrapper is skipped only after task_work has
been successfully queued, and the syscall result is set to zero.

This is an integration patch, not yet a compiled or device-tested feature.
The GitHub Actions preflight must pass before moving to the lifecycle hooks.
