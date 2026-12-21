# SUSFS integration work — caimito / GrapheneOS 17 QPR2

This branch is an isolated integration track. Do not merge into `main` until
the kernel patch, KernelSU-Next integration, Kleaf build, and on-device boot
have all been validated.

## Target tree

- Device family: `caimito` (Pixel 9 / 9 Pro / 9 Pro XL)
- GrapheneOS kernel repository: `kernel_pixel_6.1`
- GrapheneOS branch: `17-qpr2`
- ACK source tree: `kernel/common/ack`
- KernelSU-Next source tree: `kernel/aosp/KernelSU-Next`
- Current KernelSU-Next baseline: `v3.4.2`

The project workflow clones the GrapheneOS repository from GitLab and
initializes its submodules. GrapheneOS' own build instructions identify this
repository and branch for 6th–9th generation Pixels, including caiman/caimito.

## Pinned SUSFS kernel baseline

The candidate files are vendored under `patches/susfs/upstream/` from:

- Repository mirror/fork: `Trijal08/susfs4ksu`
- Ref: `2a2b4bb2cd3ca6af8244cb281ea179255d3899b0`
- Kernel patch: `kernel_patches/50_add_susfs_in_gki-android14-6.1.patch`
- Declared SUSFS version in `include/linux/susfs.h`: `v2.4.0`
- License file: included alongside the vendored sources (GPL-3.0)

This is a pinned candidate snapshot, not yet a GrapheneOS-adapted patch and
not a claim that the patch applies cleanly to the selected ACK revision.

## Kernel patch preflight

Run locally after cloning the GrapheneOS tree with its submodules:

```sh
bash scripts/check-susfs-kernel-patch.sh --check kernel
```

This checks the patch against `kernel/common/ack` without changing that tree.
If it passes, apply it only on a disposable working tree:

```sh
bash scripts/check-susfs-kernel-patch.sh --apply kernel
```

The apply mode refuses to overwrite existing SUSFS source/header files. It
copies the three pinned source/header files and applies the patch. It does not
change defconfigs, KernelSU-Next, SELinux policy, ABI lists, or signing rules.

The GitHub Actions workflow `.github/workflows/susfs-preflight.yml` performs
the dry-run against a fresh clone of the actual GrapheneOS `17-qpr2` branch
and reports both the parent repository and ACK submodule revisions. A clean
dry-run is necessary but not sufficient: compilation and review of all
security-sensitive hunks are still required.

## KernelSU-Next port — separate workstream

Do not apply the generic `10_enable_susfs_for_ksu.patch` blindly.

The inspected KernelSU-Next `v3.4.2` tree uses the modular `kernel/` layout
and has no SUSFS Kconfig integration. The generic patch targets a different
integration layout and may remove or replace hooks and functions used by
KernelSU-Next.

A SUSFS-enabled KernelSU-Next development branch was also inspected:
`pershoot/KernelSU-Next:dev-susfs` at
`ca03c0f9b08dbf74694f3f5480bb39c9df3c43f2`. It is 427 commits ahead of the
`v3.4.2` merge base and contains many unrelated KernelSU changes in addition
to SUSFS. It must not be substituted wholesale for the pinned v3.4.2 source.
Its SUSFS introduction commit is
`4700b06569197ec7fcdeac5695023ad56a534f58`; this is a reference for a
selective port, not a ready-made patch against v3.4.2.

The port must preserve the existing GrapheneOS MTE fix, module signing,
manager/policy functionality, and the current KSU hook architecture. The
SELinux-related integration requires explicit review; do not weaken GrapheneOS
SELinux enforcement or ABI protections to make it compile.

## Current status

- [x] Isolated branch created from `main`.
- [x] Existing build workflow and KSU v3.4.2 source layout inspected.
- [x] SUSFS v2.4.0 kernel candidate pinned and vendored.
- [x] Non-mutating preflight script added.
- [x] Preflight workflow added for the actual GrapheneOS branch.
- [ ] Dry-run passed against the current GrapheneOS `17-qpr2` ACK submodule.
- [ ] GrapheneOS-specific patch adaptation completed.
- [ ] KernelSU-Next v3.4.2 port implemented and reviewed.
- [ ] Kleaf build and generated configuration validated.
- [ ] Device boot and regression tests completed.

No SUSFS kernel code is enabled in the normal build workflow yet.
