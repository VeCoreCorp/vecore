"""Запуск пользовательских CLI-команд без shell."""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Sequence


@dataclass
class Result:
    ok: bool
    stdout: str
    stderr: str
    code: int

    @property
    def text(self) -> str:
        return (self.stdout or self.stderr or "").strip()


def which(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def run(cmd: Sequence[str], timeout: int = 15) -> Result:
    try:
        proc = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)
        return Result(proc.returncode == 0, proc.stdout, proc.stderr, proc.returncode)
    except FileNotFoundError:
        return Result(False, "", f"command not found: {cmd[0]}", 127)
    except subprocess.TimeoutExpired:
        return Result(False, "", f"timeout: {' '.join(cmd)}", 124)
    except Exception as exc:  # noqa: BLE001
        return Result(False, "", str(exc), 1)


def quote(cmd: Sequence[str]) -> str:
    return " ".join(_q(a) for a in cmd)


def _q(arg: str) -> str:
    if arg and all(ch.isalnum() or ch in "._-/:=@," for ch in arg):
        return arg
    # Аргументы вида "['uuid']" (GSettings strv) в двойных кавычках читаются
    # заметно проще, чем '\''-экранирование, и так же валидны для shell.
    if "'" in arg and '"' not in arg and not any(ch in arg for ch in "$`\\!\n"):
        return '"' + arg + '"'
    return "'" + arg.replace("'", "'\\''") + "'"
