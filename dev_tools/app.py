#!/usr/bin/env python3

"""
 @Time    : 2026/12/02 11:57
 @Author  : zhanglp8181
 @File    : app.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Local application lifecycle behind the repository's ``app.sh`` entry point.

The database is a separately managed Compose service in both modes.  In
particular, stopping or restarting the application never removes its volume.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import select
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parent.parent
SOURCE_COMPONENTS = ("ingestion", "backend", "frontend")
MIGRATION_LOGS = (
    "backend-migrate",
    "frontend-migrate",
    "prisma-generate",
    "frontend-build",
)
DOCKER_COMPONENTS = {
    "ingestion": "ingestion-service",
    "backend": "semanexus",
    "frontend": "semanexus-frontend",
}
HEALTH_PATHS = {
    "ingestion": "/health",
    "backend": "/api/health",
    "frontend": "/api/health",
}
TARGET_PORTS = {"postgres": 5432, "ingestion": 3002, "backend": 3001, "frontend": 3000}
INSTANCE_ENV = "SEMANEXUS_APP_INSTANCE"


class AppError(Exception):
    """An actionable startup or lifecycle error, without a Python traceback."""


def say(message: str) -> None:
    print(message, flush=True)


def command_exists(name: str) -> None:
    if shutil.which(name) is None:
        raise AppError(f"未找到 {name}，请先安装后重试。")


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError, OSError):
        return None
    return value if isinstance(value, dict) else None


def write_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(
        temporary,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(value, stream)
        stream.write("\n")
    os.replace(temporary, path)


def dependency_fingerprint(root: Path, paths: tuple[str, ...]) -> str:
    """Identify the checked-in dependency inputs for one checkout."""
    digest = hashlib.sha256(str(root.resolve()).encode())
    for name in paths:
        path = root / name
        try:
            content = path.read_bytes()
        except OSError as exc:
            raise AppError(f"无法读取依赖文件 {path}：{exc}") from exc
        digest.update(name.encode())
        digest.update(b"\0")
        digest.update(content)
        digest.update(b"\0")
    return digest.hexdigest()


def dependency_environment(path: Path) -> list[int] | None:
    """Distinguish a recreated environment from the one previously synced."""
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return [info.st_dev, info.st_ino]


def proc_info(pid: int) -> dict[str, int | str] | None:
    """Read Linux process identity, including its kernel start time and session."""
    try:
        path = Path(f"/proc/{pid}")
        stat = (path / "stat").read_text(encoding="utf-8").rsplit(") ", 1)[1].split()
        return {
            "state": stat[0],
            "ppid": int(stat[1]),
            "pgid": int(stat[2]),
            "session": int(stat[3]),
            "start": int(stat[19]),
            "uid": path.stat().st_uid,
        }
    except (
        FileNotFoundError,
        PermissionError,
        IndexError,
        ValueError,
        ProcessLookupError,
    ):
        return None


def boot_id() -> str:
    try:
        return (
            Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
        )
    except OSError as exc:
        raise AppError("源码方式需要可读取的 Linux /proc。") from exc


def process_matches(record: dict[str, Any] | None) -> bool:
    if not record or not isinstance(record.get("pid"), int):
        return False
    info = proc_info(record["pid"])
    return bool(
        info
        and info["state"] != "Z"
        and record.get("boot_id") == boot_id()
        and info["start"] == record.get("start")
        and info["uid"] == os.getuid()
        and info["pgid"] == record["pid"]
        and info["session"] == record["pid"]
    )


def group_members(pgid: int) -> list[dict[str, int | str]]:
    result = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        info = proc_info(int(path.name))
        if info and info["state"] != "Z" and info["pgid"] == pgid:
            result.append({"pid": int(path.name), **info})
    return result


def tagged_members(record: dict[str, Any]) -> list[dict[str, int | str]]:
    """Find descendants that kept the instance marker even after setsid()."""
    instance = record.get("instance")
    start = record.get("start")
    if (
        record.get("boot_id") != boot_id()
        or not isinstance(instance, str)
        or not re.fullmatch(r"[0-9a-f]{48}", instance)
        or not isinstance(start, int)
    ):
        return []
    result = []
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        pid = int(path.name)
        info = proc_info(pid)
        if (
            info
            and info["state"] != "Z"
            and info["uid"] == os.getuid()
            and info["start"] >= start
            and process_has_instance(pid, instance)
        ):
            result.append({"pid": pid, **info})
    return result


def residual_members(record: dict[str, Any]) -> bool:
    return bool(
        isinstance(record.get("pid"), int)
        and record.get("boot_id") == boot_id()
        and (group_members(record["pid"]) or tagged_members(record))
    )


def stop_owned_process(record: dict[str, Any] | None, timeout: float = 12) -> None:
    """Stop only a process session this checkout started and can still identify."""
    if not record or not isinstance(record.get("pid"), int):
        return
    pid = record["pid"]
    if not process_matches(record):
        if residual_members(record):
            # A dead leader can leave workers serving requests. Only an
            # inherited instance marker identifies them, even if a child
            # moved to another session; a numerical group ID is insufficient.
            stop_orphaned_group(record, timeout=timeout)
        return
    if pid == os.getpgrp():
        raise AppError("拒绝停止当前命令所在的进程组。")
    members = group_members(pid)
    if any(
        member["uid"] != os.getuid() or member["session"] != pid for member in members
    ):
        raise AppError(f"进程组 {pid} 包含非本应用进程，未发送停止信号。")
    with contextlib.suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGTERM)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not group_members(pid):
            if tagged_members(record):
                stop_orphaned_group(record, timeout=timeout)
            return
        time.sleep(0.1)
    # Escalation is allowed only while the original session leader still exists.
    if not process_matches(record):
        stop_orphaned_group(record, timeout=0)
        return
    members = group_members(pid)
    if any(
        member["uid"] != os.getuid() or member["session"] != pid for member in members
    ):
        raise AppError(f"进程组 {pid} 的归属发生变化，未强制终止。")
    with contextlib.suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGKILL)
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if not group_members(pid):
            if tagged_members(record):
                stop_orphaned_group(record, timeout=0)
            return
        time.sleep(0.1)
    raise AppError(f"进程组 {pid} 未能停止，请检查日志和进程状态。")


def port_available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("0.0.0.0", port))
            return True
        except OSError:
            return False


def is_next_server_process(argv: list[str], cwd: Path, frontend: Path) -> bool:
    return (
        cwd == frontend
        and bool(argv)
        and (
            argv[0].startswith("next-server")
            or (
                any(command in argv for command in ("dev", "start"))
                and any(
                    arg.endswith("/next/dist/bin/next")
                    or arg.endswith("/node_modules/.bin/next")
                    for arg in argv
                )
            )
        )
    )


def find_next_server_process(frontend: Path) -> int | None:
    """Do not build over a Next.js server using the same checkout."""
    for path in Path("/proc").iterdir():
        if not path.name.isdigit():
            continue
        try:
            if path.stat().st_uid != os.getuid():
                continue
            cwd = (path / "cwd").resolve(strict=True)
            argv = [
                os.fsdecode(item)
                for item in (path / "cmdline").read_bytes().split(b"\0")
                if item
            ]
            if is_next_server_process(argv, cwd, frontend.resolve()):
                return int(path.name)
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
    return None


def listener_pids(port: int) -> set[int]:
    """Identify every visible TCP listener, or fail rather than guess."""
    command_exists("ss")
    result = subprocess.run(
        ["ss", "-H", "-ltnp", f"sport = :{port}"], capture_output=True, text=True
    )
    if result.returncode:
        raise AppError(f"无法检查端口 {port} 的进程归属。")
    pids: set[int] = set()
    for line in result.stdout.splitlines():
        owners = re.findall(r"\bpid=(\d+)", line)
        if not owners:
            raise AppError(
                f"无法确认端口 {port} 的占用者（可能是容器或其他用户），不会结束该占用者。"
            )
        pids.update(int(owner) for owner in owners)
    if not pids and not port_available(port):
        raise AppError(f"无法确认端口 {port} 的占用者，未结束进程。")
    return pids


def ancestor_pids(pid: int) -> set[int]:
    result: set[int] = set()
    while pid > 0 and pid not in result:
        result.add(pid)
        info = proc_info(pid)
        if not info:
            break
        pid = int(info["ppid"])
    return result


def is_descendant(pid: int, ancestor: int) -> bool:
    return ancestor in ancestor_pids(pid)


def process_name(pid: int) -> str:
    try:
        name = Path(f"/proc/{pid}/comm").read_text(encoding="utf-8").strip()
        if not name:
            raise ValueError("empty process name")
        return name
    except (OSError, UnicodeError, ValueError) as exc:
        raise AppError(f"无法确认进程 {pid} 的类型，未结束进程。") from exc


def same_mount_namespace(pid: int) -> bool:
    try:
        return (
            os.stat("/proc/self/ns/mnt").st_ino == os.stat(f"/proc/{pid}/ns/mnt").st_ino
        )
    except OSError:
        return False


def process_has_instance(pid: int, instance: str) -> bool:
    try:
        marker = f"{INSTANCE_ENV}={instance}".encode()
        return marker in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    except OSError:
        return False


def source_port_owned(port: int, record: dict[str, Any] | None) -> bool:
    """Require every listener to belong to the recorded application session."""
    if not process_matches(record) or not record:
        return False
    try:
        listeners = listener_pids(port)
    except AppError:
        return False
    if not listeners:
        return False
    for pid in listeners:
        info = proc_info(pid)
        instance = record.get("instance")
        if not (
            info
            and info["state"] != "Z"
            and info["uid"] == os.getuid()
            and info["pgid"] == record["pid"]
            and info["session"] == record["pid"]
            and info["start"] >= record["start"]
            and same_mount_namespace(pid)
            and (not instance or process_has_instance(pid, instance))
        ):
            return False
    return process_matches(record)


PROTECTED_PROCESSES = {
    "postgres",
    "postmaster",
    "mysqld",
    "mariadbd",
    "mongod",
    "redis-server",
    "docker-proxy",
    "dockerd",
    "containerd",
    "rootlesskit",
    "slirp4netns",
    "conmon",
    "systemd",
    "sshd",
}


@dataclass
class ProcessHandle:
    pid: int
    start: int
    name: str
    fd: int

    def alive(self) -> bool:
        poller = select.poll()
        poller.register(self.fd, select.POLLIN)
        return not poller.poll(0)

    def send(self, sig: int) -> None:
        if self.alive():
            try:
                signal.pidfd_send_signal(self.fd, sig)
            except ProcessLookupError:
                pass


def member_has_exited(member: dict[str, int | str], timeout: float = 0.2) -> bool:
    """Allow /proc to settle when a process exits during an identity check."""
    deadline = time.monotonic() + timeout
    while True:
        current = proc_info(int(member["pid"]))
        if (
            not current
            or current["state"] == "Z"
            or current["start"] != member["start"]
        ):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.02)


def verified_orphan_members(record: dict[str, Any]) -> list[dict[str, int | str]]:
    """Identify surviving members without trusting a recycled group ID alone."""
    pid = record.get("pid")
    start = record.get("start")
    if not isinstance(pid, int) or not isinstance(start, int):
        raise AppError("残留进程记录不完整，未结束进程。")
    if record.get("boot_id") != boot_id():
        return []
    group = group_members(pid)
    members = tagged_members(record)
    if not group and not members:
        return []
    instance = record.get("instance")
    if not isinstance(instance, str) or not re.fullmatch(r"[0-9a-f]{48}", instance):
        raise AppError(
            f"进程组 {pid} 存在残留进程，但缺少可信的启动标记；未结束进程，请人工核实。"
        )
    tagged = {(item["pid"], item["start"]) for item in members}
    for member in group:
        if (member["pid"], member["start"]) not in tagged:
            if member_has_exited(member):
                continue
            raise AppError(f"残留进程 {member['pid']} 的归属无法确认，未结束进程。")
    forbidden = ancestor_pids(os.getpid())
    verified = []
    for member in members:
        member_pid = int(member["pid"])
        if not (
            member["uid"] == os.getuid()
            and member["start"] >= start
            and member_pid not in forbidden
            and same_mount_namespace(member_pid)
            and process_has_instance(member_pid, instance)
        ):
            if member_has_exited(member):
                continue
            raise AppError(f"残留进程 {member_pid} 的归属无法确认，未结束进程。")
        try:
            protected = (
                process_name(member_pid).lower().split()[0].rstrip(":")
                in PROTECTED_PROCESSES
            )
        except AppError:
            if member_has_exited(member):
                continue
            raise
        if protected:
            raise AppError(f"残留进程 {member_pid} 是受保护进程，未结束进程。")
        verified.append(member)
    return verified


def orphan_handle(
    member: dict[str, int | str], record: dict[str, Any]
) -> ProcessHandle | None:
    pid = int(member["pid"])
    try:
        fd = os.pidfd_open(pid, 0)
    except OSError as exc:
        if member_has_exited(member):
            return None
        raise AppError(f"无法安全确认残留进程 {pid} 的身份，请重试。") from exc
    after = proc_info(pid)
    if not (
        after
        and after["start"] == member["start"]
        and after["uid"] == os.getuid()
        and same_mount_namespace(pid)
        and process_has_instance(pid, str(record["instance"]))
    ):
        os.close(fd)
        if member_has_exited(member):
            return None
        raise AppError(f"残留进程 {pid} 的身份已变化，未结束进程。")
    try:
        name = process_name(pid)
    except AppError:
        os.close(fd)
        if member_has_exited(member):
            return None
        raise
    return ProcessHandle(pid, int(member["start"]), name, fd)


def stop_orphaned_group(record: dict[str, Any], timeout: float = 12) -> None:
    """Terminate only verified surviving descendants of one recorded session."""
    if not verified_orphan_members(record):
        return
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise AppError(
            "安全回收残留进程需要支持 pidfd 的 Linux Python，请重试 ./app.sh restart --force。"
        )
    handles: dict[tuple[int, int], ProcessHandle] = {}
    signaled: set[tuple[int, int]] = set()
    try:
        deadline = time.monotonic() + timeout
        while True:
            members = verified_orphan_members(record)
            if not members:
                return
            pending = [
                item
                for item in members
                if (int(item["pid"]), int(item["start"])) not in signaled
            ]
            staged: list[ProcessHandle] = []
            try:
                for item in pending:
                    handle = orphan_handle(item, record)
                    if handle:
                        staged.append(handle)
            except Exception:
                for handle in staged:
                    os.close(handle.fd)
                raise
            for handle in staged:
                key = (handle.pid, handle.start)
                handles[key] = handle
                signaled.add(key)
                say(f"正在停止已验证的残留进程：PID {handle.pid}（{handle.name}）")
                handle.send(signal.SIGTERM)
            if time.monotonic() >= deadline:
                break
            time.sleep(0.1)

        members = verified_orphan_members(record)
        staged = []
        try:
            for item in members:
                key = (int(item["pid"]), int(item["start"]))
                if key not in handles:
                    handle = orphan_handle(item, record)
                    if handle:
                        staged.append(handle)
        except Exception:
            for handle in staged:
                os.close(handle.fd)
            raise
        for handle in staged:
            handles[(handle.pid, handle.start)] = handle
        for item in members:
            handle = handles.get((int(item["pid"]), int(item["start"])))
            if handle:
                handle.send(signal.SIGKILL)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if not verified_orphan_members(record):
                return
            time.sleep(0.1)
        raise AppError(f"进程组 {record['pid']} 的残留进程未能退出。")
    finally:
        for handle in handles.values():
            os.close(handle.fd)


def release_ports(
    ports: dict[str, int],
    frontend_pid: int | None = None,
    *,
    grace_timeout: float = 8,
    kill_timeout: float = 3,
) -> None:
    """Release explicitly requested app ports, after validating all owners.

    Only same-user local processes are eligible. A pidfd binds each signal to
    the process originally inspected, even if the numerical PID is reused.
    """
    busy = {name: port for name, port in ports.items() if not port_available(port)}
    owners = {port: listener_pids(port) for port in busy.values()}
    listeners = set().union(*owners.values()) if owners else set()
    if frontend_pid is not None and not any(
        is_descendant(pid, frontend_pid) for pid in listeners
    ):
        raise AppError(
            f"同一工作目录的前端进程（PID {frontend_pid}）未占用本次应用端口，未结束该进程。"
        )
    targets = set(listeners)
    if frontend_pid is not None:
        # Next's parent may not hold the listening FD, but it can restart its
        # child and keeps the checkout's dev lock alive.
        targets.add(frontend_pid)
    if not targets:
        return
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise AppError("强制释放端口需要支持 pidfd 的 Linux Python。")

    own_ancestors = ancestor_pids(os.getpid())
    handles: list[ProcessHandle] = []
    try:
        for pid in sorted(targets):
            info = proc_info(pid)
            if not info or info["state"] == "Z":
                raise AppError(f"进程 {pid} 已变化，请重试。")
            if info["uid"] != os.getuid() or pid in own_ancestors:
                raise AppError(f"进程 {pid} 不属于可安全结束的当前用户应用。")
            if not same_mount_namespace(pid):
                raise AppError(f"进程 {pid} 的运行环境无法确认，未结束容器或隔离进程。")
            name = process_name(pid)
            if name.lower().split()[0].rstrip(":") in PROTECTED_PROCESSES:
                raise AppError(f"进程 {pid}（{name}）受保护，未结束进程。")
            try:
                fd = os.pidfd_open(pid, 0)
            except OSError as exc:
                raise AppError(f"无法安全确认进程 {pid} 的身份，未结束进程。") from exc
            after = proc_info(pid)
            if (
                not after
                or after["start"] != info["start"]
                or after["uid"] != info["uid"]
            ):
                os.close(fd)
                raise AppError(f"进程 {pid} 的身份已变化，未结束进程。")
            handles.append(ProcessHandle(pid, int(info["start"]), name, fd))

        # Do not terminate any owner if the set changed during inspection.
        for port, original in owners.items():
            current = listener_pids(port)
            if not current.issubset(original):
                raise AppError(f"端口 {port} 的占用者已变化，未结束进程；请重试。")
        say("正在结束占用应用端口的进程：")
        for handle in handles:
            say(f"  PID {handle.pid}（{handle.name}）")
            handle.send(signal.SIGTERM)

        deadline = time.monotonic() + grace_timeout
        while time.monotonic() < deadline:
            ports_free = all(port_available(port) for port in busy.values())
            next_stopped = frontend_pid is None or all(
                not handle.alive() for handle in handles if handle.pid == frontend_pid
            )
            if ports_free and next_stopped:
                return
            time.sleep(0.1)

        # Escalate only the original, still-listening processes (and the
        # original Next parent), never a replacement that appeared later.
        remaining: set[int] = set()
        for port, original in owners.items():
            current = listener_pids(port)
            if not current.issubset(original):
                raise AppError(f"端口 {port} 出现新的占用者，未强制结束新进程。")
            remaining.update(current)
        if frontend_pid is not None:
            remaining.add(frontend_pid)
        for handle in handles:
            if handle.pid in remaining:
                handle.send(signal.SIGKILL)
        deadline = time.monotonic() + kill_timeout
        while time.monotonic() < deadline:
            if all(port_available(port) for port in busy.values()) and (
                frontend_pid is None
                or all(
                    not handle.alive()
                    for handle in handles
                    if handle.pid == frontend_pid
                )
            ):
                return
            time.sleep(0.1)
        raise AppError("端口释放超时，请检查占用进程后重试。")
    finally:
        for handle in handles:
            os.close(handle.fd)


def http_ready(port: int, path: str, timeout: float = 2) -> bool:
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}{path}", timeout=timeout
        ) as response:
            return response.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


@dataclass
class Configuration:
    project: str
    files: list[Path]
    env_file: Path
    compose_env: dict[str, str]
    model: dict[str, Any]
    ports: dict[str, int]


class Application:
    def __init__(self) -> None:
        self.root = ROOT
        self.state = Path(
            os.environ.get("APP_RUNTIME_DIR", str(ROOT / ".app"))
        ).expanduser()
        if not self.state.is_absolute():
            self.state = ROOT / self.state
        self.logs = self.state / "logs"
        self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        for directory in (self.state, self.logs):
            if directory == self.logs:
                directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if directory.is_symlink() or directory.stat().st_uid != os.getuid():
                raise AppError(
                    f"运行目录必须由当前用户持有且不能是符号链接：{directory}"
                )
            if directory.stat().st_mode & 0o077:
                raise AppError(
                    f"运行目录包含其他用户可访问的权限，请改为 700：{directory}"
                )
        self.config: Configuration | None = None

    @contextlib.contextmanager
    def locked(self) -> Iterator[None]:
        lock_path = self.state / "app.lock"
        fd = os.open(
            lock_path,
            os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise AppError("另一个 app.sh 操作正在进行，请稍后重试。") from exc
            yield

    def selected_env_file(self) -> Path:
        path = Path(
            os.environ.get("APP_ENV_FILE", str(self.root / ".env"))
        ).expanduser()
        return path if path.is_absolute() else self.root / path

    def init_env(self) -> None:
        path = self.selected_env_file()
        if path.exists():
            raise AppError(f"配置文件已存在，未覆盖：{path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with (
            os.fdopen(fd, "wb") as output,
            (self.root / ".env.example").open("rb") as source,
        ):
            shutil.copyfileobj(source, output)
        say(f"已创建配置文件：{path}。请先填写密码、访问地址和模型配置，再启动。")

    def compose_project(self) -> str:
        requested = os.environ.get("APP_COMPOSE_PROJECT")
        if requested is not None:
            return requested
        record = self.mode_record() or read_json(self.state / "last-mode.json") or {}
        recorded_project = record.get("project")
        if isinstance(recorded_project, str) and recorded_project:
            return recorded_project

        return "semanexus"

    def load_config(self) -> Configuration:
        if self.config:
            return self.config
        command_exists("docker")
        env_file = self.selected_env_file()
        if not env_file.is_file():
            raise AppError("缺少 .env 配置。请运行 ./app.sh init，填写配置后再启动。")

        requested_override = os.environ.get("APP_COMPOSE_OVERRIDE")
        local_override = self.root / ".env.compose.local"
        if requested_override == "none":
            override = None
        elif requested_override:
            override = Path(requested_override).expanduser()
            if not override.is_absolute():
                override = self.root / override
            if not override.is_file():
                raise AppError(f"Compose 覆盖文件不存在：{override}")
        else:
            override = local_override if local_override.is_file() else None

        project = self.compose_project()
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project):
            raise AppError(
                "APP_COMPOSE_PROJECT 只能包含小写字母、数字、短横线和下划线。"
            )
        files = [self.root / "docker-compose.yml", self.root / "docker-compose.app.yml"]
        if override:
            files.append(override)
        env = dict(os.environ)
        env.update(
            APP_ENV_FILE=str(env_file),
            APP_COMPOSE_PROJECT=project,
            # Container-to-container traffic must not inherit a host URL.
            PYTHON_API_URL="http://semanexus:3001",
        )
        command = self.compose_command(
            project, files, env_file, ["config", "--format", "json"]
        )
        try:
            result = subprocess.run(
                command, cwd=self.root, env=env, capture_output=True, text=True
            )
        except OSError as exc:
            raise AppError(f"无法运行 Docker Compose：{exc}") from exc
        if result.returncode:
            raise AppError(f"Docker Compose 配置无效：{result.stderr.strip()}")
        try:
            model = json.loads(result.stdout)
            service_names = {"postgres": "postgres", **DOCKER_COMPONENTS}
            ports = {}
            for name, service in service_names.items():
                entries = model["services"][service]["ports"]
                matches = [
                    entry
                    for entry in entries
                    if int(entry["target"]) == TARGET_PORTS[name]
                ]
                if len(matches) != 1:
                    raise ValueError(f"{service} 需要恰好一个宿主机端口映射")
                ports[name] = int(matches[0]["published"])
            if len(set(ports.values())) != len(ports):
                raise ValueError("应用和数据库的宿主机端口不能重复")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise AppError(f"无法读取 Compose 端口配置：{exc}") from exc
        self.config = Configuration(project, files, env_file, env, model, ports)
        return self.config

    @staticmethod
    def compose_command(
        project: str, files: list[Path], env_file: Path, args: list[str]
    ) -> list[str]:
        command = ["docker", "compose", "--env-file", str(env_file), "-p", project]
        for file in files:
            command.extend(["-f", str(file)])
        return [*command, *args]

    def compose(
        self, *args: str, capture: bool = False, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        config = self.load_config()
        command = self.compose_command(
            config.project, config.files, config.env_file, list(args)
        )
        result = subprocess.run(
            command,
            cwd=self.root,
            env=config.compose_env,
            text=True,
            capture_output=capture,
        )
        if check and result.returncode:
            detail = (
                f"：{result.stderr.strip()}"
                if capture and result.stderr.strip()
                else ""
            )
            raise AppError(f"Docker Compose 命令失败{detail}")
        return result

    def source_env(self) -> dict[str, str]:
        config = self.load_config()
        # Compose resolves dotenv quoting and interpolation for us. Never print
        # the resulting environment: it contains database and model secrets.
        configured = config.model["services"]["semanexus"].get("environment", {})
        env = {
            **os.environ,
            **{key: str(value or "") for key, value in configured.items()},
        }
        env.update(
            POSTGRES_HOST="127.0.0.1",
            POSTGRES_PORT=str(config.ports["postgres"]),
            INGESTION_SERVICE_URL=f"http://127.0.0.1:{config.ports['ingestion']}",
            PYTHON_API_URL=f"http://127.0.0.1:{config.ports['backend']}",
        )
        return env

    def container_id(self, service: str) -> str:
        containers = self.compose(
            "ps", "-aq", service, capture=True
        ).stdout.splitlines()
        if len(containers) > 1:
            raise AppError(f"发现多个 {service} 容器，无法安全确定要管理的对象。")
        return containers[0] if containers else ""

    def inspect_container(self, container: str) -> dict[str, Any]:
        result = subprocess.run(
            ["docker", "inspect", container], capture_output=True, text=True
        )
        if result.returncode:
            raise AppError("无法检查数据库容器，请确认 Docker 正常运行。")
        try:
            return json.loads(result.stdout)[0]
        except (ValueError, IndexError) as exc:
            raise AppError("无法读取数据库容器状态。") from exc

    def database_status(self) -> str:
        container = self.container_id("postgres")
        if not container:
            return "未创建"
        info = self.inspect_container(container)
        state = info["State"]
        health = state.get("Health", {}).get("Status")
        return f"{state.get('Status', 'unknown')}{' / ' + health if health else ''}"

    def ensure_database(self) -> None:
        config = self.load_config()
        say("正在准备 Docker 数据库……")
        container = self.container_id("postgres")
        if container:
            info = self.inspect_container(container)
            labels = info["Config"].get("Labels") or {}
            if (
                labels.get("com.docker.compose.project") != config.project
                or labels.get("com.docker.compose.service") != "postgres"
            ):
                raise AppError("数据库容器归属不匹配，未修改或重建容器。")
            original_env = dict(
                item.split("=", 1) for item in info["Config"]["Env"] if "=" in item
            )
            expected = config.model["services"]["postgres"]["environment"]
            for key in ("POSTGRES_USER", "POSTGRES_DB"):
                if str(expected.get(key, "")) != original_env.get(key, ""):
                    raise AppError(
                        f"现有数据库容器的 {key} 与配置不一致，未修改容器或数据。"
                    )
            ports = info["NetworkSettings"]["Ports"].get("5432/tcp") or []
            if info["State"]["Running"] and not any(
                str(entry.get("HostPort")) == str(config.ports["postgres"])
                for entry in ports
            ):
                raise AppError("现有数据库的宿主机端口与配置不一致，未重建容器。")
            if not info["State"]["Running"]:
                bindings = (
                    info.get("HostConfig", {}).get("PortBindings", {}).get("5432/tcp")
                    or []
                )
                if not any(
                    str(entry.get("HostPort")) == str(config.ports["postgres"])
                    for entry in bindings
                ):
                    raise AppError(
                        "现有数据库的宿主机端口与配置不一致，未启动或重建容器。"
                    )
                # Start the existing container unchanged, instead of letting
                # `compose up` recreate a database after a config change.
                result = subprocess.run(
                    ["docker", "start", container], capture_output=True, text=True
                )
                if result.returncode:
                    raise AppError(f"无法启动现有数据库容器：{result.stderr.strip()}")
        else:
            self.compose("up", "-d", "--no-deps", "postgres")
            container = self.container_id("postgres")
            if not container:
                raise AppError("数据库容器未创建成功。")
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            info = self.inspect_container(container)
            state = info["State"]
            status = state.get("Health", {}).get("Status")
            if state.get("Running") and status == "healthy":
                ports = info["NetworkSettings"]["Ports"].get("5432/tcp") or []
                if not any(
                    str(item.get("HostPort")) == str(config.ports["postgres"])
                    for item in ports
                ):
                    raise AppError("数据库启动后的宿主机端口与配置不一致。")
                say(f"数据库已就绪（127.0.0.1:{config.ports['postgres']}）。")
                return
            if state.get("Status") in {"exited", "dead"} or status == "unhealthy":
                break
            time.sleep(1)
        raise AppError("数据库未能就绪，请查看 ./app.sh logs db；数据卷未删除。")

    def ensure_source_dependencies(self, force: bool = False) -> None:
        if not Path("/proc/self/stat").exists():
            raise AppError("源码方式当前支持 Linux，需要可读取的 /proc。")
        command_exists("node")
        command_exists("pnpm")
        command_exists("ss")
        state_path = self.state / "dependencies.json"
        previous = read_json(state_path) or {}
        python_inputs = ("pyproject.toml", "uv.lock", ".python-version")
        python_fingerprint = dependency_fingerprint(self.root, python_inputs)
        python_state = {
            "fingerprint": python_fingerprint,
            "environment": dependency_environment(self.root / ".venv"),
        }
        python = self.root / ".venv/bin/python"
        ready = (
            python.exists()
            and subprocess.run(
                [str(python), "-c", "import alembic, dotenv, fastapi, uvicorn"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
            == 0
        )
        if force or not ready or previous.get("python") != python_state:
            command_exists("uv")
            previous.pop("python", None)
            write_json(state_path, previous)
            say("正在安装或同步 Python 依赖……")
            result = subprocess.run(
                ["uv", "sync", "--locked", "--inexact"], cwd=self.root
            )
            if result.returncode:
                raise AppError("Python 依赖安装失败。")
            if dependency_fingerprint(self.root, python_inputs) != python_fingerprint:
                raise AppError("Python 依赖文件在安装期间发生变化，请重试。")
            previous["python"] = {
                "fingerprint": python_fingerprint,
                "environment": dependency_environment(self.root / ".venv"),
            }
            write_json(state_path, previous)
        frontend = self.root / "frontend"
        frontend_inputs = ("package.json", "pnpm-lock.yaml")
        frontend_fingerprint = dependency_fingerprint(frontend, frontend_inputs)
        frontend_state = {
            "fingerprint": frontend_fingerprint,
            "environment": dependency_environment(frontend / "node_modules"),
        }
        if (
            force
            or previous.get("frontend") != frontend_state
            or not all(
                (frontend / path).exists()
                for path in ("node_modules/.bin/next", "node_modules/.bin/prisma")
            )
        ):
            previous.pop("frontend", None)
            write_json(state_path, previous)
            say("正在安装前端依赖……")
            result = subprocess.run(
                ["pnpm", "install", "--frozen-lockfile"], cwd=frontend
            )
            if result.returncode:
                raise AppError("前端依赖安装失败。")
            if (
                dependency_fingerprint(frontend, frontend_inputs)
                != frontend_fingerprint
            ):
                raise AppError("前端依赖文件在安装期间发生变化，请重试。")
            previous["frontend"] = {
                "fingerprint": frontend_fingerprint,
                "environment": dependency_environment(frontend / "node_modules"),
            }
            write_json(state_path, previous)

    def run_logged(
        self, name: str, command: list[str], cwd: Path, env: dict[str, str]
    ) -> None:
        path = self.logs / f"{name}.log"
        fd = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as log:
            result = subprocess.run(
                command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT
            )
        if result.returncode:
            raise AppError(f"{name} 失败，请查看日志：{path}")

    def run_compose_logged(self, name: str, *args: str) -> None:
        config = self.load_config()
        command = self.compose_command(
            config.project, config.files, config.env_file, list(args)
        )
        self.run_logged(name, command, self.root, config.compose_env)

    def migrate_source(self) -> None:
        env = self.source_env()
        say("正在同步后端和前端数据库结构……")
        # Python console-script shebangs can point at a checkout's old path
        # after the project directory is renamed. Run modules via the current
        # venv interpreter instead of trusting those generated entry points.
        self.run_logged(
            "backend-migrate",
            [str(self.root / ".venv/bin/python"), "-m", "alembic", "upgrade", "head"],
            self.root,
            env,
        )
        frontend = self.root / "frontend"
        env["FRONTEND_MIGRATION_PRESERVE_ANALYTICS"] = "1"
        self.run_logged("frontend-migrate", ["sh", "prisma/migrate.sh"], frontend, env)
        self.run_logged(
            "prisma-generate",
            [str(frontend / "node_modules/.bin/prisma"), "generate"],
            frontend,
            env,
        )

    def mode_record(self) -> dict[str, Any] | None:
        return read_json(self.state / "mode.json")

    def mode(self) -> str | None:
        record = self.mode_record()
        return (
            record.get("mode")
            if record and record.get("mode") in {"source", "docker"}
            else None
        )

    def check_active_context(self) -> None:
        """Do not control a different Compose project after configuration changes."""
        record = self.mode_record()
        if record and record.get("project") != self.load_config().project:
            raise AppError(
                "当前 Compose 项目与已启动应用不同，请使用原来的环境配置停止应用。"
            )

    def pid_path(self, component: str) -> Path:
        return self.state / f"{component}.json"

    def check_ports(self) -> None:
        ports = self.load_config().ports
        busy = [
            f"{name}({ports[name]})"
            for name in SOURCE_COMPONENTS
            if not port_available(ports[name])
        ]
        if busy:
            raise AppError(
                f"端口已被占用：{'、'.join(busy)}。未停止其他进程；"
                "确认占用者可以停止后，可为启动命令添加 --force。"
            )

    def check_unmanaged_containers(self, mode: str, force: bool = False) -> None:
        """Do not adopt, replace or duplicate another running application stack."""
        to_stop: list[str] = []
        for service in DOCKER_COMPONENTS.values():
            container = self.container_id(service)
            if not container:
                continue
            info = self.inspect_container(container)
            labels = info["Config"].get("Labels") or {}
            working_dir = labels.get("com.docker.compose.project.working_dir")
            if info["State"].get("Running"):
                if (
                    force
                    and labels.get("com.docker.compose.project")
                    == self.load_config().project
                    and working_dir
                    and Path(working_dir).resolve() == self.root.resolve()
                ):
                    to_stop.append(service)
                else:
                    raise AppError(
                        f"发现未由当前 app.sh 管理的运行中容器 {service}，未停止或替换。"
                    )
            if (
                mode == "docker"
                and working_dir
                and Path(working_dir).resolve() != self.root.resolve()
            ):
                raise AppError(
                    f"容器 {service} 属于其他工作目录，未替换；请使用独立 Compose 项目。"
                )
        if to_stop:
            say(f"正在停止本项目占用应用端口的容器：{', '.join(to_stop)}")
            self.compose("stop", *to_stop)

    def check_source_records(self) -> None:
        """Do not start another stack while a recorded session may still exist."""
        for name in SOURCE_COMPONENTS:
            path = self.pid_path(name)
            record = read_json(path)
            if not path.exists():
                continue
            if not record or not isinstance(record.get("pid"), int):
                raise AppError(f"{name} 的进程记录已损坏，请先检查 {path}。")
            if residual_members(record):
                if not process_matches(record) and not record.get("instance"):
                    raise AppError(
                        f"{name} 存在未标记的残留进程，归属无法确认，请人工核实。"
                    )
                raise AppError(
                    f"检测到 {name} 残留进程，请运行 ./app.sh restart --force。"
                )
            path.unlink(missing_ok=True)

    def source_records_alive(self) -> bool:
        for name in SOURCE_COMPONENTS:
            record = read_json(self.pid_path(name))
            if (
                record
                and isinstance(record.get("pid"), int)
                and residual_members(record)
            ):
                return True
        return False

    def has_source_orphans(self) -> bool:
        for name in SOURCE_COMPONENTS:
            record = read_json(self.pid_path(name))
            if (
                record
                and isinstance(record.get("pid"), int)
                and not process_matches(record)
                and residual_members(record)
            ):
                return True
        return False

    def has_tagged_source_records(self) -> bool:
        return any(
            bool((read_json(self.pid_path(name)) or {}).get("instance"))
            for name in SOURCE_COMPONENTS
        )

    def preflight_source_stop(self) -> None:
        """Validate all orphan groups before stopping any component."""
        for name in SOURCE_COMPONENTS:
            path = self.pid_path(name)
            if not path.exists():
                continue
            record = read_json(path)
            if not record or not isinstance(record.get("pid"), int):
                raise AppError(f"{name} 的进程记录已损坏，请先检查 {path}。")
            if not process_matches(record) and residual_members(record):
                verified_orphan_members(record)
                if not hasattr(os, "pidfd_open") or not hasattr(
                    signal, "pidfd_send_signal"
                ):
                    raise AppError("安全回收残留进程需要支持 pidfd 的 Linux Python。")

    def launch_source(
        self, component: str, command: list[str], cwd: Path, env: dict[str, str]
    ) -> None:
        path = self.logs / f"{component}.log"
        fd = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        os.fchmod(fd, 0o600)
        instance = secrets.token_hex(24)
        process_env = {**env, INSTANCE_ENV: instance}
        with os.fdopen(fd, "a", encoding="utf-8") as log:
            proc = subprocess.Popen(
                command,
                cwd=cwd,
                env=process_env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        info = proc_info(proc.pid)
        if not info:
            # The process is our unreaped child, so its PID cannot have been
            # reused while Popen still reports it running.
            if proc.poll() is None:
                proc.terminate()
            raise AppError(f"{component} 启动后立即退出，请查看 {path}")
        record = {
            "pid": proc.pid,
            "start": info["start"],
            "boot_id": boot_id(),
            "instance": instance,
        }
        try:
            write_json(self.pid_path(component), record)
        except (Exception, KeyboardInterrupt):
            # If persisting the record fails, do not leave an untracked
            # listener behind merely because the caller has not yet recorded
            # this component in its rollback list.
            try:
                stop_owned_process(record, timeout=3)
            except AppError as exc:
                print(f"清理未登记的 {component} 进程失败：{exc}", file=sys.stderr)
            raise

    def docker_port_owned(self, component: str, port: int) -> bool:
        service = DOCKER_COMPONENTS[component]
        container = self.container_id(service)
        if not container:
            return False
        info = self.inspect_container(container)
        labels = info.get("Config", {}).get("Labels") or {}
        port_map = info.get("NetworkSettings", {}).get("Ports") or {}
        mappings = port_map.get(f"{TARGET_PORTS[component]}/tcp") or []
        return bool(
            info.get("State", {}).get("Running")
            and labels.get("com.docker.compose.project") == self.load_config().project
            and labels.get("com.docker.compose.service") == service
            and any(str(item.get("HostPort")) == str(port) for item in mappings)
        )

    def component_port_owned(self, component: str, mode: str, port: int) -> bool:
        if mode == "source":
            return source_port_owned(port, read_json(self.pid_path(component)))
        return self.docker_port_owned(component, port)

    def component_ready(self, component: str, mode: str, port: int) -> bool:
        return bool(
            self.component_port_owned(component, mode, port)
            and http_ready(port, HEALTH_PATHS[component])
            and self.component_port_owned(component, mode, port)
        )

    def wait_ready(self, component: str, *, source: bool) -> None:
        port = self.load_config().ports[component]
        try:
            timeout = int(os.environ.get("APP_START_TIMEOUT", "120"))
        except ValueError as exc:
            raise AppError("APP_START_TIMEOUT 必须是秒数。") from exc
        deadline = time.monotonic() + max(1, timeout)
        while time.monotonic() < deadline:
            if source and not process_matches(read_json(self.pid_path(component))):
                raise AppError(
                    f"{component} 已退出，请查看 {self.logs / (component + '.log')}"
                )
            if self.component_ready(component, "source" if source else "docker", port):
                say(f"{component} 已就绪（端口 {port}）。")
                return
            time.sleep(0.5)
        raise AppError(f"{component} 就绪超时，请运行 ./app.sh logs {component}。")

    def start_source(self, started: list[str]) -> None:
        self.ensure_source_dependencies()
        self.migrate_source()
        env = self.source_env()
        # The local frontend always uses the regular production server.
        frontend_env = {**env, "NODE_ENV": "production", "NEXT_OUTPUT": ""}
        ports = self.load_config().ports
        python = str(self.root / ".venv/bin/python")
        frontend = self.root / "frontend"
        next_cli = str(frontend / "node_modules/next/dist/bin/next")
        say("正在构建前端，请稍候……")
        self.run_logged(
            "frontend-build", ["node", next_cli, "build"], frontend, frontend_env
        )
        commands = {
            "ingestion": (
                [
                    python,
                    "-m",
                    "uvicorn",
                    "semanexus.ingestion_service.__main__:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(ports["ingestion"]),
                ],
                self.root,
            ),
            "backend": (
                [
                    python,
                    "-m",
                    "uvicorn",
                    "semanexus.server.__main__:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(ports["backend"]),
                ],
                self.root,
            ),
            "frontend": (
                [
                    "node",
                    next_cli,
                    "start",
                    "-p",
                    str(ports["frontend"]),
                    "--hostname",
                    "0.0.0.0",
                ],
                frontend,
            ),
        }
        for name in SOURCE_COMPONENTS:
            command, cwd = commands[name]
            say(f"正在启动 {name}……")
            self.launch_source(
                name, command, cwd, frontend_env if name == "frontend" else env
            )
            started.append(name)
            self.wait_ready(name, source=True)

    def start_docker(self, started: list[str]) -> None:
        say("正在构建应用镜像……")
        self.compose("build", "semanexus-migrate", "frontend-migrate")
        say("正在同步后端和前端数据库结构……")
        self.run_compose_logged(
            "backend-migrate", "run", "--rm", "--no-deps", "semanexus-migrate"
        )
        self.run_compose_logged(
            "frontend-migrate", "run", "--rm", "--no-deps", "frontend-migrate"
        )
        for name in SOURCE_COMPONENTS:
            say(f"正在启动 {name} 容器……")
            started.append(name)
            self.compose("up", "-d", "--no-deps", DOCKER_COMPONENTS[name])
            self.wait_ready(name, source=False)

    def managed_active(self, mode: str) -> bool:
        if mode == "source":
            return any(
                process_matches(read_json(self.pid_path(name)))
                for name in SOURCE_COMPONENTS
            )
        for service in DOCKER_COMPONENTS.values():
            container = self.container_id(service)
            if container and self.inspect_container(container)["State"].get("Running"):
                return True
        return False

    def start(self, mode: str, force: bool = False) -> None:
        current = self.mode()
        if current:
            self.check_active_context()
        if current and self.managed_active(current):
            if force:
                say(f"正在停止已按 {current} 方式运行的应用……")
                self.stop(allow_port_conflicts=True)
            elif current == mode and all(
                self.component_ready(name, mode, self.load_config().ports[name])
                for name in SOURCE_COMPONENTS
            ):
                say(f"应用已按 {mode} 方式运行。")
                self.status()
                return
            else:
                raise AppError(
                    f"已有按 {current} 方式启动的应用在运行或部分运行，请先执行 ./app.sh stop。"
                )
        elif force and current in {None, "source"} and self.source_records_alive():
            self.stop(allow_port_conflicts=True)
        self.check_source_records()
        self.check_unmanaged_containers(mode, force=force)
        existing = None
        if mode == "source":
            existing = find_next_server_process(self.root / "frontend")
        if force:
            config = self.load_config()
            release_ports(
                {name: config.ports[name] for name in SOURCE_COMPONENTS}, existing
            )
        else:
            self.check_ports()
            if existing:
                raise AppError(
                    f"同一工作目录已有前端进程（PID {existing}），未停止或重复启动。"
                )
        if mode == "source":
            self.ensure_source_dependencies()
        self.ensure_database()
        config = self.load_config()
        write_json(
            self.state / "mode.json",
            {"mode": mode, "project": config.project, "ports": config.ports},
        )
        started: list[str] = []
        try:
            if mode == "source":
                self.start_source(started)
            else:
                self.start_docker(started)
        except (Exception, KeyboardInterrupt):
            # Only roll back application processes started in this attempt.
            # The database and its volume remain available for inspection.
            if mode == "source":
                for name in reversed(started):
                    try:
                        stop_owned_process(read_json(self.pid_path(name)))
                        self.pid_path(name).unlink(missing_ok=True)
                    except AppError as exc:
                        print(f"清理 {name} 时遇到问题：{exc}", file=sys.stderr)
            elif started:
                self.compose(
                    "stop",
                    *(DOCKER_COMPONENTS[name] for name in reversed(started)),
                    check=False,
                )
            raise
        say("应用已启动。")
        self.status()

    def stop(
        self, *, allow_port_conflicts: bool = False, port_timeout: float = 3
    ) -> None:
        mode = self.mode()
        if not mode:
            # A crash or a deleted mode file must not strand process records.
            if self.source_records_alive():
                mode = "source"
            else:
                if any(self.pid_path(name).exists() for name in SOURCE_COMPONENTS):
                    self.check_source_records()
                say("没有由 app.sh 管理的应用；数据库保持原状。")
                return
        if mode == "source":
            self.preflight_source_stop()
            for name in reversed(SOURCE_COMPONENTS):
                path = self.pid_path(name)
                stop_owned_process(read_json(path))
                path.unlink(missing_ok=True)
        else:
            self.check_active_context()
            self.compose(
                "stop",
                *(DOCKER_COMPONENTS[name] for name in reversed(SOURCE_COMPONENTS)),
            )
        record = self.mode_record() or {"mode": mode}
        ports = record.get("ports") or {}
        if ports and not allow_port_conflicts:
            deadline = time.monotonic() + max(0, port_timeout)
            while True:
                busy = [
                    f"{name}={ports[name]}"
                    for name in SOURCE_COMPONENTS
                    if name in ports and not port_available(ports[name])
                ]
                if not busy:
                    break
                if time.monotonic() >= deadline:
                    raise AppError(
                        "应用进程已停止，但端口仍有监听者："
                        + "、".join(busy)
                        + "；未结束归属不明的进程，请先检查。"
                    )
                time.sleep(0.1)
        if record:
            write_json(self.state / "last-mode.json", record)
        (self.state / "mode.json").unlink(missing_ok=True)
        say("应用已停止；数据库容器和数据卷保留。")

    def status(self) -> bool:
        config = self.load_config()
        mode = self.mode()
        if mode:
            self.check_active_context()
        say(f"数据库：{self.database_status()}（Compose 项目：{config.project}）")
        if not mode:
            if self.source_records_alive():
                say("应用状态文件缺失，但仍有记录中的进程；请运行 ./app.sh stop 检查。")
            elif any(self.pid_path(name).exists() for name in SOURCE_COMPONENTS):
                say("应用未运行，但存在待核实的进程记录。")
            else:
                say("应用：未由 app.sh 启动。")
            return False
        say(f"启动方式：{mode}")
        if mode == "source":
            command_exists("ss")
        record = self.mode_record() or {}
        ports = record.get("ports") or config.ports
        ready = True
        for name in SOURCE_COMPONENTS:
            if mode == "source":
                process_record = read_json(self.pid_path(name))
                running = process_matches(process_record)
            else:
                container = self.container_id(DOCKER_COMPONENTS[name])
                running = bool(
                    container
                    and self.inspect_container(container)["State"].get("Running")
                )
            owned = running and self.component_port_owned(name, mode, ports[name])
            healthy = owned and self.component_ready(name, mode, ports[name])
            ready &= healthy
            if healthy:
                state = "就绪"
            elif running and not owned:
                state = "进程运行中，但端口归属未确认"
            elif running:
                state = "运行中但未就绪"
            elif (
                mode == "source" and process_record and residual_members(process_record)
            ):
                state = "主进程已退出，存在残留进程"
            elif not port_available(ports[name]):
                state = "主进程未运行，但端口仍有监听者"
            else:
                state = "未运行"
            say(f"  {name}: {state}（端口 {ports[name]}）")
        app_url = self.source_env().get("APP_URL")
        if app_url:
            say(f"访问地址：{app_url}")
        return ready

    def show_logs(self, component: str, follow: bool) -> None:
        record = self.mode_record() or read_json(self.state / "last-mode.json") or {}
        mode = record.get("mode")
        if component == "db":
            self.compose(
                "logs", "--tail=100", *(["--follow"] if follow else []), "postgres"
            )
            return
        if component in MIGRATION_LOGS:
            path = self.logs / f"{component}.log"
            if not path.is_file():
                raise AppError("尚无该迁移步骤的日志。")
            command_exists("tail")
            subprocess.run(
                ["tail", "-n", "100", *(["-F"] if follow else []), str(path)]
            )
            return
        if not mode:
            raise AppError(
                "没有由 app.sh 管理的应用；数据库日志可用 ./app.sh logs db 查看。"
            )
        names = SOURCE_COMPONENTS if component == "all" else (component,)
        if mode == "docker":
            if record.get("project") != self.load_config().project:
                raise AppError(
                    "当前 Compose 项目与日志所属项目不同，请使用原来的环境配置。"
                )
            self.compose(
                "logs",
                "--tail=100",
                *(["--follow"] if follow else []),
                *(DOCKER_COMPONENTS[name] for name in names),
            )
            return
        paths = [self.logs / f"{name}.log" for name in names]
        paths = [path for path in paths if path.exists()]
        if not paths:
            raise AppError("尚无应用日志。")
        command_exists("tail")
        subprocess.run(
            [
                "tail",
                "-n",
                "100",
                *(["-F"] if follow else []),
                *(str(path) for path in paths),
            ]
        )


def supports_pidfd() -> bool:
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        return False
    try:
        fd = os.pidfd_open(os.getpid(), 0)
        os.close(fd)
        return True
    except OSError:
        return False


def ensure_pidfd_runtime() -> None:
    """Use a compatible system Python when the default build omits pidfd."""
    if supports_pidfd():
        return
    for candidate in (Path("/usr/bin/python3"), ROOT / ".venv/bin/python"):
        if not candidate.is_file():
            continue
        result = subprocess.run(
            [
                str(candidate),
                "-c",
                "import os,signal,sys; assert sys.version_info >= (3,12) and hasattr(os,'pidfd_open') and hasattr(signal,'pidfd_send_signal'); fd=os.pidfd_open(os.getpid(),0); os.close(fd)",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            os.execv(
                str(candidate),
                [str(candidate), str(Path(__file__).resolve()), *sys.argv[1:]],
            )
    raise AppError("安全回收进程需要支持 pidfd 的 Linux Python；未结束任何进程。")


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="./app.sh", description="SemaNexus 统一启动入口"
    )
    parser.add_argument(
        "--force", action="store_true", help="启动时释放当前用户占用的应用端口"
    )
    sub = parser.add_subparsers(dest="action")
    for action in ("start", "restart", "setup"):
        item = sub.add_parser(
            action,
            help={
                "start": "启动应用",
                "restart": "重启或切换模式",
                "setup": "安装源码依赖或构建 Docker 镜像",
            }[action],
        )
        item.add_argument(
            "mode",
            nargs="?",
            choices=("source", "docker"),
            help="启动模式，默认 source",
        )
        if action in {"start", "restart"}:
            item.add_argument(
                "--force",
                action="store_true",
                default=argparse.SUPPRESS,
                help="释放当前用户占用的应用端口",
            )
    sub.add_parser("init", help="创建 .env 模板，绝不覆盖已有配置")
    sub.add_parser("stop", help="停止应用并保留数据库")
    sub.add_parser("status", help="查看数据库、进程和就绪状态")
    logs = sub.add_parser("logs", help="查看应用或数据库日志")
    logs.add_argument(
        "component",
        nargs="?",
        default="all",
        choices=("all", *SOURCE_COMPONENTS, *MIGRATION_LOGS, "db"),
    )
    logs.add_argument("-f", "--follow", action="store_true", help="持续输出日志")
    args = parser.parse_args()
    action = args.action or "start"
    try:
        if args.force:
            if action not in {"start", "restart"}:
                raise AppError("--force 只能用于启动或重启。")
            ensure_pidfd_runtime()
        app = Application()
        target_mode = getattr(args, "mode", None) or app.mode() or "source"
        if (action in {"start", "restart"} and target_mode == "source") or (
            action in {"stop", "restart"}
            and (app.has_tagged_source_records() or app.has_source_orphans())
        ):
            ensure_pidfd_runtime()
        if action == "status":
            return 0 if app.status() else 1
        if action == "logs":
            app.show_logs(args.component, args.follow)
            return 0
        with app.locked():
            if action == "init":
                app.init_env()
            elif action == "setup":
                if (args.mode or "source") == "source":
                    app.ensure_source_dependencies(force=True)
                else:
                    app.compose("build", "semanexus-migrate", "frontend-migrate")
            elif action == "stop":
                app.stop()
            elif action == "restart":
                mode = args.mode or app.mode() or "source"
                app.stop(allow_port_conflicts=args.force)
                app.start(mode, force=args.force)
            else:
                app.start(getattr(args, "mode", None) or "source", force=args.force)
        return 0
    except AppError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"系统操作失败：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n操作已中断。", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
