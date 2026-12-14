"""Owner launch boundary: no provider calls or real external processes."""
import builtins
import json
import os
from unittest.mock import Mock, patch
import subprocess

_REAL_POPEN = subprocess.Popen

import pytest

from reference_manager.services import research_launch as launch


@pytest.fixture
def clean_env(monkeypatch):
    for key in (*launch._BINDING, "PAH_HOST_INSTANCE_ID", "PAH_MODULE_INSTANCE_ID",
                "PAH_LOCAL_ONLY", "PIP_NO_INDEX", "GIT_ALLOW_PROTOCOL", "REFERENCE_MANAGER_ALLOW_EXTERNAL"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def shared(clean_env):
    contract = pytest.importorskip("pah_shared.runtime_policy")
    if contract.RUNTIME_POLICY_CONTRACT_VERSION != 1:
        pytest.skip("Shared runtime contract 1 required")
    return contract


@pytest.fixture
def launcher(tmp_path, monkeypatch):
    (tmp_path / "run.py").write_text("# Test fixture, not executed\n")
    child = Mock()
    child.poll.return_value = None
    spawn = Mock(return_value=child)
    port = Mock(side_effect=[False, True])
    monkeypatch.setattr(launch.subprocess, "Popen", spawn)
    monkeypatch.setattr(launch, "_port_open", port)
    return launch.ResearchSearchLauncher(tmp_path), spawn, port, child


def write_policy(path, allowed=True, revision="a" * 32):
    path.write_text(json.dumps({"schema": "pah-external-policy@1", "allow_external": allowed,
                                "revision": revision}))


@pytest.fixture
def managed(shared, tmp_path, monkeypatch):
    path = tmp_path / ".pah" / "external_communication.json"
    path.parent.mkdir()
    write_policy(path)
    monkeypatch.setenv("PAH_EXTERNAL_POLICY_FILE", str(path))
    monkeypatch.setenv("PAH_EXTERNAL_POLICY_REVISION", "a" * 32)
    monkeypatch.setenv("PAH_EXTERNAL_POLICY_ALLOW", "1")
    monkeypatch.setenv("PAH_MODULE_INSTANCE_ID", "managed-test")
    return path


def rejected(fn, status):
    with pytest.raises(launch.ResearchLaunchError) as error:
        fn()
    assert error.value.status == status
    return str(error.value)


def test_missing_shared_contract_fails_closed(clean_env, launcher, monkeypatch):
    original_import = builtins.__import__
    def blocked_import(name, *args, **kwargs):
        if name == "pah_shared.runtime_policy":
            raise ImportError("not installed")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", blocked_import)
    owner, spawn, port, _ = launcher
    assert "PAH_Shared 0.4.1" in rejected(owner.launch, 503)
    spawn.assert_not_called()
    port.assert_not_called()


def test_standalone_default_denied(shared, launcher):
    owner, spawn, port, _ = launcher
    assert "Standalone" in rejected(owner.launch, 403)
    spawn.assert_not_called()
    port.assert_not_called()


def test_standalone_explicit_permission_and_owned_reuse(shared, launcher, monkeypatch):
    owner, spawn, port, _ = launcher
    monkeypatch.setenv("REFERENCE_MANAGER_ALLOW_EXTERNAL", "1")
    result = owner.launch()
    assert result == {"ok": True, "url": launch.SEARCH_URL, "already_running": False,
                      "owner_enforcement_verified": False}
    assert spawn.call_args.kwargs["env"]["REFERENCE_MANAGER_ALLOW_EXTERNAL"] == "1"
    port.side_effect = None
    port.return_value = True
    assert owner.launch()["already_running"]
    spawn.assert_called_once()


def test_managed_revocation_blocks_even_with_standalone_consent(managed, launcher, monkeypatch):
    owner, spawn, port, _ = launcher
    monkeypatch.setenv("REFERENCE_MANAGER_ALLOW_EXTERNAL", "1")
    write_policy(managed, False, "b" * 32)
    assert "disabled" in rejected(owner.launch, 403)
    spawn.assert_not_called()
    port.assert_not_called()


@pytest.mark.parametrize("key,value", [("PAH_LOCAL_ONLY", "1"), ("PIP_NO_INDEX", "true"),
                                       ("PAH_EXTERNAL_POLICY_ALLOW", "0")])
def test_hard_or_launch_denial(managed, launcher, monkeypatch, key, value):
    owner, spawn, port, _ = launcher
    monkeypatch.setenv(key, value)
    rejected(owner.launch, 403)
    spawn.assert_not_called()
    port.assert_not_called()


def test_missing_or_partial_binding_denied(managed, launcher, monkeypatch):
    owner, spawn, port, _ = launcher
    managed.unlink()
    rejected(owner.launch, 403)
    monkeypatch.delenv("PAH_EXTERNAL_POLICY_REVISION")
    rejected(owner.launch, 403)
    spawn.assert_not_called()
    port.assert_not_called()


def test_managed_child_inherits_binding_and_refuses_revised_reuse(managed, launcher):
    owner, spawn, port, _ = launcher
    assert owner.launch()["ok"]
    env = spawn.call_args.kwargs["env"]
    assert env["PAH_EXTERNAL_POLICY_FILE"] == str(managed)
    assert env["PAH_EXTERNAL_POLICY_ALLOW"] == "1"
    assert env["PAH_EXTERNAL_POLICY_REVISION"] == "a" * 32
    write_policy(managed, True, "b" * 32)
    assert "different policy binding" in rejected(owner.launch, 409)
    write_policy(managed, False, "c" * 32)
    rejected(owner.launch, 403)
    spawn.assert_called_once()
    assert port.call_count == 2


def test_revocation_between_probe_and_spawn(managed, launcher):
    owner, spawn, port, _ = launcher
    def probe():
        write_policy(managed, False, "b" * 32)
        return False
    port.side_effect = probe
    rejected(owner.launch, 403)
    spawn.assert_not_called()


def test_revocation_during_startup_withholds_url(managed, launcher):
    owner, spawn, port, child = launcher
    def start(*args, **kwargs):
        write_policy(managed, False, "b" * 32)
        return child
    spawn.side_effect = start
    rejected(owner.launch, 403)
    spawn.assert_called_once()
    child.terminate.assert_not_called()


def test_untracked_port_not_adopted(managed, launcher):
    owner, spawn, port, _ = launcher
    port.side_effect = None
    port.return_value = True
    assert "unverified" in rejected(owner.launch, 409)
    spawn.assert_not_called()


def test_missing_companion_does_not_install(managed, launcher):
    owner, spawn, port, _ = launcher
    (owner.module_root / "run.py").unlink()
    rejected(owner.launch, 404)
    spawn.assert_not_called()


def test_hosted_binder_controls_child_without_global_environment_changes(shared, launcher):
    owner, spawn, _, _ = launcher
    before = os.environ.copy()
    env = {**before, "PAH_EXTERNAL_POLICY_FILE": "/host/.pah/external_communication.json",
           "PAH_EXTERNAL_POLICY_REVISION": "a" * 32, "PAH_EXTERNAL_POLICY_ALLOW": "1"}
    binder = Mock(return_value=env)
    assert owner.launch(binder)["ok"]
    assert binder.call_count == 3
    assert spawn.call_args.kwargs["env"] == env
    assert os.environ.copy() == before
    binder.side_effect = PermissionError("Host disabled")
    rejected(lambda: owner.launch(binder), 403)
    spawn.assert_called_once()


def test_hosted_invalid_binding_fails_closed(shared, launcher):
    owner, spawn, port, _ = launcher
    rejected(lambda: owner.launch(lambda: {}), 403)
    spawn.assert_not_called()
    port.assert_not_called()


def test_http_request_payload_cannot_grant_permission(shared, launcher):
    pytest.importorskip("flask")
    from reference_manager.web.app import create_app
    owner, spawn, port, _ = launcher
    app = create_app()
    app.extensions["reference_manager_research_launcher"] = owner
    with app.test_client() as client:
        response = client.post("/api/research-search/launch", json={"allow_external": True},
                               headers={"X-PAH-External-Policy-Allow": "1"})
        assert response.status_code == 403
        assert not response.json["ok"] and "url" not in response.json
        assert client.get("/").status_code == 200
    spawn.assert_not_called()
    port.assert_not_called()


def test_real_host_bridge_and_shared_child_contract(shared, launcher, tmp_path):
    host_gate = pytest.importorskip("pah.research_policy")
    host_policy = pytest.importorskip("pah.external_policy")
    root = tmp_path / "host"
    root.mkdir()
    host_policy.configure_policy(root, allow_external=True, acknowledge_risk=True,
                                 expected_revision=host_policy.policy_snapshot(root)["revision"])
    owner, spawn, port, _ = launcher
    request_env = {}
    def app(environ, start_response):
        request_env.update(environ)
        start_response("200 OK", [])
        return [b"ok"]
    gate = host_gate.ResearchLaunchGate(app, root)
    assert b"".join(gate({"PATH_INFO": "/api/research-search/launch"}, lambda *_: None)) == b"ok"
    binder = request_env[launch.HOST_BINDER_KEY]
    assert owner.launch(binder)["ok"]
    child_env = spawn.call_args.kwargs["env"]
    # Use a real, offline Python child, not the unavailable search companion.
    from subprocess import run
    import sys
    program = ("from pah_shared.runtime_policy import external_decision; "
               "print(external_decision('research_service')['permitted'])")
    with patch.object(subprocess, "Popen", _REAL_POPEN):
        assert run([sys.executable, "-c", program], env=child_env, capture_output=True,
                   text=True, check=True).stdout.strip() == "True"
    host_policy.configure_policy(root, allow_external=False, acknowledge_risk=False,
                                 expected_revision=host_policy.policy_snapshot(root)["revision"])
    with patch.object(subprocess, "Popen", _REAL_POPEN):
        assert run([sys.executable, "-c", program], env=child_env, capture_output=True,
                   text=True, check=True).stdout.strip() == "False"
    rejected(lambda: owner.launch(binder), 403)
    spawn.assert_called_once()
