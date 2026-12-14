from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from reference_manager.services.research_launch import (
    HOST_BINDER_KEY, ResearchLaunchError, ResearchSearchLauncher,
)

bp = Blueprint("research_search", __name__)


def _search_module_root() -> Path:
    return Path(__file__).resolve().parents[3] / "modules" / "paper_searcher"


@bp.record_once
def _install_launcher(state):
    state.app.extensions["reference_manager_research_launcher"] = ResearchSearchLauncher(_search_module_root())


@bp.post("/api/research-search/launch")
def launch_research_search():
    launcher = current_app.extensions["reference_manager_research_launcher"]
    try:
        payload = launcher.launch(request.environ.get(HOST_BINDER_KEY))
    except ResearchLaunchError as exc:
        return jsonify({"ok": False, "error": str(exc)}), exc.status
    return jsonify(payload)
