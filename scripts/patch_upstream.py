#!/usr/bin/env python3
"""Apply the minimal x86_64 build patches to upstream exteraGram."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "TMessagesProj/build.gradle"
content = gradle.read_text(encoding="utf-8")

blocked = 'if (names.contains("full") && (names.contains("x86") || names.contains("x64")))'
replacement = 'if (names.contains("full") && names.contains("x86"))'
if blocked in content:
    content = content.replace(blocked, replacement, 1)
elif replacement not in content:
    raise SystemExit("Could not find the upstream full/x64 variant guard; refusing an unsafe patch.")

# Android API 37 is not published in the stable SDK repository yet.
# API 36 is sufficient to build an app that runs on Android 17.
if "compileSdkVersion 37" in content:
    content = content.replace("compileSdkVersion 37", "compileSdkVersion 36", 1)
elif "compileSdkVersion 36" not in content:
    raise SystemExit("Could not identify compileSdkVersion 37/36; refusing an unsafe patch.")

# The stable SDK repository provides CMake 3.31.6; upstream's 4.0.0+ floor
# is not currently resolvable through sdkmanager in the hosted runner.
if "version = '4.0.0+'" in content:
    content = content.replace("version = '4.0.0+'", "version = '3.31.6'", 1)
elif "version = '3.31.6'" not in content:
    raise SystemExit("Could not identify upstream CMake version; refusing an unsafe patch.")

# Debug builds must not depend on a private release keystore.
pattern = r'(debug\\s*\\{.*?signingConfig\\s+)signingConfigs\\.release'
content, count = re.subn(pattern, r'\\1signingConfigs.debug', content, count=1, flags=re.S)
if count != 1 and "signingConfig signingConfigs.debug" not in content:
    raise SystemExit("Could not switch the debug signing config; refusing an unsafe patch.")

gradle.write_text(content, encoding="utf-8")
print("Patched fullX64 enablement, stable compile SDK 36, CMake 3.31.6, and debug signing.")
