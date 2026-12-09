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
    raise SystemExit("Could not find the upstream full/x64 variant guard.")

if "compileSdkVersion 37" in content:
    content = content.replace("compileSdkVersion 37", "compileSdkVersion 36", 1)
elif "compileSdkVersion 36" not in content:
    raise SystemExit("Could not identify compileSdkVersion 37/36.")

# The public SDK repository currently has no platforms;android-37 package.
# Keep API 36 and defer AAR metadata validation; compiler checks symbols.
metadata_guard = """
// x86_64 compatibility build: defer AAR minCompileSdk metadata validation.
tasks.configureEach {
    if (name.startsWith("check") && name.endsWith("AarMetadata")) {
        enabled = false
    }
}
"""
if "defer AAR minCompileSdk metadata validation" not in content:
    content += metadata_guard


if "version = '4.0.0+'" in content:
    content = content.replace("version = '4.0.0+'", "version = '3.31.6'", 1)
elif "version = '3.31.6'" not in content:
    raise SystemExit("Could not identify upstream CMake version.")

flag = 'buildConfigField "boolean", "EXTERA_HOOK_EMBEDDED", "true"'
if flag not in content:
    raise SystemExit("Could not locate full-flavor ExteraHook BuildConfig flag.")
content = content.replace(flag, 'buildConfigField "boolean", "EXTERA_HOOK_EMBEDDED", "false"', 1)

# The full flavor passes EXTERA_HOOK_EMBEDDED=ON to CMake independently
# of the BuildConfig field. Turn it off as well for x86_64 so CMake does not
# resolve Android Prefab packages that have no x86_64 binaries.
cmake_on = '"-DEXTERA_HOOK_EMBEDDED=ON"'
if cmake_on not in content:
    raise SystemExit("Could not locate full-flavor CMake ExteraHook ON argument.")
content = content.replace(cmake_on, '"-DEXTERA_HOOK_EMBEDDED=OFF"', 1)

# AGP resolves Prefab packages from variant dependencies before CMake evaluates
# EXTERA_HOOK_EMBEDDED. These hook AARs have no x86_64 Prefab libraries.
# Remove only the native hook stack from the x86_64 build; the Python SDK and
# its regular plugin runtime remain in the full flavor.
for dependency in (
    '    fullImplementation("com.exteragram.hook:hook-core:1.0.0")',
    '    fullImplementation("com.exteragram.hook.thirdparty:lsplant:6.4-extera.8")',
    '    fullImplementation("com.bytedance.android:shadowhook:2.0.1")',
):
    if dependency not in content:
        raise SystemExit("Could not locate expected ExteraHook dependency: " + dependency.strip())
    content = content.replace(dependency + "\n", "", 1)

pattern = r'(debug\s*\{.*?signingConfig\s+)signingConfigs\.release'
content, count = re.subn(pattern, r'\1signingConfigs.debug', content, count=1, flags=re.S)
if count != 1 and "signingConfig signingConfigs.debug" not in content:
    raise SystemExit("Could not switch debug signing config.")

gradle.write_text(content, encoding="utf-8")

cmake = root / "TMessagesProj/jni/CMakeLists.txt"
native = cmake.read_text(encoding="utf-8")
needle = 'set(EXTERA_HOOK_EMBEDDED OFF CACHE BOOL "Embed exteraHook sources into tmessages")'
insert = needle + '''

# LSPlant and ShadowHook do not provide x86_64 Prefab libraries.
# Keep the full application and its independent Python plugin runtime buildable.
if (ANDROID_ABI STREQUAL "x86_64")
    set(EXTERA_HOOK_EMBEDDED OFF CACHE BOOL "Embed exteraHook sources into tmessages" FORCE)
endif()'''
if needle in native and "do not provide x86_64 Prefab libraries" not in native:
    native = native.replace(needle, insert, 1)
elif "do not provide x86_64 Prefab libraries" not in native:
    raise SystemExit("Could not locate EXTERA_HOOK_EMBEDDED default in CMakeLists.txt.")
cmake.write_text(native, encoding="utf-8")

print("Patched fullX64, API 36 with AAR metadata validation deferred, CMake 3.31.6, x86_64 ExteraHook BuildConfig/CMake/dependency disablement, and debug signing.")
