#!/usr/bin/env python3
"""BakaSU compatibility fixes for SUSFS v2.4.0."""
import pathlib
import sys

root = pathlib.Path(
    sys.argv[1] if len(sys.argv) > 1 else "KernelSU/kernel"
)

def remove_legacy_block(relative_path, symbol, block):
    path = root / relative_path

    if not path.is_file():
        sys.exit(f"Missing BakaSU source: {path}")

    source = path.read_text()

    if symbol not in source:
        print(f"Already absent: {symbol}")
        return

    if source.count(block) != 1:
        sys.exit(
            f"Unexpected source layout in {path}: "
            f"{symbol} must match exactly once."
        )

    source = source.replace(block, "", 1)
    path.write_text(source)

    if symbol in path.read_text():
        sys.exit(f"Failed to remove {symbol} from {path}")

    print(f"Removed obsolete API: {symbol}")


remove_legacy_block(
    "manager/throne_tracker.c",
    "susfs_parse_sus_path_app_strings",
    """#ifdef CONFIG_KSU_SUSFS_SUS_PATH
    // Renew the sus path uid bitmap filter
    susfs_parse_sus_path_app_strings();
#endif // #ifdef CONFIG_KSU_SUSFS_SUS_PATH
"""
)

remove_legacy_block(
    "supercall/dispatch.c",
    "susfs_set_sus_path_uid_filter",
    """    case CMD_SUSFS_SET_SUS_PATH_UID_FILTER: {
        susfs_set_sus_path_uid_filter(arg);
        return 0;
    }
"""
)

print("BakaSU / SUSFS v2.4.0 compatibility applied.")
