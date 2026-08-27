from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import core
from .adb import AdbError


def main() -> None:
    parser = argparse.ArgumentParser(prog="pico-kit")
    parser.add_argument("--serial")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("devices")
    sub.add_parser("info")

    install = sub.add_parser("install")
    install.add_argument("apk_path")

    launch = sub.add_parser("launch")
    launch.add_argument("package")

    stop = sub.add_parser("stop")
    stop.add_argument("package")

    package = sub.add_parser("package-info")
    package.add_argument("package")

    sub.add_parser("activity")

    logs = sub.add_parser("logs")
    logs.add_argument("--filter", default="godot_openxr")
    logs.add_argument("--package")
    logs.add_argument("--tail", type=int, default=120)

    sub.add_parser("clear-logs")


    screenshot = sub.add_parser("screenshot")
    screenshot.add_argument("--output")

    record = sub.add_parser("screenrecord")
    record.add_argument("--seconds", type=int, default=10)
    record.add_argument("--output")

    report = sub.add_parser("report")
    report.add_argument("--package")

    profile = sub.add_parser("profile")
    profile.add_argument("name")
    profile.add_argument("action", choices=["install", "launch", "stop", "logs", "report"])

    args = parser.parse_args()
    output: dict[str, Any]
    try:
        if args.command == "devices":
            output = core.pico_devices()
        elif args.command == "info":
            output = core.pico_device_info(args.serial)
        elif args.command == "install":
            output = core.pico_install_apk(args.apk_path, args.serial)
        elif args.command == "launch":
            output = core.pico_launch_package(args.package, args.serial)
        elif args.command == "stop":
            output = core.pico_stop_package(args.package, args.serial)
        elif args.command == "package-info":
            output = core.pico_package_info(args.package, args.serial)
        elif args.command == "activity":
            output = core.pico_current_activity(args.serial)
        elif args.command == "logs":
            output = core.pico_logcat(args.filter, args.package, args.serial, args.tail)
        elif args.command == "clear-logs":
            output = core.pico_clear_logcat(args.serial)
        elif args.command == "screenshot":
            output = core.pico_screenshot(args.output, args.serial)
        elif args.command == "screenrecord":
            output = core.pico_screenrecord(args.seconds, args.output, args.serial)
        elif args.command == "report":
            output = core.pico_diagnostic_report(args.package, args.serial)
        elif args.command == "profile":
            output = core.pico_profile_run(args.name, args.action, args.serial)
        else:
            raise AssertionError(args.command)
    except AdbError as exc:
        output = {"error": str(exc), "command": exc.command, "returncode": exc.returncode, "stderr": exc.stderr.strip()}
        print(json.dumps(output, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(1) from exc
    except Exception as exc:
        output = {"error": str(exc), "type": exc.__class__.__name__}
        print(json.dumps(output, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(1) from exc
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
