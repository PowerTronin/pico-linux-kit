from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


class AdbError(RuntimeError):
    def __init__(self, message: str, *, command: list[str] | None = None, returncode: int | None = None, stderr: str = ""):
        super().__init__(message)
        self.command = command or []
        self.returncode = returncode
        self.stderr = stderr


@dataclass(frozen=True)
class AdbResult:
    args: list[str]
    returncode: int
    stdout: str
    stderr: str


class Adb:
    def __init__(self, adb_path: str = "adb", timeout: int = 30):
        resolved = shutil.which(adb_path) if "/" not in adb_path else adb_path
        if not resolved:
            raise AdbError(f"adb not found: {adb_path}")
        self.adb_path = resolved
        self.timeout = timeout

    def run(
        self,
        args: list[str],
        *,
        serial: str | None = None,
        timeout: int | None = None,
        binary: bool = False,
        allow_fail: bool = False,
    ) -> AdbResult | bytes:
        command = [self.adb_path]
        if serial:
            command += ["-s", serial]
        command += args
        try:
            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                timeout=timeout or self.timeout,
                text=not binary,
            )
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"adb command timed out after {timeout or self.timeout}s", command=command) from exc

        if completed.returncode != 0 and not allow_fail:
            stderr = completed.stderr if isinstance(completed.stderr, str) else completed.stderr.decode(errors="replace")
            raise AdbError("adb command failed", command=command, returncode=completed.returncode, stderr=stderr)

        if binary:
            return completed.stdout
        return AdbResult(command, completed.returncode, completed.stdout, completed.stderr)

    def shell(self, shell_args: list[str], *, serial: str | None = None, timeout: int | None = None) -> str:
        # Shell arguments are passed as argv tokens; callers expose only allowlisted operations.
        result = self.run(["shell", *shell_args], serial=serial, timeout=timeout)
        assert isinstance(result, AdbResult)
        return result.stdout.strip()
