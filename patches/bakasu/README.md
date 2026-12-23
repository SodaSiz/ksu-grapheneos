# BakaSU + SUSFS on GrapheneOS ACK 6.1

Experimental integration for Pixel 9 Pro (caimito), kept separate from the
KernelSU-Next experiment.

## Pinned inputs

- BakaSU: `Baka-SU/BakaSU` commit `4ccbfff022d30158990098e915066f10dc273534`
- GrapheneOS kernel branch: `17-qpr2`
- ACK source revision: `58e2963982f1f77af389a47c9c6eb726df1d197e`
- SUSFS: v2.4.0, GrapheneOS-specific patch `51_add_susfs_in_grapheneos-ack-58e2963982f1.patch`

## Current status

- [x] Import the GrapheneOS SUSFS kernel patch and its three source/header files.
- [x] Add a BakaSU-specific SELinux adapter patch.
- [ ] Verify both patches with GitHub Actions preflight.
- [ ] Add BakaSU Inline Hook call sites to the GrapheneOS ACK patch. The
      KernelSU-Next call sites from the generic upstream patch must not be
      copied without adapting their API to BakaSU.
- [ ] Add a pinned BakaSU setup/build workflow and MTE-specific handling.
- [ ] Complete Kleaf build and device validation.

The SELinux adapter patch exposes BakaSU's already cached SUSFS SIDs and
SELinux-hide state using the interface expected by the GrapheneOS SUSFS patch.
It does not weaken SELinux policy or change enforcing mode.

No full kernel build is claimed by this preflight workflow.
