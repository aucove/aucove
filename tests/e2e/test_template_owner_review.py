# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Autoprueba de ``owner-review.yml`` (00-marco D-37, D-56 y D-74; 09-ci §4.5; 12-mvp E13 y E16).

El escenario es E1 sobre el render ``latex`` en ``es`` y en ``en`` (fixture ``ci``). El job
``evaluate`` corre como en Actions: su ``if:`` y el ``env`` de su paso se evalúan del render con el
contexto de cada evento (``pull_request_target`` o el ``workflow_run`` del disparador), ``base/`` es la
rama por defecto y la línea es la de ``WORKFLOW_COMMANDS``, por subproceso con el lanzador instalado.
El mismo PR 21, que cambia la parte ``introduction``, sirve para las dos aprobaciones:

- E13, el editor del artículo, declarado en el ``roles.yaml`` de la rama por defecto con la línea
  ``# editor: example-researcher`` de la plantilla, sin el ``#``.
- E16, la dueña de la parte: ``introduction`` es de ``example-researcher`` y quien la corrige es el
  responsable.

El check falla hasta que esa persona aprueba la cabeza, vuelve a fallar tras un push nuevo, y un
``CHANGES_REQUESTED`` lo deja en ``failure``. El PR 22 (solo ``core_pin``) no toca partes ni LaTeX y
pasa. En cada cabeza hay un solo check run de cada nombre (REQ-CI-59), y las únicas escrituras en la
forja son esos checks. Un ``workflow_run`` sin PR (un PR desde un fork) no corre el job.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml

from aucove import _meta
from aucove.domain.checks import EDITOR_REVIEW, EDITOR_REVIEW_WORKFLOW, OWNER_REVIEW, OWNER_REVIEW_WORKFLOW
from aucove.forge.fake import FakeForge
from tests.e2e.actions import condition, interpolate, step_env
from tests.e2e.conftest import PREFIX, Launcher, Run, workflow_command
from tests.e2e.template_repo import INTRO, PR_CONTENT, PR_PIN, TemplateCi, runner_temp

# Qué líneas de los workflows ejerce este módulo (test_template_ci::test_every_workflow_command_is_exercised).
EXERCISED: tuple[str, ...] = ("ci owner-review",)

RESEARCHER = "example-researcher"  # la editora de E13 y la dueña de la parte de E16
COMMENTED_EDITOR = f"# editor: {RESEARCHER}"
INTRO_OWNER = "  - id: introduction\n    title: {title}\n    owner: {owner}\n"


@dataclass
class World:
    ci: TemplateCi
    launcher: Launcher
    env: dict[str, str]
    state: Path
    workspace: Path
    temp: Path
    job: Mapping[str, Any]

    def forge(self) -> FakeForge:
        return FakeForge.load(self.state)

    def edit(self) -> _Edit:
        return _Edit(self)

    def calls(self) -> int:
        return len(json.loads(self.state.read_text(encoding="utf-8"))["calls"])

    def writes_since(self, before: int) -> list[str]:
        calls = json.loads(self.state.read_text(encoding="utf-8"))["calls"][before:]
        return [c["method"] for c in calls if c["kind"] in ("E", "C")]


