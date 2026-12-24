# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""``ci owner-review`` contra FakeForge (09-ci §4.5, REQ-CI-57 a REQ-CI-63; 00-marco D-74).

El mundo es el de ``test_ci_editor_review``: el ``roles.yaml`` de 03 §4, donde ``introduccion`` es de
``ana-perez`` (responsable), ``metodos``, de ``Bruno-Diaz`` (suplente) y ``resultados``, de
``carla-soto`` (editora del artículo). La decisión pura la prueba ``test_approvals``
(``owner_verdict``).
"""

from __future__ import annotations

import argparse
import importlib
import io
from collections.abc import Sequence
from pathlib import Path

import pytest

from aucove import _meta
from aucove.config.roles import parse_roles
from aucove.domain.checks import EDITOR_REVIEW, EDITOR_REVIEW_WORKFLOW, OWNER_REVIEW
from aucove.forge.base import ChangedFile
from aucove.forge.fake import Fault
from aucove.ops import ci_owner_review as ow
from aucove.ops.context import Invocation, OpContext
from aucove.ops.registry import CI_MODULES, CiCommand
from aucove.ops.rules.scope import MAX_PR_FILES
from tests.unit.test_ci_editor_review import DEPUTY, EDITOR, LEAD, PROJECT, ROLES, World, make_world

COMMAND = ow.COMMANDS[0]
INTRO, METHODS = "sections/introduccion/introduccion.tex", "sections/metodos/metodos.tex"
RESULTS = "sections/resultados/resultados.tex"
NO_EDITOR = ROLES.replace("editor: carla-soto ", "# editor: carla-soto ")
NONE = PROJECT.replace("format: latex", "format: none")


def run(w: World, *, summary: Path | None = None, pr: int | None = None,
        env: dict[str, str] | None = None) -> tuple[int, dict[str, str]]:
    argv = ["--pr", str(pr or w.pr), "--policy", str(w.policy)]
    if summary is not None:
        argv += ["--summary", str(summary)]
    parser = argparse.ArgumentParser(prog="owner-review")
    COMMAND.add_arguments(parser)
    inv = Invocation(root=None, lang=None, json=False, dry_run=False, surface="ci", env=dict(env or {}),
                     cwd=str(Path.cwd()))
    ctx = OpContext(inv, forge=w.forge)
    out = io.StringIO()
    try:
        code = COMMAND.main(parser.parse_args(argv), ctx, out)
    finally:
        ctx.close()
    return code, dict(line.split("=", 1) for line in out.getvalue().splitlines())


def check(w: World, name: str = OWNER_REVIEW, sha: str | None = None) -> tuple[str | None, str]:
    """``(conclusión, resumen)`` del único check run ``name`` de la cabeza."""
    runs = [r for r in w.forge.get_checks(sha or w.head).runs if r.name == name]
    assert len(runs) <= 1, runs  # REQ-CI-59: uno solo por cabeza
    return (runs[0].conclusion if runs else None), (w.forge.check_summary(sha or w.head, name) or "" if runs else "")


def world(tmp_path: Path, *files: str, author: str = "luis", project: str = NONE, roles: str = ROLES) -> World:
    """Un PR de ``author`` que cambia ``files``; por defecto, de alguien sin partes y sin manuscrito."""
    return make_world(tmp_path, files=[ChangedFile(p, "modified") for p in files], author=author, project=project,
                      roles=roles)


def verdict(conclusion: str, reason: str) -> dict[str, str]:
    return {"conclusion": conclusion, "reason": reason}


def test_the_fixture_owners() -> None:
    roles, _findings = parse_roles(ROLES.encode("utf-8"))
    assert roles is not None
    assert roles.section_owner() == {"introduccion": LEAD, "metodos": DEPUTY, "resultados": EDITOR}


def test_command_is_exported_for_ci_modules() -> None:
    assert "ops.ci_owner_review" in CI_MODULES
    module = importlib.import_module(".ops.ci_owner_review", _meta.NAME)
    assert module is ow and isinstance(COMMAND, CiCommand) and COMMAND.name == "owner-review"
    assert OWNER_REVIEW == f"{_meta.NAME}/owner-review"


# -- la decisión (REQ-CI-62) y la publicación (REQ-CI-59) -----------------------------------------


def test_missing_then_approved_then_new_push(tmp_path: Path) -> None:
    """E16: falla hasta que el dueño aprueba la cabeza, y vuelve a fallar tras un push nuevo."""
    w = world(tmp_path, METHODS)
    summary = tmp_path / "summary.md"
    assert run(w, summary=summary) == (0, verdict("failure", "missing"))
    conclusion, text = check(w)
    assert conclusion == "failure" and f"`metodos` (@{DEPUTY})" in text and w.head[:12] in text
    assert f"{_meta.NAME} review approve {w.pr}" in text and summary.read_text(encoding="utf-8") == text
    w.forge.seed_review(w.pr, author=DEPUTY, state="APPROVED", commit_sha=w.head)
    assert run(w) == (0, verdict("success", "approved")) and check(w)[0] == "success"
    head2 = w.forge.seed_commit({METHODS: b"v2"}, parents=[w.head], message="more", author="luis")
    w.forge.update_ref("task/3", head2)
    assert run(w) == (0, verdict("failure", "missing"))  # la aprobación era de la cabeza anterior
    assert check(w, sha=head2)[0] == "failure" and check(w)[0] == "success"
    assert w.forge.calls.count(kind="E", method="upsert_check_run") == 3


@pytest.mark.parametrize("reviewer", [LEAD, EDITOR, "luis"])
def test_only_the_owner_counts(tmp_path: Path, reviewer: str) -> None:
    """Ni el responsable ni la editora aprueban en lugar del dueño, ni quien hizo la corrección."""
    w = world(tmp_path, METHODS)
    w.forge.seed_review(w.pr, author=reviewer, state="APPROVED", commit_sha=w.head)
    assert run(w) == (0, verdict("failure", "missing"))


def test_changes_requested_fails(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS)
    w.forge.seed_review(w.pr, author=DEPUTY, state="APPROVED", commit_sha=w.head)
    w.forge.seed_review(w.pr, author=DEPUTY, state="CHANGES_REQUESTED", commit_sha=w.head)
    assert run(w) == (0, verdict("failure", "changes_requested")) and f"@{DEPUTY}" in check(w)[1]


def test_two_parts_need_their_two_owners(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS, RESULTS)
    w.forge.seed_review(w.pr, author=DEPUTY, state="APPROVED", commit_sha=w.head)
    assert run(w) == (0, verdict("failure", "missing"))
    text = check(w)[1]
    assert f"`resultados` (@{EDITOR})" in text and "`metodos`" not in text  # solo lo que falta
    w.forge.seed_review(w.pr, author=EDITOR, state="APPROVED", commit_sha=w.head)
    assert run(w) == (0, verdict("success", "approved"))
    assert all(f"@{owner}" in check(w)[1] for owner in (DEPUTY, EDITOR))


def test_the_lead_also_needs_the_owner(tmp_path: Path) -> None:
    """00-marco D-74 (1): la corrección puede hacerla cualquiera del equipo, también el responsable."""
    w = world(tmp_path, METHODS, INTRO, author=LEAD)
    assert run(w) == (0, verdict("failure", "missing")) and "introduccion" not in check(w)[1]


@pytest.mark.parametrize(("author", "files"), [
    ("Bruno-Diaz", (METHODS, "sections/metodos/tables/t.csv")),
    ("bruno-diaz", (METHODS,)),  # los logins no distinguen mayúsculas
    ("luis", ("memory/notes/task-3.md", "sections/README.md")),
    (LEAD, ("plan.md", "roles.yaml")),
])
def test_passes_without_foreign_parts(tmp_path: Path, author: str, files: Sequence[str]) -> None:
    w = world(tmp_path, *files, author=author)
    assert run(w) == (0, verdict("success", "no_foreign")) and check(w)[0] == "success"


def test_a_rename_counts_its_origin(tmp_path: Path) -> None:
    moved = ChangedFile("sections/introduccion/figures/f.pdf", "renamed", "sections/metodos/figures/f.pdf")
    w = make_world(tmp_path, files=[moved], author=LEAD, project=NONE)
    assert run(w) == (0, verdict("failure", "missing")) and "`metodos`" in check(w)[1]


def test_individual(tmp_path: Path) -> None:
    solo = "\n".join(line for line in ROLES.splitlines() if not line.startswith(("deputy:", "editor:")))
    solo = solo.split("  - login: Bruno-Diaz")[0] + \
        "sections:\n  - id: metodos\n    title: \"Métodos\"\n    owner: ana-perez\n"
    w = world(tmp_path, METHODS, project=NONE + "mode: individual\n", roles=solo)
    assert run(w) == (0, verdict("success", "individual"))


def test_too_many_files_fail(tmp_path: Path) -> None:
    """Con el tope de la API no se sabe qué partes toca: falla, como ``validate`` (REQ-PERM-15)."""
    w = world(tmp_path, *(f"sections/metodos/tables/t{i}.csv" for i in range(MAX_PR_FILES)), author=DEPUTY)
    assert run(w) == (0, verdict("failure", "too_many_files")) and str(MAX_PR_FILES) in check(w)[1]


# -- el editor del artículo, en el mismo job (REQ-CI-63) ------------------------------------------


def test_with_latex_it_also_publishes_the_editor_check(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS, project=PROJECT)
    summary = tmp_path / "summary.md"
    both = {**verdict("failure", "missing"), "editor_conclusion": "failure", "editor_reason": "missing"}
    assert run(w, summary=summary) == (0, both)
    assert check(w)[0] == check(w, EDITOR_REVIEW)[0] == "failure"
    assert summary.read_text(encoding="utf-8") == check(w)[1] + check(w, EDITOR_REVIEW)[1]
    w.forge.calls.clear()
    w.forge.seed_review(w.pr, author=EDITOR, state="APPROVED", commit_sha=w.head)
    assert run(w) == (0, {**verdict("failure", "missing"), "editor_conclusion": "success", "editor_reason": "approved"})
    # los dos checks salen de una sola lectura de los archivos y otra de las revisiones
    assert [w.forge.calls.count(method=m) for m in ("list_pull_request_files", "list_reviews")] == [1, 1]


def test_without_an_editor_the_check_still_exists(tmp_path: Path) -> None:
    """Es requerido con ``latex`` (06 REQ-PERM-34): sin editor declarado, pasa."""
    w = world(tmp_path, METHODS, author=DEPUTY, project=PROJECT, roles=NO_EDITOR)
    assert run(w) == (0, {**verdict("success", "no_foreign"), "editor_conclusion": "success",
                          "editor_reason": "no_editor"})


def test_with_format_none_there_is_no_editor_check(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS)
    run(w)
    assert check(w, EDITOR_REVIEW) == (None, "")


def test_an_older_workflow_keeps_the_editor_check(tmp_path: Path) -> None:
    """REQ-CI-63: dos escritores dejarían dos check runs con el mismo nombre."""
    w = world(tmp_path, METHODS, project=PROJECT)
    old = w.policy / EDITOR_REVIEW_WORKFLOW
    old.parent.mkdir(parents=True)
    old.write_text("name: editor-review\n", encoding="utf-8")
    assert run(w) == (0, verdict("failure", "missing")) and check(w, EDITOR_REVIEW) == (None, "")


# -- falla cerrada (REQ-CI-8) ---------------------------------------------------------------------


def test_policy_unavailable_publishes_failure(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS, project=PROJECT)
    (w.policy / "roles.yaml").write_text("people: [", encoding="utf-8")
    assert run(w) == (1, verdict("failure", "policy_unavailable"))
    assert "E_CONFIG_POLICY_UNAVAILABLE" in check(w)[1]


@pytest.mark.parametrize("method", ["list_pull_request_files", "list_reviews"])
def test_api_errors_publish_failure(tmp_path: Path, method: str) -> None:
    w = world(tmp_path, METHODS)
    w.forge.seed_review(w.pr, author=DEPUTY, state="APPROVED", commit_sha=w.head)
    w.forge.faults.add(Fault(method, "http_5xx"))
    assert run(w) == (1, verdict("failure", "forge_error")) and check(w)[0] == "failure"


def test_without_the_pr_or_closed_nothing_is_published(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS)
    assert run(w, pr=999) == (1, verdict("none", "pr_unavailable"))
    w.forge.update_pull_request(w.pr, state="closed")
    assert run(w) == (0, verdict("none", "not_open")) and check(w) == (None, "")


def test_a_second_pr_to_another_base_does_not_turn_it_green(tmp_path: Path) -> None:
    """REQ-CI-59: el check es de la cabeza. Desde la misma rama, un PR hacia una rama que ya tiene los
    cambios no toca nada, y su «no toca partes ajenas» no puede reemplazar lo que falta en el primero."""
    w = world(tmp_path, METHODS, project=PROJECT)
    both = {**verdict("failure", "missing"), "editor_conclusion": "failure", "editor_reason": "missing"}
    assert run(w) == (0, both)
    w.forge.seed_branch("luis/copia", w.head)
    second = w.forge.seed_pull_request(files=[], head_branch="task/3", head_sha=w.head, base_branch="luis/copia",
                                       author="luis")
    assert run(w, pr=second.number) == (0, verdict("none", "other_base"))
    assert check(w)[0] == check(w, EDITOR_REVIEW)[0] == "failure"


def test_publish_error_exits_1(tmp_path: Path) -> None:
    w = world(tmp_path, METHODS)
    w.forge.faults.add(Fault("upsert_check_run", "http_5xx"))
    assert run(w) == (1, verdict("failure", "missing"))


@pytest.mark.parametrize(("lang", "text"), [("es", "falta la aprobación de"), ("en", "the approval of")])
def test_messages_follow_the_language_variable(tmp_path: Path, lang: str, text: str) -> None:
    w = world(tmp_path, METHODS)
    run(w, env={f"{_meta.ENV_PREFIX}LANG": lang})
    assert f"{text} @{DEPUTY}" in check(w)[1]
