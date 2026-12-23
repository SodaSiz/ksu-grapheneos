# BakaSU + SUSFS on GrapheneOS ACK 6.1

Experimental integration for Pixel 9 Pro (caimito), kept separate from the
KernelSU-Next experiment.

## Pinned inputs

- BakaSU: `Baka-SU/BakaSU` commit `4ccbfff022d30158990098e915066f10dc273534`
- GrapheneOS kernel branch: `17-qpr2`
- ACK source revision: `58e2963982f1f77af389a47c9c6eb726df1d197e`
- SUSFS: v2.4.0, GrapheneOS-specific patch
  `51_add_susfs_in_grapheneos-ack-58e2963982f1.patch`

## Integration patches

1. `0001-bakasu-susfs-selinux-adapters.patch`
   - Exposes BakaSU's cached SUSFS KSU and priv_app SIDs.
   - Exposes BakaSU's SELinux-hide running state.
   - Updates feature detection to match the GrapheneOS ACK hook name.
2. `0002-bakasu-ack-inline-hooks.patch` plus
   `scripts/apply-bakasu-ack-special-hooks.py`
   - Adds BakaSU inline-hook call sites to the ACK source.
   - Uses BakaSU's native execveat and sucompat wrappers.
   - Calls BakaSU's three-argument `ksu_handle_sys_read(fd, &buf, &count)`
     interface rather than the one-argument KernelSU-Next interface.
   - Uses exact GrapheneOS ACK anchors for `fs/exec.c`, `fs/stat.c`, and
     `kernel/sys.c`, rather than reusing generic GKI patch contexts.

## Current status

- [x] Import the GrapheneOS SUSFS kernel patch and its three source/header files.
- [x] Write BakaSU-specific SELinux adapter patch.
- [x] Write BakaSU-specific ACK inline-hook patch and ACK-context script.
- [x] Add a preflight workflow that pins both upstream inputs and checks patch
      applicability, hook presence, and whitespace errors.
- [x] Add a BakaSU-specific MTE compatibility script for tagged user pointers,
      init argv/envp reads, sulog argv reads, and the manual ADB-root envp path.
- [ ] Obtain a successful GitHub Actions preflight run for both ACK patches
      and the MTE script.
- [ ] Add a pinned BakaSU setup/build workflow and MTE-specific handling.
- [x] Add a separate reusable BakaSU build workflow and caimito entry point.
- [x] Pass actionlint validation for the new build workflows and Python script syntax.
- [ ] Complete Kleaf build and device validation.

The portable ACK patch contains the input, faccessat, read, and reboot hooks;
the special-hooks script inserts execve, stat, and setresuid using exact ACK
anchors. The BakaSU inline-hook integration is based on the hook call sites
from the generic SUSFS integration, but deliberately does not copy KernelSU-Next's
`susfs_is_sdcard_android_data_not_decrypted` branch. BakaSU's
`ksu_handle_execveat_sucompat()` wrapper already routes to its native
`ksu_handle_execveat()` implementation.

The preflight is not a kernel build. No successful compilation or device boot
is claimed.


## Build entry point

The experimental Pixel 9 / 9 Pro workflow is
`.github/workflows/caimito-bakasu.yml`. Run it manually from GitHub Actions.
It calls `.github/workflows/build-bakasu.yml`, pins the GrapheneOS ACK
submodule to `58e2963982f1f77af389a47c9c6eb726df1d197e`, and defaults BakaSU to
the audited commit above. The existing KernelSU-Next `build.yml` and
`caimito.yml` are intentionally left unchanged.

The build workflow is authored but has not yet been executed. A successful
source preflight is not a Kleaf build result.
