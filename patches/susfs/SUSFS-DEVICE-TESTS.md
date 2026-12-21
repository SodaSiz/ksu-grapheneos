# SUSFS device validation — Pixel 9 Pro (caiman)

A successful GitHub Actions build proves that the selected source tree compiled
and that the configured module-signing checks passed. It does **not** prove
that the device boots, that SUSFS commands work, or that GrapheneOS security
behavior remains intact.

Run these checks only after a successful build and keep a known-good boot image
available. Do not flash an artifact that has not passed the compile and
configuration gates.

## 1. Boot and baseline

- Confirm the build artifact targets Pixel 9 Pro / `caiman`.
- Boot using the project's documented recovery/fastboot procedure.
- Confirm Android reaches the lock screen and remains stable through a reboot.
- Confirm SELinux remains enforcing (`getenforce` reports `Enforcing`).
- Confirm KernelSU-Next Manager detects the kernel and root authorization works.

## 2. Kernel configuration and SUSFS initialization

On the device, collect:

```sh
uname -a
zcat /proc/config.gz | grep -E 'CONFIG_(KSU|KSU_SUSFS|KPROBES|EXT4_FS|MODULE_SIG)'
dmesg | grep -iE 'susfs|kernelsu'
```

Expected:
- `CONFIG_KSU=y` and `CONFIG_KSU_SUSFS=y`.
- Required SUSFS feature options are enabled.
- Kernel logs show SUSFS initialization without unresolved symbols, warnings
  indicating failed initialization, or kernel faults.

If `/proc/config.gz` is unavailable, use the build's archived `.config`.

## 3. Userspace ABI smoke tests

Use a userspace client built for the exact SUSFS v2.4.0 ABI and the matching
KernelSU integration. Verify the version, variant and enabled-feature query
commands first. Then test each feature with disposable test files and mounts.

Record for each command:
- command ID and payload version;
- caller UID and SELinux domain;
- returned status and copied-back payload;
- matching kernel log output.

Do not infer success merely because the client returns zero. Confirm the
expected observable behavior from a separate non-root process.

## 4. Regression and security checks

- KernelSU install-fd handshake and existing manager communication still work.
- Existing KernelSU root grant/revoke and per-app policy behavior still work.
- Existing reboot magic commands (UID, sulog, version and uname) still work.
- Unknown SUSFS command IDs do not get treated as successful commands.
- A non-root caller cannot invoke SUSFS configuration commands.
- SELinux remains enforcing; do not add permissive rules to make tests pass.
- Reboot, unlock, notifications, storage access, camera and networking remain
  functional.
- Repeat boot and root checks after a second reboot.

## 5. Result record

For each test, record PASS / FAIL / NOT TESTED, device build fingerprint,
kernel release, artifact SHA-256, logs, and the exact userspace client revision.

A build artifact must not be described as fully SUSFS-functional until these
on-device checks have passed. CI cannot perform these hardware-dependent tests.
