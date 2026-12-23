#!/usr/bin/env python3
"""Add BakaSU SUSFS hooks to GrapheneOS ACK files with pinned source anchors.

Run after applying the GrapheneOS SUSFS v2.4.0 patch and the portable BakaSU
ACK hook patch. Each anchor must match exactly once; source drift fails closed.
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "kernel/common/ack")
if not (root / "fs/exec.c").is_file() or not (root / "kernel/sys.c").is_file():
    sys.exit(f"not an ACK source tree: {root}")


def replace_once(rel, old, new):
    path = root / rel
    source = path.read_text()
    if new in source:
        print(f"already patched: {rel}")
        return
    count = source.count(old)
    if count != 1:
        sys.exit(f"expected exactly one anchor in {rel}, found {count}:\n{old}")
    path.write_text(source.replace(old, new, 1))
    print(f"patched: {rel}")


# execve: include SUSFS definitions and expose BakaSU's native exec/preinit hooks.
replace_once(
    "fs/exec.c",
    '#include "internal.h"\n',
    '#include "internal.h"\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '#include <linux/susfs_def.h>\n'
    '#endif // #ifdef CONFIG_KSU_SUSFS\n',
)

replace_once(
    "fs/exec.c",
    'static int do_execveat_common(int fd, struct filename *filename,\n',
    '#ifdef CONFIG_KSU_SUSFS\n'
    'extern struct static_key_true ksu_su_compat_enabled;\n'
    'extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr, void *argv,\n'
    '\t\t\t\tvoid *envp, int *flags);\n'
    'extern int ksu_handle_post_execveat_sucompat(int *fd, struct filename **filename_ptr, void *argv,\n'
    '\t\t\t\tvoid *envp, int *flags, int *retval);\n'
    '#ifndef KSU_NO_PREINIT\n'
    'extern int ksu_setup_preinit_file(struct filename **filename_ptr, struct user_arg_ptr *argv_user);\n'
    'extern int ksu_preinit_handle_post_execveat(int *fd, struct filename **filename_ptr,\n'
    '\t\t\t\tvoid *argv_user, void *envp_user,\n'
    '\t\t\t\tint *flags, int *retval, int *preinit_fd);\n'
    '#endif // #ifndef KSU_NO_PREINIT\n'
    '#endif // #ifdef CONFIG_KSU_SUSFS\n'
    'static int do_execveat_common(int fd, struct filename *filename,\n',
)

replace_once(
    "fs/exec.c",
    '\tstruct linux_binprm *bprm;\n'
    '\tint retval;\n\n'
    '\tif (IS_ERR(filename))\n'
    '\t\treturn PTR_ERR(filename);\n',
    '\tstruct linux_binprm *bprm;\n'
    '\tint retval;\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\tbool is_su_session = false;\n'
    '#ifndef KSU_NO_PREINIT\n'
    '\tbool is_ksu_preinit_session = false;\n'
    '\tint preinit_fd = 0;\n'
    '#endif // #ifndef KSU_NO_PREINIT\n'
    '#endif // #ifdef CONFIG_KSU_SUSFS\n'
    '\n'
    '\tif (IS_ERR(filename))\n'
    '\t\treturn PTR_ERR(filename);\n'
    '\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\tif (likely(susfs_is_current_proc_no_su()))\n'
    '\t\tgoto orig_flow;\n'
    '\n'
    '\tif (static_branch_likely(&ksu_su_compat_enabled))\n'
    '\t\tis_su_session = !ksu_handle_execveat_sucompat(&fd, &filename, &argv, &envp, &flags);\n'
    '\n'
    '#ifndef KSU_NO_PREINIT\n'
    '\tif (unlikely(current->pid == 1) && !is_su_session) {\n'
    '\t\tif (fd == AT_FDCWD || !(flags & AT_EMPTY_PATH)) {\n'
    '\t\t\tpreinit_fd = ksu_setup_preinit_file(&filename, &argv);\n'
    '\t\t\tif (preinit_fd > 0)\n'
    '\t\t\t\tis_ksu_preinit_session = true;\n'
    '\t\t}\n'
    '\t}\n'
    '#endif // #ifndef KSU_NO_PREINIT\n'
    '\n'
    'orig_flow:\n'
    '#endif // #ifdef CONFIG_KSU_SUSFS\n',
)

replace_once(
    "fs/exec.c",
    '\tretval = bprm_execve(bprm, fd, filename, flags);\n'
    'out_free:\n'
    '\tfree_bprm(bprm);\n',
    '\tretval = bprm_execve(bprm, fd, filename, flags);\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\tif (unlikely(is_su_session))\n'
    '\t\t(void)ksu_handle_post_execveat_sucompat(&fd, &filename, &argv, &envp, &flags, &retval);\n'
    '\n'
    '#ifndef KSU_NO_PREINIT\n'
    '\tif (unlikely(is_ksu_preinit_session)) {\n'
    '\t\tif (ksu_preinit_handle_post_execveat(&fd, &filename, &argv, &envp, &flags, &retval, &preinit_fd)) {\n'
    '\t\t\tfree_bprm(bprm);\n'
    '\t\t\tis_ksu_preinit_session = false;\n'
    '\t\t\tgoto orig_flow;\n'
    '\t\t}\n'
    '\t\tgoto out_free;\n'
    '\t}\n'
    '#endif // #ifndef KSU_NO_PREINIT\n'
    '#endif // #ifdef CONFIG_KSU_SUSFS\n'
    'out_free:\n'
    '\tfree_bprm(bprm);\n',
)

# stat: preserve BakaSU's init.rc stat hook and sucompat path rewriting.
replace_once(
    "fs/stat.c",
    '#include "mount.h"\n',
    '#include "mount.h"\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    'extern struct static_key_true ksu_is_init_rc_hook_enabled;\n'
    'extern void ksu_handle_vfs_fstat(int fd, loff_t *kstat_size_ptr);\n'
    'extern struct static_key_true ksu_su_compat_enabled;\n'
    'extern bool __ksu_is_allow_uid_for_current(uid_t uid);\n'
    'extern int ksu_handle_stat(int *dfd, struct filename **filename, int *flags);\n'
    '#endif\n',
)

replace_once(
    "fs/stat.c",
    '\terror = vfs_getattr(&f.file->f_path, stat, STATX_BASIC_STATS, 0);\n'
    '\tfdput(f);\n',
    '\terror = vfs_getattr(&f.file->f_path, stat, STATX_BASIC_STATS, 0);\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\tif (static_branch_unlikely(&ksu_is_init_rc_hook_enabled))\n'
    '\t\tksu_handle_vfs_fstat(fd, &stat->size);\n'
    '#endif\n'
    '\tfdput(f);\n',
)

replace_once(
    "fs/stat.c",
    '\tunsigned int lookup_flags = getname_statx_lookup_flags(flags);\n'
    '\tint error;\n\n'
    '\tif (flags & ~(AT_SYMLINK_NOFOLLOW | AT_NO_AUTOMOUNT | AT_EMPTY_PATH |\n',
    '\tunsigned int lookup_flags = getname_statx_lookup_flags(flags);\n'
    '\tint error;\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\tif (likely(susfs_is_current_proc_no_su()))\n'
    '\t\tgoto orig_flow;\n'
    '\n'
    '\tif (static_branch_likely(&ksu_su_compat_enabled)) {\n'
    '\t\tif (unlikely(__ksu_is_allow_uid_for_current(current_uid().val)))\n'
    '\t\t\tksu_handle_stat(&dfd, &filename, &flags);\n'
    '\t}\n'
    '\n'
    'orig_flow:\n'
    '#endif\n'
    '\n'
    '\tif (flags & ~(AT_SYMLINK_NOFOLLOW | AT_NO_AUTOMOUNT | AT_EMPTY_PATH |\n',
)

# setresuid: mark UID transitions before the core credential conversion.
replace_once(
    "kernel/sys.c",
    'SYSCALL_DEFINE1(setuid, uid_t, uid)\n'
    '{\n'
    '\treturn __sys_setuid(uid);\n'
    '}\n',
    'SYSCALL_DEFINE1(setuid, uid_t, uid)\n'
    '{\n'
    '\treturn __sys_setuid(uid);\n'
    '}\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    'extern int ksu_handle_setresuid(uid_t ruid, uid_t euid, uid_t suid);\n'
    '#endif\n',
)

replace_once(
    "kernel/sys.c",
    '\tkuid_t kruid, keuid, ksuid;\n'
    '\tbool ruid_new, euid_new, suid_new;\n\n'
    '\tkruid = make_kuid(ns, ruid);\n',
    '\tkuid_t kruid, keuid, ksuid;\n'
    '\tbool ruid_new, euid_new, suid_new;\n\n'
    '#ifdef CONFIG_KSU_SUSFS\n'
    '\t(void)ksu_handle_setresuid(ruid, euid, suid);\n'
    '#endif\n\n'
    '\tkruid = make_kuid(ns, ruid);\n',
)

print("BakaSU ACK exec/stat/setresuid hooks applied")
