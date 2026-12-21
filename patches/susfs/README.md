# SUSFS integration work — caimito / GrapheneOS 17 QPR2

This branch is an isolated integration track. Do not merge into `main` until the
kernel patch, KernelSU-Next integration, Kleaf build, and on-device boot have
all been validated.

## Target

- Device family: `caimito` (Pixel 9 / 9 Pro / 9 Pro XL)
- GrapheneOS kernel source: `kernel_pixel_6.1`
- Build branch: `17-qpr2` (as selected by `.github/workflows/caimito.yml`)
- Existing KernelSU-Next baseline: `v3.4.2`
- Kernel tree used by the CI workflow: `kernel/common/ack`
- KernelSU-Next tree: `kernel/aosp/KernelSU-Next`

## Findings

1. The SUSFS kernel patch family for `gki-android14-6.1` is the appropriate
   starting point for this 6.1 / Android 14 kernel family. It is not proof of
   compatibility with GrapheneOS' `17-qpr2` source: every hunk must be checked
   against the exact checked-out ACK tree.
2. The generic `10_enable_susfs_for_ksu.patch` must **not** be applied blindly
   to KernelSU-Next `v3.4.2`. Its diff changes core initialization and removes
   or replaces existing hooks and features. A port must preserve the existing
   KernelSU-Next implementation and add only the required SUSFS integration.
3. A public KernelSU-Next SUSFS development fork exists, but it is not the same
   pinned release as `v3.4.2`. Switching to it is a separate compatibility
   decision; it must not happen silently in this build.
4. The existing GrapheneOS MTE patch and Kleaf module-signing patches must be
   preserved and revalidated after SUSFS integration.
5. The kernel patch must not weaken GrapheneOS SELinux policy or disable
   `CONFIG_MODULE_SIG_FORCE`. Do not remove GrapheneOS ABI protections merely
   to make a patch compile.

## Required implementation sequence

1. Pin an immutable SUSFS source commit and record its upstream URL and
   license.
2. Apply the Android 14 / 6.1 kernel patch to a clean copy of
   `kernel/common/ack` using a dry run first; inspect every reject and every
   changed security-sensitive file.
3. Port the KSU integration to the exact selected KernelSU-Next revision.
   Keep the existing KSU hooks, MTE compatibility changes, manager support,
   and SELinux behavior intact.
4. Add only the Kconfig options actually declared by the ported KSU tree.
   Verify the final generated `.config`, rather than assuming options were
   accepted.
5. Integrate the matching userspace SUSFS module/tool as a separate artifact;
   keep its version aligned with the kernel SUSFS version.
6. Build caimito with Kleaf, verify all expected images and signed modules,
   then test boot and core device functions on a spare/recoverable setup.

## Current status

- [x] Isolated test branch created from `main`.
- [x] Existing workflow and KSU v3.4.2 integration inspected.
- [x] Generic KSU patch identified as unsafe to apply unchanged.
- [ ] Exact SUSFS kernel patch validated against GrapheneOS `17-qpr2`.
- [ ] KSU-Next v3.4.2 SUSFS port implemented.
- [ ] CI build and generated config validated.
- [ ] Device boot and regression tests completed.

No SUSFS kernel code is enabled by this documentation-only commit.
