from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .adb import Adb
from .config import DEFAULT_FILTERS, Profile, load_profiles


def pico_devices(adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    result = adb.run(["devices", "-l"])
    assert not isinstance(result, bytes)
    devices = []
    for line in result.stdout.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        serial, state = parts[0], parts[1] if len(parts) > 1 else "unknown"
        meta = _parse_adb_meta(parts[2:])
        devices.append({"serial": serial, "state": state, **meta})
    return {"devices": devices}


def pico_device_info(serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    props = {
        "model": _getprop(adb, serial, "ro.product.model"),
        "manufacturer": _getprop(adb, serial, "ro.product.manufacturer"),
        "android_version": _getprop(adb, serial, "ro.build.version.release"),
        "sdk": _getprop(adb, serial, "ro.build.version.sdk"),
        "build": _getprop(adb, serial, "ro.build.display.id"),
    }
    battery = adb.shell(["dumpsys", "battery"], serial=serial, timeout=10)
    return {"serial": serial, **props, "battery": _compact_lines(battery, ["level", "status", "powered"])}


def pico_install_apk(apk_path: str, serial: str | None = None, reinstall: bool = True, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb(timeout=120)
    serial = serial or _default_serial(adb)
    path = Path(apk_path).expanduser().resolve()
    if not path.exists() or path.suffix.lower() != ".apk":
        raise ValueError(f"APK does not exist or is not .apk: {path}")
    args = ["install"]
    if reinstall:
        args.append("-r")
    args.append(str(path))
    result = adb.run(args, serial=serial, timeout=180)
    assert not isinstance(result, bytes)
    return {"serial": serial, "apk": str(path), "stdout": result.stdout.strip()}


def pico_launch_package(package_name: str, serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    out = adb.shell(["monkey", "-p", package_name, "1"], serial=serial, timeout=20)
    return {"serial": serial, "package": package_name, "stdout": out, "activity": pico_current_activity(serial, adb)}


def pico_stop_package(package_name: str, serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    out = adb.shell(["am", "force-stop", package_name], serial=serial, timeout=10)
    return {"serial": serial, "package": package_name, "stdout": out}


def pico_package_info(package_name: str, serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    dumpsys = adb.shell(["dumpsys", "package", package_name], serial=serial, timeout=20)
    pid_result = adb.run(["shell", "pidof", package_name], serial=serial, timeout=10, allow_fail=True)
    assert not isinstance(pid_result, bytes)
    pid = pid_result.stdout.strip()
    return {
        "serial": serial,
        "package": package_name,
        "installed": "Unable to find package" not in dumpsys and bool(dumpsys),
        "pid": pid or None,
        "is_vr_activity": "isVrActivity: true" in dumpsys,
        "version": _first_match(dumpsys, r"versionName=([^\s]+)"),
        "activities": _matching_lines(dumpsys, ["Activity", package_name])[:30],
    }


def pico_current_activity(serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    out = adb.shell(["dumpsys", "activity", "activities"], serial=serial, timeout=20)
    lines = _matching_lines(out, ["ResumedActivity", "mFocusedApp", "mFocusedActivity", "HandDialog", "isSleeping"])
    return {"serial": serial, "lines": lines[:50], "hand_dialog_seen": any("HandDialog" in line for line in lines)}


def pico_clear_logcat(serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    adb.run(["logcat", "-c"], serial=serial, timeout=10)
    return {"serial": serial, "cleared": True}


def pico_logcat(filter_name: str = "godot_openxr", package_name: str | None = None, serial: str | None = None, tail: int = 400, adb: Adb | None = None, profile: Profile | None = None) -> dict[str, Any]:
    adb = adb or Adb(timeout=30)
    serial = serial or _default_serial(adb)
    result = adb.run(["logcat", "-d"], serial=serial, timeout=30)
    assert not isinstance(result, bytes)
    filters = {**DEFAULT_FILTERS, **(profile.log_filters if profile else {})}
    pattern = filters.get(filter_name, filter_name)
    regex = re.compile(pattern, re.IGNORECASE)
    lines = [line for line in result.stdout.splitlines() if regex.search(line)]
    if package_name:
        package_regex = re.compile(re.escape(package_name), re.IGNORECASE)
        package_lines = [line for line in result.stdout.splitlines() if package_regex.search(line)]
        lines = list(dict.fromkeys([*lines, *package_lines]))
    signals = _log_signals("\n".join(lines), package_name=package_name)
    lines = lines[-tail:]
    return {
        "serial": serial,
        "filter": filter_name,
        "line_count": len(lines),
        "lines": lines,
        "signals": signals,
    }


def pico_screenshot(output_path: str | None = None, serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb()
    serial = serial or _default_serial(adb)
    data = adb.run(["exec-out", "screencap", "-p"], serial=serial, timeout=20, binary=True)
    assert isinstance(data, bytes)
    path = Path(output_path).expanduser() if output_path else Path.cwd() / f"pico-screenshot-{serial}.png"
    path.write_bytes(data)
    return {"serial": serial, "output_path": str(path), "bytes": len(data)}


def pico_screenrecord(seconds: int = 10, output_path: str | None = None, serial: str | None = None, adb: Adb | None = None) -> dict[str, Any]:
    adb = adb or Adb(timeout=seconds + 30)
    serial = serial or _default_serial(adb)
    seconds = max(1, min(int(seconds), 180))
    remote = f"/sdcard/pico-kit-record-{serial}.mp4"
    adb.shell(["screenrecord", "--time-limit", str(seconds), remote], serial=serial, timeout=seconds + 20)
    local = Path(output_path).expanduser() if output_path else Path.cwd() / f"pico-record-{serial}.mp4"
    adb.run(["pull", remote, str(local)], serial=serial, timeout=60)
    return {"serial": serial, "output_path": str(local), "seconds": seconds}


def pico_diagnostic_report(package_name: str | None = None, serial: str | None = None, adb: Adb | None = None, profile: Profile | None = None) -> dict[str, Any]:
    adb = adb or Adb(timeout=40)
    serial = serial or _default_serial(adb)
    package_name = package_name or (profile.package if profile else None)
    report: dict[str, Any] = {"device": pico_device_info(serial, adb), "activity": pico_current_activity(serial, adb)}
    if package_name:
        report["package"] = pico_package_info(package_name, serial, adb)
        report["logs"] = pico_logcat("godot_openxr", package_name, serial, tail=120, adb=adb, profile=profile)
        report["verification"] = _verification(report["logs"].get("signals", {}), profile)
    report["recommendations"] = _recommend(report)
    return report


def pico_profile_run(profile_name: str, action: str, serial: str | None = None) -> dict[str, Any]:
    profiles = load_profiles()
    if profile_name not in profiles:
        raise ValueError(f"Unknown profile: {profile_name}. Known: {', '.join(sorted(profiles))}")
    profile = profiles[profile_name]
    adb = Adb(timeout=120)
    if action == "install":
        if not profile.apk:
            raise ValueError(f"Profile has no apk: {profile_name}")
        return pico_install_apk(profile.apk, serial, adb=adb)
    if action == "launch":
        if not profile.package:
            raise ValueError(f"Profile has no package: {profile_name}")
        return pico_launch_package(profile.package, serial, adb)
    if action == "stop":
        if not profile.package:
            raise ValueError(f"Profile has no package: {profile_name}")
        return pico_stop_package(profile.package, serial, adb)
    if action == "logs":
        return pico_logcat("godot_openxr", profile.package, serial, adb=adb, profile=profile)
    if action == "report":
        return pico_diagnostic_report(profile.package, serial, adb, profile)
    raise ValueError(f"Unsupported profile action: {action}")


def _default_serial(adb: Adb) -> str | None:
    devices = pico_devices(adb)["devices"]
    online = [dev for dev in devices if dev.get("state") == "device"]
    if len(online) == 1:
        return online[0]["serial"]
    if not online:
        raise RuntimeError("No online adb device found")
    raise RuntimeError("Multiple adb devices found; pass serial explicitly")


def _parse_adb_meta(items: list[str]) -> dict[str, str]:
    meta = {}
    for item in items:
        if ":" in item:
            key, value = item.split(":", 1)
            meta[key] = value
    return meta


def _getprop(adb: Adb, serial: str | None, key: str) -> str:
    return adb.shell(["getprop", key], serial=serial, timeout=10)


def _compact_lines(text: str, needles: list[str]) -> list[str]:
    return [line.strip() for line in text.splitlines() if any(n.lower() in line.lower() for n in needles)]


def _matching_lines(text: str, needles: list[str]) -> list[str]:
    return [line.strip() for line in text.splitlines() if any(n.lower() in line.lower() for n in needles)]


def _first_match(text: str, pattern: str) -> str | None:
    match = re.search(pattern, text)
    return match.group(1) if match else None


def _log_signals(text: str, package_name: str | None = None) -> dict[str, bool]:
    lower = text.lower()
    fps_source = lower
    if package_name:
        pkg = package_name.lower()
        fps_source = "\n".join(line for line in lower.splitlines() if f"pkg={pkg}" in line or pkg in line)
    fps_values = re.findall(r"fps=(\d+)/(\d+)", fps_source)
    crash_seen = any(
        re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        for pattern in (
            r"\bFATAL EXCEPTION\b",
            r"\bSIGSEGV\b",
            r"\bE\s+AndroidRuntime\b",
        )
    )
    godot_error_seen = bool(re.search(r"\bE\s+godot\s*:.*\b(?:ERROR|SCRIPT ERROR|ERR_)\b", text, re.IGNORECASE))
    return {
        "openxr_seen": "openxr" in lower,
        "openxr_instance_created": "created instance for openxr" in lower or "xrcreateinstance" in lower,
        "pico_runtime_seen": "pico xrruntime" in lower or "pxrmetric" in lower,
        "fatal_seen": crash_seen,
        "godot_error_seen": godot_error_seen,
        "hand_dialog_seen": "handdialog" in lower,
        "godot_seen": "godot" in lower,
        "opengl_seen": "opengl api" in lower,
        "vulkan_seen": "vulkan" in lower,
        "controller_status_seen": "controller status" in lower,
        "controller_input_seen": "controller input" in lower,
        "pico4s_controller_seen": "/interaction_profiles/bytedance/pico4s_controller" in lower,
        "fps_seen": bool(fps_values),
        "fps_90_seen": any(app == "90" and target == "90" for app, target in fps_values),
    }


def _verification(signals: dict[str, bool], profile: Profile | None) -> dict[str, Any]:
    checks = {
        "godot_started": signals.get("godot_seen", False),
        "openxr_runtime": signals.get("openxr_seen", False) or signals.get("pico_runtime_seen", False),
        "stable_frame_loop": signals.get("fps_seen", False),
        "target_fps": signals.get("fps_90_seen", False),
        "controllers_visible": signals.get("controller_status_seen", False),
        "no_crash": not signals.get("fatal_seen", False),
        "no_godot_errors": not signals.get("godot_error_seen", False),
    }
    if profile and profile.raw.get("expectations", {}).get("renderer") == "OpenGL API":
        checks["expected_renderer"] = signals.get("opengl_seen", False)
    return {"checks": checks, "passed": all(checks.values())}


def _recommend(report: dict[str, Any]) -> list[str]:
    recs = []
    if report.get("activity", {}).get("hand_dialog_seen"):
        recs.append("Headset launch may be blocked by Pico HandDialogActivity; wear/wake the headset and dismiss the dialog.")
    package = report.get("package")
    if package and not package.get("installed"):
        recs.append("Package is not installed or dumpsys could not find it.")
    logs = report.get("logs", {}).get("signals", {})
    if logs.get("fatal_seen"):
        recs.append("Crash signal found in logcat; inspect returned log lines before relaunching.")
    if logs.get("godot_error_seen") and not logs.get("fatal_seen"):
        recs.append("Non-fatal Godot error lines found in logcat; inspect input/plugin warnings if behavior is odd.")
    verification = report.get("verification", {})
    if verification and not verification.get("passed"):
        failed = [name for name, ok in verification.get("checks", {}).items() if not ok]
        if failed:
            recs.append(f"Verification checks not yet satisfied: {', '.join(failed)}.")
    if package and package.get("installed") and not package.get("pid"):
        recs.append("Package is installed but no process is running; launch it or inspect activity interception.")
    return recs