class _Edit:
    """Cambia el estado del fake entre corridas: ``with world.edit() as forge: ...``."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.forge = world.forge()

    def __enter__(self) -> FakeForge:
        return self.forge

    def __exit__(self, *exc: object) -> None:
        if exc[0] is None:
            self.forge.save(self.world.state)


@pytest.fixture
def world(ci: TemplateCi, launcher: Launcher, tmp_path: Path) -> World:
    env = ci.env(tmp_path)
    ws = tmp_path / "workspace"
    ws.mkdir()
    ci.clone_main(ws / "base", depth=100)
    doc = yaml.safe_load((ci.root / "dev" / OWNER_REVIEW_WORKFLOW).read_text(encoding="utf-8"))
    return World(ci, launcher, env, Path(env[PREFIX + "FORGE_FAKE_STATE"]), ws, runner_temp(tmp_path),
                 doc["jobs"]["evaluate"])


def contexts(event: str, pr: int | None, temp: Path) -> dict[str, Any]:
    if event == "pull_request_target":
        payload: dict[str, Any] = {"pull_request": {"number": pr}}
    else:
        payload = {"workflow_run": {"pull_requests": [] if pr is None else [{"number": pr}]}}
    return {"github": {"event_name": event, "event": payload, "token": "fake-token"},
            "runner": {"temp": str(temp)}}


def evaluate(w: World, event: str, pr: int | None) -> Run | None:
    """El job ``evaluate`` para ``event``; ``None`` si su ``if:`` no lo deja correr."""
    ctx = contexts(event, pr, w.temp)
    if not condition(w.job.get("if"), ctx):
        return None
    step = w.job["steps"][-1]
    assert interpolate(step["working-directory"], ctx) == str(w.temp)
    summary = w.temp / "step-summary.md"
    variables = {"GITHUB_WORKSPACE": str(w.workspace), "GITHUB_STEP_SUMMARY": str(summary),
                 "GITHUB_REPOSITORY": w.ci.project.forge_repo, **step_env(step, ctx)}
    return w.launcher.run_line(workflow_command("ci owner-review"), variables, cwd=w.temp,
                               env={**w.env, **variables})


def check(w: World, sha: str, name: str) -> tuple[str | None, str]:
    forge = w.forge()
    runs = [r for r in forge.get_checks(sha).runs if r.name == name]
    assert len(runs) <= 1, runs  # REQ-CI-59: uno solo por cabeza
    return (runs[0].conclusion if runs else None), forge.check_summary(sha, name) or ""


def outputs(run: Run | None) -> dict[str, tuple[str, str]]:
    """``{check: (conclusión, motivo)}`` de lo que publicó la corrida."""
    assert run is not None and run.returncode == 0, run
    lines = dict(line.split("=", 1) for line in run.stdout.splitlines())
    found = {OWNER_REVIEW: (lines.pop("conclusion"), lines.pop("reason"))}
    if lines:
        found[EDITOR_REVIEW] = (lines.pop("editor_conclusion"), lines.pop("editor_reason"))
    assert lines == {}
    return found


def set_roles(w: World, old: str, new: str) -> None:
    """Cambia ``roles.yaml`` en la rama por defecto, que es de donde el job lee la política."""
    roles = w.workspace / "base" / "roles.yaml"
    text = roles.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    roles.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def walk_through(w: World, name: str, other: tuple[str, str]) -> None:
    """Falta la aprobación, llega, un push nuevo la pide otra vez y un pedido de cambios la niega.

    ``name`` es el check que espera a ``RESEARCHER``, y ``other``, lo que dice el otro todo el tiempo.
    """
    other_name = EDITOR_REVIEW if name == OWNER_REVIEW else OWNER_REVIEW

    def expect(event: str, *result: str) -> None:
        assert outputs(evaluate(w, event, pr.number)) == {name: result, other_name: other}

    def review(state: str, sha: str) -> None:
        with w.edit() as forge:
            forge.seed_review(pr.number, author=RESEARCHER, state=state, commit_sha=sha)  # type: ignore[arg-type]

    pr = w.ci.prs[PR_CONTENT]
    before = w.calls()
    expect("pull_request_target", "failure", "missing")
    conclusion, summary = check(w, pr.head_sha, name)
    assert conclusion == "failure" and f"@{RESEARCHER}" in summary and pr.head_sha[:12] in summary
    assert summary in (w.temp / "step-summary.md").read_text(encoding="utf-8")
    assert w.writes_since(before) == ["upsert_check_run"] * 2  # solo los checks: nada en ramas ni comentarios

    review("APPROVED", pr.head_sha)  # pull_request_review -> workflow_run del disparador -> verde
    expect("workflow_run", "success", "approved")
    assert check(w, pr.head_sha, name)[0] == "success"

    # Un push nuevo: pull_request_target (synchronize) en la cabeza nueva, sin aprobación.
    with w.edit() as forge:
        head2 = forge.seed_commit({INTRO: b"\\section*{x}\nOtra frase.\n"}, parents=[pr.head_sha],
                                  message="more", author=w.ci.lead)
        forge.update_ref(pr.branch, head2)
    expect("pull_request_target", "failure", "missing")
    assert check(w, head2, name)[0] == "failure" and check(w, pr.head_sha, name)[0] == "success"

    review("CHANGES_REQUESTED", head2)
    expect("workflow_run", "failure", "changes_requested")
    assert check(w, head2, name)[0] == "failure"


def test_e13_the_article_editor(world: World) -> None:
    set_roles(world, COMMENTED_EDITOR, COMMENTED_EDITOR[2:])
    walk_through(world, EDITOR_REVIEW, ("success", "no_foreign"))


def test_e16_the_owner_of_the_part(world: World) -> None:
    title = {"es": '"Introducción"', "en": '"Introduction"'}[world.ci.lang]
    set_roles(world, INTRO_OWNER.format(title=title, owner=world.ci.lead),
              INTRO_OWNER.format(title=title, owner=RESEARCHER))
    # Sin editor declarado, lo es el responsable, y su aprobación ya hace falta (REQ-PERM-10).
    walk_through(world, OWNER_REVIEW, ("success", "no_editor"))


def test_a_pr_without_parts_passes(world: World) -> None:
    set_roles(world, COMMENTED_EDITOR, COMMENTED_EDITOR[2:])
    pr = world.ci.prs[PR_PIN]  # solo cambia core_pin en project.yaml
    assert outputs(evaluate(world, "pull_request_target", pr.number)) == {
        OWNER_REVIEW: ("success", "no_foreign"), EDITOR_REVIEW: ("success", "no_latex")}
    assert [check(world, pr.head_sha, name)[0] for name in (OWNER_REVIEW, EDITOR_REVIEW)] == ["success"] * 2


def test_the_editor_check_has_one_writer(world: World) -> None:
    """REQ-CI-63: si la base conserva ``editor-review.yml``, ese workflow publica el del editor."""
    (world.workspace / "base" / EDITOR_REVIEW_WORKFLOW).write_text("name: editor-review\n", encoding="utf-8")
    pr = world.ci.prs[PR_CONTENT]
    before = world.calls()
    assert outputs(evaluate(world, "pull_request_target", pr.number)) == {OWNER_REVIEW: ("success", "no_foreign")}
    assert world.writes_since(before) == ["upsert_check_run"] and check(world, pr.head_sha, EDITOR_REVIEW) == (None, "")


def test_workflow_run_without_pull_requests_does_not_run(world: World) -> None:
    before = world.calls()
    assert evaluate(world, "workflow_run", None) is None
    assert world.calls() == before


def test_messages_are_in_the_project_language(world: World) -> None:
    set_roles(world, COMMENTED_EDITOR, COMMENTED_EDITOR[2:])
    pr = world.ci.prs[PR_CONTENT]
    evaluate(world, "pull_request_target", pr.number)
    summary = check(world, pr.head_sha, EDITOR_REVIEW)[1]
    expected = "falta la aprobación" if world.ci.lang == "es" else "the approval of"
    assert expected in summary and f"{_meta.NAME} review approve {pr.number}" in summary
    owner = check(world, pr.head_sha, OWNER_REVIEW)[1]
    assert ("no toca partes" if world.ci.lang == "es" else "does not touch other") in owner
