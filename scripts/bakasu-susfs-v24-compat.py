#!/usr/bin/env python3
"""Remove the obsolete BakaSU SUS_PATH UID refresh call.

SUSFS v2.4.0 no longer provides susfs_parse_sus_path_app_strings().
The SUS_PATH feature itself remains enabled and functional.
"""
import pathlib
import sys

root = pathlib.Path(
    sys.argv[1] if len(sys.argv) > 1 else "KernelSU/kernel"
)

path = root / "manager/throne_tracker.c"

if not path.is_file():
    sys.exit(f"Not a BakaSU kernel directory: {root}")

source = path.read_text()

old = """#ifdef CONFIG_KSU_SUSFS_SUS_PATH
    // Renew the sus path uid bitmap filter
    susfs_parse_sus_path_app_strings();
#endif // #ifdef CONFIG_KSU_SUSFS_SUS_PATH
"""

if "susfs_parse_sus_path_app_strings" not in source:
    print("Obsolete SUS_PATH refresh call already absent.")
elif source.count(old) == 1:
    path.write_text(source.replace(old, "", 1))
    print("Removed obsolete SUS_PATH UID refresh call.")
else:
    sys.exit(
        "Unexpected source layout: refusing to modify throne_tracker.c"
    )

if "susfs_parse_sus_path_app_strings" in path.read_text():
    sys.exit("Obsolete SUS_PATH function reference still present.")

print("BakaSU / SUSFS v2.4.0 compatibility applied.")
