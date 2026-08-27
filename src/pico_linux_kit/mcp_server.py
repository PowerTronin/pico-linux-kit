from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from . import core
from .config import load_profiles


mcp = FastMCP("pico-linux-kit")


@mcp.tool()
def pico_devices() -> dict:
    """List ADB devices and return parsed serial/state metadata."""
    return core.pico_devices()


@mcp.tool()
def pico_device_info(serial: str | None = None) -> dict:
    """Return model, Android version, build, and compact battery info for a Pico device."""
    return core.pico_device_info(serial)


@mcp.tool()
def pico_install_apk(apk_path: str, serial: str | None = None, reinstall: bool = True) -> dict:
    """Install an APK on the target Pico device using adb install -r by default."""
    return core.pico_install_apk(apk_path, serial, reinstall)


@mcp.tool()
def pico_launch_package(package_name: str, serial: str | None = None) -> dict:
    """Launch an Android package with adb monkey and return focused activity hints."""
    return core.pico_launch_package(package_name, serial)


@mcp.tool()
def pico_stop_package(package_name: str, serial: str | None = None) -> dict:
    """Force-stop an Android package."""
    return core.pico_stop_package(package_name, serial)


@mcp.tool()
def pico_package_info(package_name: str, serial: str | None = None) -> dict:
    """Return package installation, pid, VR activity, version, and activity hints."""
    return core.pico_package_info(package_name, serial)


@mcp.tool()
def pico_current_activity(serial: str | None = None) -> dict:
    """Return current focused/resumed activity lines and Pico HandDialog hints."""
    return core.pico_current_activity(serial)


@mcp.tool()
def pico_logcat(filter_name: str = "godot_openxr", package_name: str | None = None, serial: str | None = None, tail: int = 120) -> dict:
    """Return filtered logcat lines with Godot/OpenXR/Pico/crash signal detection."""
    return core.pico_logcat(filter_name, package_name, serial, tail)


@mcp.tool()
def pico_clear_logcat(serial: str | None = None) -> dict:
    """Clear device logcat buffer."""
    return core.pico_clear_logcat(serial)


@mcp.tool()
def pico_screenshot(output_path: str | None = None, serial: str | None = None) -> dict:
    """Capture a PNG screenshot from the target Pico device."""
    return core.pico_screenshot(output_path, serial)


@mcp.tool()
def pico_screenrecord(seconds: int = 10, output_path: str | None = None, serial: str | None = None) -> dict:
    """Record a short device screen video. Duration is clamped to 1..180 seconds."""
    return core.pico_screenrecord(seconds, output_path, serial)


@mcp.tool()
def pico_diagnostic_report(package_name: str | None = None, serial: str | None = None) -> dict:
    """Collect device, activity, package, and filtered logcat diagnostics."""
    return core.pico_diagnostic_report(package_name, serial)


@mcp.tool()
def pico_profile_run(profile_name: str, action: str, serial: str | None = None) -> dict:
    """Run a profile action: install, launch, stop, logs, or report."""
    return core.pico_profile_run(profile_name, action, serial)


@mcp.resource("pico://profiles")
def profiles_resource() -> str:
    """Return configured profile names."""
    profiles = load_profiles()
    return json.dumps({"profiles": sorted(profiles)}, ensure_ascii=False, indent=2)


@mcp.resource("pico://profiles/{name}")
def profile_resource(name: str) -> str:
    """Return one configured profile as JSON."""
    profiles = load_profiles()
    if name not in profiles:
        return json.dumps({"error": f"Unknown profile: {name}"}, ensure_ascii=False, indent=2)
    profile = profiles[name]
    return json.dumps(profile.raw, ensure_ascii=False, indent=2)


@mcp.prompt()
def pico_debug_launch_failure(package_name: str = "org.androeed.picocadviewer") -> str:
    """Guide an agent through diagnosing a Pico launch failure."""
    return f"""Diagnose why `{package_name}` does not launch correctly on Pico.

Use Pico Linux Kit MCP tools only; avoid arbitrary adb shell commands.

Steps:
1. Call `pico_devices()` and ensure exactly one device is online, or ask for a serial.
2. Call `pico_package_info(package_name={package_name!r})` and verify installation plus `is_vr_activity`.
3. Call `pico_current_activity()` and check whether Pico HandDialog or another system activity is focused.
4. If relaunching, call `pico_clear_logcat()` first, then `pico_launch_package(package_name={package_name!r})`; do not run these in parallel.
5. Call `pico_logcat(filter_name="godot_openxr", package_name={package_name!r}, tail=160)`.
6. Report whether the app is missing, blocked by headset UI, crashing, or launching without OpenXR/Godot startup.
"""


@mcp.prompt()
def pico_verify_godot_openxr(package_name: str = "org.androeed.picocadviewer") -> str:
    """Guide an agent through verifying a Godot OpenXR app on Pico."""
    return f"""Verify the Godot/OpenXR runtime state for `{package_name}` on Pico.

Steps:
1. Call `pico_devices()`.
2. Call `pico_clear_logcat()`.
3. Call `pico_launch_package(package_name={package_name!r})`.
4. Call `pico_diagnostic_report(package_name={package_name!r})`.
5. Confirm: package installed, VR activity true, process running, Godot seen, Pico/OpenXR runtime seen, FPS metrics seen, and no fatal crash.
6. Summarize any failed checks and next action.
"""


@mcp.prompt()
def pico_collect_bug_report(package_name: str = "org.androeed.picocadviewer") -> str:
    """Guide an agent through collecting a compact Pico app bug report."""
    return f"""Collect a compact bug report for `{package_name}`.

Steps:
1. Call `pico_diagnostic_report(package_name={package_name!r})`.
2. Call `pico_logcat(filter_name="crash", package_name={package_name!r}, tail=120)`.
3. If visual evidence is needed, call `pico_screenshot()`.
4. Return device model/build, package version/pid, activity focus, key log signals, recommendations, and artifact paths.
"""


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
