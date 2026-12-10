#!/usr/bin/env python3
"""Fail CI if the APK does not contain the expected x86_64 Python plugin runtime."""
from pathlib import Path
import sys
import zipfile

apk = Path(sys.argv[1])
with zipfile.ZipFile(apk) as archive:
    names = set(archive.namelist())
required = [
    "lib/x86_64/libtmessages.49.so",
    "lib/x86_64/libpython3.11.so",
    "lib/x86_64/libchaquopy_java.so",
    "assets/plugins_pysdk/sdk-x86_64.zip",
]
missing = [name for name in required if name not in names]
if missing:
    raise SystemExit("APK is missing required x86_64 runtime files: " + ", ".join(missing))
print("Verified x86_64 Telegram native library, CPython 3.11, Chaquopy bridge, and plugin SDK.")
