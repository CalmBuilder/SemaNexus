"""
 @Time    : 2026/12/02 11:57
 @Author  : zhanglp8181
 @File    : test_app.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Safety and lifecycle checks for the local application entry point."""

from __future__ import annotations

import contextlib
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator

import pytest

from dev_tools import app


@pytest.fixture
def isolated_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> app.Application:
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setenv("APP_RUNTIME_DIR", str(tmp_path / "runtime"))
    monkeypatch.delenv("APP_ENV_FILE", raising=False)
    return app.Application()


def test_init_creates_private_configuration_without_overwriting(
    isolated_app: app.Application, tmp_path: Path
) -> None:
    (tmp_path / ".env.example").write_text("POSTGRES_PORT=55433\n", encoding="utf-8")
    isolated_app.init_env()
    path = tmp_path / ".env"
    assert path.read_text(encoding="utf-8") == "POSTGRES_PORT=55433\n"
    assert path.stat().st_mode & 0o777 == 0o600
    path.write_text("existing-user-config\n", encoding="utf-8")
    with pytest.raises(app.AppError, match="未覆盖"):
        isolated_app.init_env()
    assert path.read_text(encoding="utf-8") == "existing-user-config\n"


def test_runtime_rejects_a_directory_accessible_to_other_users(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = tmp_path / "public-runtime"
    runtime.mkdir(mode=0o755)
    runtime.chmod(0o755)
    monkeypatch.setenv("APP_RUNTIME_DIR", str(runtime))
    with pytest.raises(app.AppError, match="权限"):
        app.Application()


def test_compose_project_defaults_to_semanexus(
    isolated_app: app.Application, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("APP_COMPOSE_PROJECT", raising=False)
    assert isolated_app.compose_project() == "semanexus"


def test_compose_project_honors_record_and_explicit_override(
    isolated_app: app.Application, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("APP_COMPOSE_PROJECT", raising=False)
    app.write_json(isolated_app.state / "last-mode.json", {"project": "semanexus"})

    assert isolated_app.compose_project() == "semanexus"
    app.write_json(isolated_app.state / "last-mode.json", {"project": "custom-project"})
    assert isolated_app.compose_project() == "custom-project"
    monkeypatch.setenv("APP_COMPOSE_PROJECT", "isolated")
    assert isolated_app.compose_project() == "isolated"


def test_source_dependencies_follow_lockfile_changes(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("pyproject.toml", "uv.lock", ".python-version"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    frontend = tmp_path / "frontend"
    for name in ("package.json", "pnpm-lock.yaml"):
        path = frontend / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")
    for path in (
        tmp_path / ".venv/bin/python",
        frontend / "node_modules/.bin/next",
        frontend / "node_modules/.bin/prisma",
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    monkeypatch.setattr(app, "command_exists", lambda _name: None)
    calls: list[str] = []

    def run(command: list[str], **_kwargs: object) -> SimpleNamespace:
        if command[0] in {"uv", "pnpm"}:
            calls.append(command[0])
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(app.subprocess, "run", run)
    isolated_app.ensure_source_dependencies()
    assert calls == ["uv", "pnpm"]
    calls.clear()
    isolated_app.ensure_source_dependencies()
    assert calls == []

    (tmp_path / "uv.lock").write_text("updated", encoding="utf-8")
    isolated_app.ensure_source_dependencies()
    assert calls == ["uv"]
    calls.clear()
    (frontend / "pnpm-lock.yaml").write_text("updated", encoding="utf-8")
    isolated_app.ensure_source_dependencies()
    assert calls == ["pnpm"]
    calls.clear()
    (frontend / "node_modules/.bin/next").unlink()
    isolated_app.ensure_source_dependencies()
    assert calls == ["pnpm"]


def test_failed_dependency_install_is_retried(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("pyproject.toml", "uv.lock", ".python-version"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    for name in ("package.json", "pnpm-lock.yaml"):
        (frontend / name).write_text(name, encoding="utf-8")
    for path in (
        tmp_path / ".venv/bin/python",
        frontend / "node_modules/.bin/next",
        frontend / "node_modules/.bin/prisma",
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    monkeypatch.setattr(app, "command_exists", lambda _name: None)
    calls: list[str] = []
    fail_frontend = False

    def run(command: list[str], **_kwargs: object) -> SimpleNamespace:
        if command[0] in {"uv", "pnpm"}:
            calls.append(command[0])
        return SimpleNamespace(returncode=int(command[0] == "pnpm" and fail_frontend))

    monkeypatch.setattr(app.subprocess, "run", run)
    isolated_app.ensure_source_dependencies()
    calls.clear()
    fail_frontend = True
    with pytest.raises(app.AppError, match="前端依赖安装失败"):
        isolated_app.ensure_source_dependencies(force=True)
    assert calls == ["uv", "pnpm"]
    calls.clear()
    fail_frontend = False
    isolated_app.ensure_source_dependencies()
    assert calls == ["pnpm"]


def test_port_check_rejects_an_existing_listener() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        assert not app.port_available(listener.getsockname()[1])


@pytest.fixture
def listener_processes() -> Iterator[list[subprocess.Popen[str]]]:
    processes: list[subprocess.Popen[str]] = []
    yield processes
    for proc in processes:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)


def start_listener(
    processes: list[subprocess.Popen[str]],
    *,
    name: str = "test-listener",
    ignore_term: bool = False,
) -> tuple[subprocess.Popen[str], int]:
    code = """
import ctypes, signal, socket, sys, time
ctypes.CDLL(None).prctl(15, sys.argv[1].encode(), 0, 0, 0)
if sys.argv[2] == '1':
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
sock = socket.socket()
sock.bind(('127.0.0.1', 0))
sock.listen()
print(sock.getsockname()[1], flush=True)
while True:
    time.sleep(1)
"""
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", code, name, "1" if ignore_term else "0"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    processes.append(proc)
    assert proc.stdout is not None
    return proc, int(proc.stdout.readline().strip())


def test_force_releases_listener_but_leaves_unrelated_process(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    listener, port = start_listener(listener_processes)
    unrelated = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    listener_processes.append(unrelated)
    app.release_ports({"backend": port}, grace_timeout=2)
    listener.wait(timeout=5)
    assert app.port_available(port)
    assert unrelated.poll() is None


def test_readiness_does_not_contact_an_unowned_listener(
    isolated_app: app.Application,
    listener_processes: list[subprocess.Popen[str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    foreign, port = start_listener(listener_processes)
    leader = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    listener_processes.append(leader)
    info = app.proc_info(leader.pid)
    assert info is not None
    app.write_json(
        isolated_app.pid_path("backend"),
        {"pid": leader.pid, "start": info["start"], "boot_id": app.boot_id()},
    )

    def must_not_request(*_args: object) -> bool:
        raise AssertionError(
            "a foreign listener must not receive the readiness request"
        )

    monkeypatch.setattr(app, "http_ready", must_not_request)
    assert not isolated_app.component_ready("backend", "source", port)
    assert foreign.poll() is None and leader.poll() is None


def test_docker_readiness_requires_matching_running_container_and_port(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = app.Configuration(
        project="test-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={},
        ports={"postgres": 1, "ingestion": 2, "backend": 3, "frontend": 4},
    )
    info = {
        "Config": {
            "Labels": {
                "com.docker.compose.project": "test-project",
                "com.docker.compose.service": app.DOCKER_COMPONENTS["backend"],
            }
        },
        "State": {"Running": True},
        "NetworkSettings": {"Ports": {"3001/tcp": [{"HostPort": "3"}]}},
    }
    probes: list[int] = []
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)
    monkeypatch.setattr(isolated_app, "container_id", lambda _service: "container")
    monkeypatch.setattr(isolated_app, "inspect_container", lambda _container: info)
    monkeypatch.setattr(app, "http_ready", lambda port, _path: not probes.append(port))
    assert isolated_app.component_ready("backend", "docker", 3)
    assert probes == [3]

    info["Config"]["Labels"]["com.docker.compose.project"] = "other-project"
    assert not isolated_app.component_ready("backend", "docker", 3)
    assert probes == [3]
    info["Config"]["Labels"]["com.docker.compose.project"] = "test-project"
    info["NetworkSettings"]["Ports"] = None
    assert not isolated_app.component_ready("backend", "docker", 3)
    assert probes == [3]


def test_start_never_reports_success_for_unverified_port_ownership(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = app.Configuration(
        project="test-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={},
        ports={"postgres": 1, "ingestion": 2, "backend": 3, "frontend": 4},
    )
    app.write_json(
        isolated_app.state / "mode.json", {"mode": "source", "project": "test-project"}
    )
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)
    monkeypatch.setattr(isolated_app, "managed_active", lambda _mode: True)
    monkeypatch.setattr(isolated_app, "component_ready", lambda *_args: False)
    with pytest.raises(app.AppError, match="部分运行"):
        isolated_app.start("source")


def test_source_ownership_rejects_a_shared_port_with_another_session(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    code = """
import socket, sys, time
sock = socket.socket()
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
sock.bind(('127.0.0.1', int(sys.argv[1])))
sock.listen()
print(sock.getsockname()[1], flush=True)
time.sleep(60)
"""

    def spawn(port: int) -> tuple[subprocess.Popen[str], int]:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-c", code, str(port)],
            stdout=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        listener_processes.append(proc)
        assert proc.stdout is not None
        return proc, int(proc.stdout.readline().strip())

    owner, port = spawn(0)
    foreign, _ = spawn(port)
    info = app.proc_info(owner.pid)
    assert info is not None
    record = {"pid": owner.pid, "start": info["start"], "boot_id": app.boot_id()}
    assert not app.source_port_owned(port, record)
    foreign.terminate()
    foreign.wait(timeout=5)
    assert app.source_port_owned(port, record)


def test_force_escalates_only_if_original_listener_ignores_term(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    listener, port = start_listener(listener_processes, ignore_term=True)
    app.release_ports({"backend": port}, grace_timeout=0.2)
    assert listener.wait(timeout=5) == -signal.SIGKILL
    assert app.port_available(port)


def test_force_refuses_protected_database_before_killing_any_listener(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    ordinary, ordinary_port = start_listener(listener_processes)
    database, database_port = start_listener(listener_processes, name="postgres")
    with pytest.raises(app.AppError, match="受保护"):
        app.release_ports({"frontend": ordinary_port, "backend": database_port})
    assert ordinary.poll() is None
    assert database.poll() is None


def test_force_refuses_unrelated_next_parent_without_killing_listener(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    listener, port = start_listener(listener_processes)
    unrelated = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    listener_processes.append(unrelated)
    with pytest.raises(app.AppError, match="未占用本次应用端口"):
        app.release_ports({"frontend": port}, frontend_pid=unrelated.pid)
    assert listener.poll() is None
    assert unrelated.poll() is None


def test_force_stops_next_parent_and_its_listening_child(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    child_code = (
        "import socket,time; "
        "s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(); "
        "print(s.getsockname()[1],flush=True); time.sleep(60)"
    )
    parent_code = (
        "import subprocess,sys,time; "
        "p=subprocess.Popen([sys.executable,'-u','-c',sys.argv[1]],stdout=subprocess.PIPE,text=True); "
        "print(p.stdout.readline().strip(),flush=True); time.sleep(60)"
    )
    parent = subprocess.Popen(
        [sys.executable, "-u", "-c", parent_code, child_code],
        stdout=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    listener_processes.append(parent)
    assert parent.stdout is not None
    port = int(parent.stdout.readline().strip())
    try:
        app.release_ports({"frontend": port}, frontend_pid=parent.pid, grace_timeout=2)
        parent.wait(timeout=5)
        assert app.port_available(port)
    finally:
        if not app.port_available(port):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(parent.pid, signal.SIGKILL)


def test_force_refuses_an_unknown_listener_before_stopping_any_process(
    listener_processes: list[subprocess.Popen[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    ordinary, ordinary_port = start_listener(listener_processes)
    unknown, unknown_port = start_listener(listener_processes)
    real_lookup = app.listener_pids

    def lookup(port: int) -> set[int]:
        if port == unknown_port:
            raise app.AppError("无法确认占用者")
        return real_lookup(port)

    monkeypatch.setattr(app, "listener_pids", lookup)
    with pytest.raises(app.AppError, match="无法确认"):
        app.release_ports({"frontend": ordinary_port, "backend": unknown_port})
    assert ordinary.poll() is None
    assert unknown.poll() is None


def test_force_refuses_listener_owned_by_another_user(
    listener_processes: list[subprocess.Popen[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    listener, port = start_listener(listener_processes)
    real_info = app.proc_info

    def foreign_owner(pid: int) -> dict[str, int | str] | None:
        info = real_info(pid)
        if pid == listener.pid and info:
            return {**info, "uid": os.getuid() + 1}
        return info

    monkeypatch.setattr(app, "proc_info", foreign_owner)
    with pytest.raises(app.AppError, match="当前用户"):
        app.release_ports({"backend": port})
    assert listener.poll() is None


def test_force_refuses_listener_in_another_mount_namespace(
    listener_processes: list[subprocess.Popen[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    listener, port = start_listener(listener_processes)
    monkeypatch.setattr(app, "same_mount_namespace", lambda _pid: False)
    with pytest.raises(app.AppError, match="运行环境无法确认"):
        app.release_ports({"backend": port})
    assert listener.poll() is None


def test_force_refuses_if_pid_identity_changes_before_signal(
    listener_processes: list[subprocess.Popen[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    listener, port = start_listener(listener_processes)
    real_info = app.proc_info
    checks = 0

    def changed_identity(pid: int) -> dict[str, int | str] | None:
        nonlocal checks
        info = real_info(pid)
        if pid == listener.pid and info:
            checks += 1
            if checks > 1:
                return {**info, "start": int(info["start"]) + 1}
        return info

    monkeypatch.setattr(app, "proc_info", changed_identity)
    with pytest.raises(app.AppError, match="身份已变化"):
        app.release_ports({"backend": port})
    assert listener.poll() is None


def test_force_releases_shared_socket_from_reloader_and_child(
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    parent_code = """
import socket, subprocess, sys, time
sock = socket.socket()
sock.bind(('127.0.0.1', 0))
sock.listen()
subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], pass_fds=(sock.fileno(),))
print(sock.getsockname()[1], flush=True)
time.sleep(60)
"""
    parent = subprocess.Popen(
        [sys.executable, "-u", "-c", parent_code],
        stdout=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    listener_processes.append(parent)
    assert parent.stdout is not None
    port = int(parent.stdout.readline().strip())
    try:
        owners = app.listener_pids(port)
        assert parent.pid in owners and len(owners) >= 2
        app.release_ports({"backend": port}, grace_timeout=2)
        parent.wait(timeout=5)
        assert app.port_available(port)
    finally:
        if not app.port_available(port):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(parent.pid, signal.SIGKILL)


@pytest.mark.parametrize("command", ["dev", "start"])
def test_next_server_detection_is_scoped_to_the_same_checkout(
    tmp_path: Path, command: str
) -> None:
    frontend = tmp_path / "frontend"
    argv = [
        "node",
        str(frontend / "node_modules/next/dist/bin/next"),
        command,
        "-p",
        "3000",
    ]
    assert app.is_next_server_process(argv, frontend, frontend)
    assert app.is_next_server_process(["next-server (v16.4.6)"], frontend, frontend)
    assert not app.is_next_server_process(argv, tmp_path / "another-frontend", frontend)
    assert not app.is_next_server_process(
        ["node", argv[1], "build"], frontend, frontend
    )


def test_source_start_builds_before_launching_regular_services(
    isolated_app: app.Application, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[tuple[str, list[str], dict[str, str]]] = []
    ports = {"ingestion": 3002, "backend": 3001, "frontend": 3000}
    monkeypatch.setattr(isolated_app, "ensure_source_dependencies", lambda: None)
    monkeypatch.setattr(isolated_app, "migrate_source", lambda: None)
    monkeypatch.setattr(
        isolated_app,
        "source_env",
        lambda: {"NEXT_OUTPUT": "standalone", "NODE_ENV": "development"},
    )
    monkeypatch.setattr(
        isolated_app, "load_config", lambda: SimpleNamespace(ports=ports)
    )
    monkeypatch.setattr(
        isolated_app,
        "run_logged",
        lambda name, command, cwd, env: events.append((name, command, env.copy())),
    )
    monkeypatch.setattr(
        isolated_app,
        "launch_source",
        lambda name, command, cwd, env: events.append((name, command, env.copy())),
    )
    monkeypatch.setattr(isolated_app, "wait_ready", lambda name, source: None)

    started: list[str] = []
    isolated_app.start_source(started)

    assert [name for name, _, _ in events] == [
        "frontend-build",
        "ingestion",
        "backend",
        "frontend",
    ]
    assert events[0][1][-1] == "build"
    assert events[0][2]["NEXT_OUTPUT"] == ""
    assert events[0][2]["NODE_ENV"] == "production"
    assert events[3][2]["NODE_ENV"] == "production"
    assert events[1][2]["NODE_ENV"] == "development"
    assert "--reload" not in events[1][1] and "--reload" not in events[2][1]
    assert "start" in events[3][1] and "dev" not in events[3][1]
    assert started == ["ingestion", "backend", "frontend"]


def test_source_build_failure_does_not_launch_services(
    isolated_app: app.Application, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(isolated_app, "ensure_source_dependencies", lambda: None)
    monkeypatch.setattr(isolated_app, "migrate_source", lambda: None)
    monkeypatch.setattr(isolated_app, "source_env", lambda: {})
    monkeypatch.setattr(
        isolated_app,
        "load_config",
        lambda: SimpleNamespace(
            ports={"ingestion": 3002, "backend": 3001, "frontend": 3000}
        ),
    )

    def fail_build(*args: object) -> None:
        raise app.AppError("模拟构建失败")

    monkeypatch.setattr(isolated_app, "run_logged", fail_build)
    started: list[str] = []
    with pytest.raises(app.AppError, match="模拟构建失败"):
        isolated_app.start_source(started)
    assert not started


def test_concurrent_lifecycle_operations_are_rejected(
    isolated_app: app.Application,
) -> None:
    other = app.Application()
    with isolated_app.locked(), pytest.raises(app.AppError, match="正在进行"):
        with other.locked():
            pytest.fail("concurrent operations must not enter the critical section")


def test_stop_terminates_only_the_recorded_session() -> None:
    owned = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    unrelated = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    try:
        info = app.proc_info(owned.pid)
        assert info is not None
        record = {"pid": owned.pid, "start": info["start"], "boot_id": app.boot_id()}
        assert app.process_matches(record)
        app.stop_owned_process(record, timeout=3)
        owned.wait(timeout=5)
        assert unrelated.poll() is None
    finally:
        for proc in (owned, unrelated):
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)


def test_stale_pid_record_cannot_signal_a_different_process(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True
    )
    sent: list[tuple[int, int]] = []
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append((pid, sig)))
    try:
        info = app.proc_info(proc.pid)
        assert info is not None
        record = {
            "pid": proc.pid,
            "start": int(info["start"]) - 1,
            "boot_id": app.boot_id(),
        }
        with pytest.raises(app.AppError, match="缺少可信的启动标记"):
            app.stop_owned_process(record)
        assert not sent
        assert proc.poll() is None
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_healthy_existing_database_is_reused_without_compose_up(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = app.Configuration(
        project="owned-test-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={
            "services": {
                "postgres": {
                    "environment": {"POSTGRES_USER": "test", "POSTGRES_DB": "testdb"}
                }
            }
        },
        ports={"postgres": 55433},
    )
    container = {
        "Config": {
            "Labels": {
                "com.docker.compose.project": "owned-test-project",
                "com.docker.compose.service": "postgres",
            },
            "Env": ["POSTGRES_USER=test", "POSTGRES_DB=testdb"],
        },
        "State": {
            "Running": True,
            "Status": "running",
            "Health": {"Status": "healthy"},
        },
        "NetworkSettings": {"Ports": {"5432/tcp": [{"HostPort": "55433"}]}},
    }
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)
    monkeypatch.setattr(isolated_app, "container_id", lambda _service: "test-container")
    monkeypatch.setattr(isolated_app, "inspect_container", lambda _container: container)

    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("an existing healthy database must never be recreated")

    monkeypatch.setattr(isolated_app, "compose", forbidden)
    isolated_app.ensure_database()

    container["NetworkSettings"]["Ports"]["5432/tcp"][0]["HostPort"] = "5433"
    with pytest.raises(app.AppError, match="端口与配置不一致"):
        isolated_app.ensure_database()


def test_docker_stop_refuses_a_different_compose_project(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.write_json(
        isolated_app.state / "mode.json",
        {"mode": "docker", "project": "original-project"},
    )
    config = app.Configuration(
        project="different-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={},
        ports={},
    )
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)

    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a different Compose project must never be stopped")

    monkeypatch.setattr(isolated_app, "compose", forbidden)
    with pytest.raises(app.AppError, match="Compose 项目"):
        isolated_app.stop()


def test_other_checkout_containers_are_not_adopted_or_replaced(
    isolated_app: app.Application, monkeypatch: pytest.MonkeyPatch
) -> None:
    container = {
        "Config": {
            "Labels": {"com.docker.compose.project.working_dir": "/another/checkout"}
        },
        "State": {"Running": True},
    }
    monkeypatch.setattr(
        isolated_app,
        "container_id",
        lambda service: "other" if service == "semanexus" else "",
    )
    monkeypatch.setattr(isolated_app, "inspect_container", lambda _container: container)
    with pytest.raises(app.AppError, match="未由当前 app.sh 管理"):
        isolated_app.check_unmanaged_containers("source")

    container["State"]["Running"] = False
    isolated_app.check_unmanaged_containers("source")
    with pytest.raises(app.AppError, match="其他工作目录"):
        isolated_app.check_unmanaged_containers("docker")


def test_force_stops_only_same_checkout_application_containers(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = app.Configuration(
        project="test-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={},
        ports={},
    )
    container = {
        "Config": {
            "Labels": {
                "com.docker.compose.project": "test-project",
                "com.docker.compose.project.working_dir": str(isolated_app.root),
            }
        },
        "State": {"Running": True},
    }
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)
    monkeypatch.setattr(
        isolated_app,
        "container_id",
        lambda service: "app-container" if service == "semanexus" else "",
    )
    monkeypatch.setattr(isolated_app, "inspect_container", lambda _container: container)
    commands: list[tuple[str, ...]] = []
    monkeypatch.setattr(isolated_app, "compose", lambda *args: commands.append(args))
    isolated_app.check_unmanaged_containers("docker", force=True)
    assert commands == [("stop", "semanexus")]

    container["Config"]["Labels"]["com.docker.compose.project.working_dir"] = (
        "/another/checkout"
    )
    commands.clear()
    with pytest.raises(app.AppError, match="未由当前 app.sh 管理"):
        isolated_app.check_unmanaged_containers("docker", force=True)
    assert not commands


def test_failed_source_start_stops_only_processes_started_in_that_attempt(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = app.Configuration(
        project="test-project",
        files=[],
        env_file=tmp_path / ".env",
        compose_env={},
        model={},
        ports={"postgres": 1, "ingestion": 2, "backend": 3, "frontend": 4},
    )
    monkeypatch.setattr(isolated_app, "load_config", lambda: config)
    monkeypatch.setattr(
        isolated_app, "check_unmanaged_containers", lambda _mode, force=False: None
    )
    monkeypatch.setattr(isolated_app, "check_ports", lambda: None)
    monkeypatch.setattr(isolated_app, "ensure_source_dependencies", lambda: None)
    monkeypatch.setattr(isolated_app, "ensure_database", lambda: None)
    launched: list[int] = []

    def fail_after_launch(started: list[str]) -> None:
        isolated_app.launch_source(
            "backend",
            [sys.executable, "-c", "import time; time.sleep(60)"],
            tmp_path,
            dict(os.environ),
        )
        started.append("backend")
        record = app.read_json(isolated_app.pid_path("backend"))
        assert record is not None
        launched.append(record["pid"])
        raise app.AppError("simulated startup failure")

    monkeypatch.setattr(isolated_app, "start_source", fail_after_launch)
    with pytest.raises(app.AppError, match="simulated startup failure"):
        isolated_app.start("source")
    assert not isolated_app.pid_path("backend").exists()
    info = app.proc_info(launched[0])
    assert info is None or info["state"] == "Z"


def test_failed_pid_record_write_stops_the_new_child(
    isolated_app: app.Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launched: list[subprocess.Popen[bytes]] = []
    real_popen = subprocess.Popen

    def capture(*args: object, **kwargs: object) -> subprocess.Popen[bytes]:
        proc = real_popen(*args, **kwargs)
        launched.append(proc)
        return proc

    def fail_write(*_args: object, **_kwargs: object) -> None:
        raise OSError("simulated record failure")

    monkeypatch.setattr(app.subprocess, "Popen", capture)
    monkeypatch.setattr(app, "write_json", fail_write)
    try:
        with pytest.raises(OSError, match="record failure"):
            isolated_app.launch_source(
                "backend",
                [sys.executable, "-c", "import time; time.sleep(60)"],
                tmp_path,
                dict(os.environ),
            )
        assert launched[0].wait(timeout=5) is not None
    finally:
        if launched and launched[0].poll() is None:
            launched[0].kill()
            launched[0].wait(timeout=5)


def test_stop_recovers_recorded_source_process_after_mode_file_is_lost(
    isolated_app: app.Application, tmp_path: Path
) -> None:
    isolated_app.launch_source(
        "backend",
        [sys.executable, "-c", "import time; time.sleep(60)"],
        tmp_path,
        dict(os.environ),
    )
    record = app.read_json(isolated_app.pid_path("backend"))
    assert record is not None and app.process_matches(record)
    isolated_app.stop()
    assert not app.process_matches(record)
    assert not isolated_app.pid_path("backend").exists()


def test_stop_reports_unowned_port_without_killing_its_listener(
    isolated_app: app.Application,
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    listener, port = start_listener(listener_processes)
    mode_path = isolated_app.state / "mode.json"
    app.write_json(mode_path, {"mode": "source", "ports": {"backend": port}})

    with pytest.raises(app.AppError, match="端口仍有监听者"):
        isolated_app.stop(port_timeout=0)
    assert listener.poll() is None
    assert mode_path.exists()

    # An explicit forced restart performs its own checked port release later;
    # allowing the conflict here must not itself send any signal.
    isolated_app.stop(allow_port_conflicts=True, port_timeout=0)
    assert listener.poll() is None
    assert not mode_path.exists()


def spawn_backend_with_child(
    isolated_app: app.Application,
    tmp_path: Path,
    child_code: str,
    *,
    detached: bool = False,
) -> tuple[dict[str, object], int, int]:
    parent_code = """
import subprocess, sys, time
p = subprocess.Popen([sys.executable, '-u', '-c', sys.argv[1]], stdout=subprocess.PIPE, text=True, start_new_session=(sys.argv[2] == '1'))
print(p.pid, p.stdout.readline().strip(), flush=True)
time.sleep(60)
"""
    isolated_app.launch_source(
        "backend",
        [sys.executable, "-u", "-c", parent_code, child_code, "1" if detached else "0"],
        tmp_path,
        dict(os.environ),
    )
    record = app.read_json(isolated_app.pid_path("backend"))
    assert record is not None
    log = isolated_app.logs / "backend.log"
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        lines = log.read_text(encoding="utf-8").splitlines()
        if lines:
            child, port = (int(value) for value in lines[0].split())
            return record, child, port
        time.sleep(0.05)
    raise AssertionError("child process did not start")


def terminate_test_pid(pid: int, expected_start: int) -> None:
    info = app.proc_info(pid)
    if not info or info["start"] != expected_start:
        return
    with contextlib.suppress(ProcessLookupError):
        fd = os.pidfd_open(pid, 0)
        try:
            if (current := app.proc_info(pid)) and current["start"] == expected_start:
                signal.pidfd_send_signal(fd, signal.SIGKILL)
        finally:
            os.close(fd)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(pid, 0)


@pytest.mark.parametrize("has_mode", [True, False])
@pytest.mark.parametrize("detached", [True, False])
def test_orphan_can_serve_then_verified_cleanup_closes_port(
    isolated_app: app.Application, tmp_path: Path, has_mode: bool, detached: bool
) -> None:
    child_code = """
from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'old-instance')
    def log_message(self, *args):
        pass
server = HTTPServer(('127.0.0.1', 0), Handler)
print(server.server_port, flush=True)
server.serve_forever()
"""
    record, child, port = spawn_backend_with_child(
        isolated_app, tmp_path, child_code, detached=detached
    )
    leader = int(record["pid"])
    child_info = app.proc_info(child)
    assert child_info is not None
    child_start = int(child_info["start"])
    try:
        terminate_test_pid(leader, int(record["start"]))
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            info = app.proc_info(child)
            if info and info["ppid"] != leader:
                break
            time.sleep(0.05)
        assert info and info["ppid"] != leader
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as response:
            assert response.read() == b"old-instance"
        if has_mode:
            app.write_json(isolated_app.state / "mode.json", {"mode": "source"})
        isolated_app.stop()
        assert app.port_available(port)
        assert not isolated_app.pid_path("backend").exists()
    finally:
        terminate_test_pid(child, child_start)
        terminate_test_pid(leader, int(record["start"]))


def test_unmarked_orphan_is_not_killed_or_allowed_to_stop_other_components(
    isolated_app: app.Application, tmp_path: Path
) -> None:
    child_code = """
import socket, time
s = socket.socket()
s.bind(('127.0.0.1', 0))
s.listen()
print(s.getsockname()[1], flush=True)
time.sleep(60)
"""
    record, child, port = spawn_backend_with_child(isolated_app, tmp_path, child_code)
    leader = int(record["pid"])
    child_info = app.proc_info(child)
    assert child_info is not None
    child_start = int(child_info["start"])
    isolated_app.launch_source(
        "frontend",
        [sys.executable, "-c", "import time; time.sleep(60)"],
        tmp_path,
        dict(os.environ),
    )
    frontend = app.read_json(isolated_app.pid_path("frontend"))
    assert frontend is not None
    try:
        terminate_test_pid(leader, int(record["start"]))
        record.pop("instance")
        app.write_json(isolated_app.pid_path("backend"), record)
        app.write_json(isolated_app.state / "mode.json", {"mode": "source"})
        with pytest.raises(app.AppError, match="缺少可信的启动标记"):
            isolated_app.stop()
        assert not app.port_available(port)
        assert app.process_matches(frontend)
    finally:
        terminate_test_pid(child, child_start)
        terminate_test_pid(leader, int(record["start"]))
        app.stop_owned_process(frontend, timeout=1)


@pytest.mark.parametrize("seen_as_tagged", [True, False])
def test_orphan_scan_tolerates_member_exiting_during_identity_check(
    monkeypatch: pytest.MonkeyPatch, seen_as_tagged: bool
) -> None:
    record = {"pid": 912345, "start": 1, "boot_id": app.boot_id(), "instance": "a" * 48}
    member = {
        "pid": 912346,
        "start": 2,
        "uid": os.getuid(),
        "pgid": 912345,
        "session": 912345,
        "state": "S",
    }
    monkeypatch.setattr(app, "group_members", lambda _pid: [member])
    monkeypatch.setattr(
        app, "tagged_members", lambda _record: [member] if seen_as_tagged else []
    )
    monkeypatch.setattr(app, "process_has_instance", lambda _pid, _instance: False)
    monkeypatch.setattr(app, "proc_info", lambda _pid: None)
    assert app.verified_orphan_members(record) == []


def test_orphan_scan_rejects_live_member_without_instance_marker(
    monkeypatch: pytest.MonkeyPatch,
    listener_processes: list[subprocess.Popen[str]],
) -> None:
    listener, _port = start_listener(listener_processes)
    info = app.proc_info(listener.pid)
    assert info is not None
    member = {"pid": listener.pid, **info}
    record = {
        "pid": listener.pid,
        "start": 1,
        "boot_id": app.boot_id(),
        "instance": "a" * 48,
    }
    monkeypatch.setattr(app, "group_members", lambda _pid: [member])
    monkeypatch.setattr(app, "tagged_members", lambda _record: [])
    with pytest.raises(app.AppError, match="归属无法确认"):
        app.verified_orphan_members(record)
    assert listener.poll() is None


def test_normal_stop_also_cleans_tagged_child_in_a_new_session(
    isolated_app: app.Application, tmp_path: Path
) -> None:
    child_code = """
import socket, time
s = socket.socket()
s.bind(('127.0.0.1', 0))
s.listen()
print(s.getsockname()[1], flush=True)
time.sleep(60)
"""
    record, child, port = spawn_backend_with_child(
        isolated_app, tmp_path, child_code, detached=True
    )
    child_info = app.proc_info(child)
    assert child_info is not None
    try:
        app.stop_owned_process(record, timeout=2)
        assert app.port_available(port)
    finally:
        terminate_test_pid(child, int(child_info["start"]))
        terminate_test_pid(int(record["pid"]), int(record["start"]))


def test_zombie_does_not_listen_or_need_a_kill_signal(
    isolated_app: app.Application, tmp_path: Path
) -> None:
    child_code = """
import socket
s = socket.socket()
s.bind(('127.0.0.1', 0))
s.listen()
print(s.getsockname()[1], flush=True)
"""
    record, child, port = spawn_backend_with_child(isolated_app, tmp_path, child_code)
    leader = int(record["pid"])
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            info = app.proc_info(child)
            if info and info["state"] == "Z":
                break
            time.sleep(0.05)
        assert info and info["state"] == "Z"
        assert app.port_available(port)
        assert child not in {item["pid"] for item in app.group_members(leader)}
    finally:
        terminate_test_pid(leader, int(record["start"]))
