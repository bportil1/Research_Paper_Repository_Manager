"""Guard the optional Research Search process boundary, not its provider traffic."""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from typing import Callable

SEARCH_HOST = "127.0.0.1"
SEARCH_PORT = 8770
SEARCH_URL = f"http://{SEARCH_HOST}:{SEARCH_PORT}/research-search"
HOST_BINDER_KEY = "pah.research_policy.bind_child"
_BINDING = ("PAH_EXTERNAL_POLICY_FILE", "PAH_EXTERNAL_POLICY_REVISION", "PAH_EXTERNAL_POLICY_ALLOW")
_LAUNCH_LOCK = threading.Lock()


class ResearchLaunchError(RuntimeError):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


def _authorized_environment(host_binder: Callable[[], dict[str, str]] | None = None) -> tuple[dict[str, str], str | None]:
    # Optional for the local library. An unavailable contract must never turn
    # into an external permission or prevent the local-only UI from importing.
    try:
        from pah_shared.runtime_policy import (
            ExternalPolicyError, RUNTIME_POLICY_CONTRACT_VERSION, require_external,
        )
        if RUNTIME_POLICY_CONTRACT_VERSION != 1:
            raise ImportError("Unsupported runtime policy contract")
    except ImportError as exc:
        raise ResearchLaunchError(
            "Research Search requires PAH_Shared 0.4.1 (runtime policy contract 1) in this Python environment.", 503
        ) from exc
    try:
        if host_binder is not None:
            # Legacy PAH hosts this WSGI app in-process. Its server-side binder
            # checks the canonical policy and supplies a child-only environment.
            # Never accept this callable or permission from request JSON/headers.
            env = host_binder()
            if not all(env.get(key) for key in _BINDING) or env[_BINDING[2]] != "1":
                raise PermissionError("Hosted Research Search has no permitted canonical binding.")
            return env.copy(), env[_BINDING[1]]
        decision = require_external("research_service", standalone_allow_external=(
            os.environ.get("REFERENCE_MANAGER_ALLOW_EXTERNAL") == "1"))
        return os.environ.copy(), decision["revision"]
    except (ExternalPolicyError, PermissionError) as exc:
        raise ResearchLaunchError(f"External communication policy: {exc}", 403) from exc


def _binding_identity(env: dict[str, str], current_revision: str | None) -> tuple:
    # A different revision, host, managed instance, or inherited offline
    # restriction must not silently reuse a previous launch.
    return (current_revision, *(env.get(key) for key in (*_BINDING, "PAH_HOST_INSTANCE_ID",
        "PAH_MODULE_INSTANCE_ID", "PAH_LOCAL_ONLY", "PIP_NO_INDEX", "GIT_ALLOW_PROTOCOL",
        "REFERENCE_MANAGER_ALLOW_EXTERNAL")))


def _port_open() -> bool:
    try:
        with socket.create_connection((SEARCH_HOST, SEARCH_PORT), timeout=0.2):
            return True
    except OSError:
        return False


class ResearchSearchLauncher:
    """Track only children launched by this owner; do not adopt arbitrary listeners."""

    def __init__(self, module_root: Path):
        self.module_root = module_root
        self._child = None
        self._identity = None

    def launch(self, host_binder: Callable[[], dict[str, str]] | None = None) -> dict:
        with _LAUNCH_LOCK:
            # Denial precedes even the loopback probe or filesystem inspection.
            env, revision = _authorized_environment(host_binder)
            identity = _binding_identity(env, revision)
            already_running = self._child is not None and self._child.poll() is None
            if already_running:
                if identity != self._identity:
                    raise ResearchLaunchError(
                        "Research Search was launched with a different policy binding. Stop the companion before relaunching.", 409)
            else:
                if _port_open():
                    raise ResearchLaunchError(
                        "Port 8770 is already occupied by an unverified Research Search service. Stop it before launching here.", 409)
                run_file = self.module_root / "run.py"
                if not run_file.is_file():
                    raise ResearchLaunchError(
                        "Research Search companion is not installed. A separately supplied modules/paper_searcher/run.py is required.", 404)
                # Recheck immediately before spawning; a prior decision is not
                # a permission token. Use only the freshly authorized environment.
                env, revision = _authorized_environment(host_binder)
                self._identity = _binding_identity(env, revision)
                try:
                    self._child = subprocess.Popen(
                        [sys.executable, str(run_file)], cwd=str(self.module_root), env=env,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                    )
                except OSError as exc:
                    raise ResearchLaunchError("Research Search could not start; inspect the local companion installation.", 500) from exc

            for _ in range(30):
                if self._child.poll() is not None:
                    raise ResearchLaunchError("Research Search exited before becoming reachable.", 502)
                if _port_open():
                    # Revoke URL handoff if policy changed during startup/reuse.
                    current, current_revision = _authorized_environment(host_binder)
                    if _binding_identity(current, current_revision) != self._identity:
                        raise ResearchLaunchError(
                            "External policy changed during Research Search launch. Stop the companion before relaunching.", 409)
                    return {"ok": True, "url": SEARCH_URL, "already_running": already_running,
                            "owner_enforcement_verified": False}
                time.sleep(0.1)
            raise ResearchLaunchError(
                "Research Search did not become reachable on local port 8770. Inspect the local companion startup.", 504)
