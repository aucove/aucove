# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""El plazo de revisión, ``review.sla_hours`` (issue #48; 06-permisos REQ-PERM-49).

La clave estaba en ``project.yaml`` y en la guía del responsable, pero ningún código la leía. Ahora
``status`` y ``review list`` marcan el PR que lleva más de ese tiempo sin revisar desde su última
entrega (``review_overdue``) y, desde el doble, dicen a qué suplente pedírselo (``ask_review_from``).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from aucove.config.schemas import validate_result
from aucove.forge.fake import Fault
from aucove.i18n import translator
from aucove.localstore.store import Store
from aucove.ops import review_list, status
from aucove.ops.result import Result
from tests.board_world import NOW, PROJECT, World, at, marker, new_world
from tests.conftest import roles_fixture
from tests.submit_world import LEAD, RESEARCHER, claimed, researcher_owns_results
from tests.unit.test_op_context import PROJECT_INDIVIDUAL, SOLO_ROLES

OPENED = at(-200)  # cuándo abre su PR ``World.task``
HOUR = timedelta(hours=1)
ON_TIME, OVERDUE, ASK = (False, None), (True, None), (True, "bruno")  # bruno es el suplente


def add_pr(world: World, number: int, pr: int, author: str = "carla", **kw: Any) -> None:
    world.task(number, claimant=author, author=author, pr=pr, title=f"Tarea {number}", **kw)


def checked(result: Result) -> dict[str, Any]:
    assert result.ok, result.error
    assert validate_result(result.to_dict()) == []
    return dict(result.data or {})


def marks(world: World, now: datetime, login: str = "carla") -> dict[int, tuple[bool, str | None]]:
    data = checked(world.run("status", login=login, now=now))
    return {t["pr"]["number"]: (t["pr"]["review_overdue"], t["pr"]["ask_review_from"])
            for t in data["tasks"] if t["pr"] is not None}


def reviews(world: World, now: datetime, login: str = "ana", **kw: Any) -> list[Mapping[str, Any]]:
    return list(checked(world.run("review.list", login=login, now=now, **kw))["reviews"])


@pytest.fixture
def world(tmp_path: Path) -> World:
    w = new_world(tmp_path)
    add_pr(w, 5, 40)
    return w


@pytest.mark.parametrize(("hours", "expected"), [
    (1, ON_TIME), (72, ON_TIME), (72.1, OVERDUE), (143.9, OVERDUE), (144, ASK), (1000, ASK),
])
def test_status_and_review_list_mark_it(world: World, hours: float, expected: tuple[bool, str | None]) -> None:
    now = OPENED + hours * HOUR
    assert marks(world, now) == {40: expected}
    (item,) = reviews(world, now)
    assert (item["review_overdue"], item["ask_review_from"], item["age_h"]) == (*expected, hours)


def test_the_project_sets_the_deadline(tmp_path: Path) -> None:
    w = new_world(tmp_path, extra_files={"project.yaml": PROJECT + "review:\n  sla_hours: 10\n"})
    add_pr(w, 5, 40)
    assert [marks(w, OPENED + h * HOUR)[40] for h in (10, 11, 20)] == [ON_TIME, OVERDUE, ASK]


def test_each_submission_restarts_the_clock(tmp_path: Path) -> None:
    """Con ``submit``: tras pedir cambios no corre, y la segunda entrega empieza de cero."""
    w = claimed(tmp_path, login=RESEARCHER, sections=("results",), patch_roles=researcher_owns_results)
    ai = {"ai_use": ["drafting"], "ai_tool": "claude-code", "ai_model": "claude-opus-5-6"}

    def submit(now: datetime) -> int:
        w.forge.clock.set(now)
        text = w.repo.path / "sections/results/results.tex"
        text.write_text(text.read_text(encoding="utf-8") + f"\nUna línea de {now.isoformat()}.\n", encoding="utf-8")
        assert w.run("save", login=RESEARCHER, message="Avanza", now=now, **ai).ok
        result = w.run("submit", login=RESEARCHER, summary="Resultados.", note={"done": "- Avancé."}, sign_off=True,
                       compile=False, now=now, **ai)
        assert result.ok and result.data is not None, result.error
        return int(result.data["pr"]["number"])

    def overdue(now: datetime) -> bool:
        w.forge.clock.set(now)
        return marks(w, now, RESEARCHER)[pr][0]

    pr = submit(NOW)
    assert [overdue(NOW + h * HOUR) for h in (72, 73)] == [False, True]
    w.forge.seed_review(pr, author=LEAD, state="CHANGES_REQUESTED", submitted_at=NOW + 80 * HOUR)
    assert not overdue(NOW + 90 * HOUR)
    again = NOW + 100 * HOUR
    assert submit(again) == pr
    assert [overdue(again + h * HOUR) for h in (72, 73)] == [False, True]


def test_a_comment_does_not_restart_it(world: World) -> None:
    """``age_h`` contaba desde la última actividad del PR, y cualquier comentario la ponía en cero."""
    world.forge.seed_comment(40, author="carla", body="¿Alguna novedad?", created_at=OPENED + 79 * HOUR)
    (item,) = reviews(world, OPENED + 80 * HOUR)
    assert (item["age_h"], item["review_overdue"]) == (80, True)


def test_only_a_pr_that_waits_for_its_review(world: World) -> None:
    add_pr(world, 6, 41)
    world.forge.seed_review(41, author="ana", state="APPROVED", submitted_at=OPENED + HOUR)
    add_pr(world, 7, 42)
    world.forge.seed_review(42, author="ana", state="CHANGES_REQUESTED", submitted_at=OPENED + HOUR)
    add_pr(world, 8, 43, draft=True)
    add_pr(world, 9, 44, merged=True, merged_at=OPENED + 199 * HOUR)
    late = OPENED + 200 * HOUR
    assert marks(world, late) == {40: ASK, 41: ON_TIME, 42: ON_TIME, 43: ON_TIME, 44: ON_TIME}
    # el aprobado sigue en la lista, porque falta integrarlo, pero ya no espera la revisión
    listed = {r["pr"]: r["review_overdue"] for r in reviews(world, late, all=True)}
    assert listed == {40: True, 41: False, 42: False, 43: False}


def test_nobody_reviews_in_individual_mode(tmp_path: Path) -> None:
    w = new_world(tmp_path, extra_files={"project.yaml": PROJECT_INDIVIDUAL, "roles.yaml": SOLO_ROLES}, viewer="ana",
                  profile="advisory")
    add_pr(w, 5, 40, author="ana", accepter="ana")
    assert marks(w, OPENED + 500 * HOUR, "ana") == {40: ON_TIME}


def test_who_is_asked(world: World, tmp_path: Path) -> None:
    add_pr(world, 6, 41, author="bruno", sections=("results",))  # el del suplente lo revisa el responsable
    add_pr(world, 7, 42, author="ana", sections=("introduction",))
    late = OPENED + 200 * HOUR
    assert marks(world, late) == {40: ASK, 41: OVERDUE, 42: ASK}
    assert marks(world, late, "bruno") == {40: OVERDUE, 41: OVERDUE, 42: OVERDUE}  # no se la pide a sí mismo
    alone = new_world(tmp_path / "sin-suplente", extra_files={
        "roles.yaml": roles_fixture("basic").replace("deputy: bruno", "deputy: null")})
    add_pr(alone, 5, 40)
    assert marks(alone, late) == {40: OVERDUE}


def test_offline_the_clock_keeps_running(world: World) -> None:
    sent = {"task": 5, "rounds": [{"round": 1, "submitted_at": "2026-10-08T09:40:00Z"}]}  # una hora después de abrirlo
    world.forge.seed_comment(40, author="carla", body=marker("submission", sent), created_at=OPENED + HOUR)
    assert marks(world, OPENED + 2 * HOUR, "ana") == {40: ON_TIME}
    world.forge.faults.add(Fault("list_issues", "unreachable"))
    assert marks(world, OPENED + 74 * HOUR, "ana") == {40: OVERDUE}
    (item,) = reviews(world, OPENED + 74 * HOUR)
    assert (item["age_h"], item["review_overdue"]) == (73, True)


def test_a_cache_from_an_earlier_version(world: World) -> None:
    """No trae la fecha de entrega: con red se deriva otra vez; sin red no se marca nada."""
    late = OPENED + 80 * HOUR
    world.run("status", now=late)
    store = Store(world.repo.path)
    key = {"repo": "example-org/demo"}
    task, snapshot = store.read("tasks/5.json"), store.read("forge-snapshot.json")
    assert task is not None and snapshot is not None
    del task["view"]["submitted_at"], snapshot["tasks"][0]["pr"]["submitted_at"]
    store.write("tasks/5.json", task, key=key)
    store.write("forge-snapshot.json", snapshot, key=key)
    world.forge.faults.add(Fault("list_issues", "unreachable"))
    assert marks(world, late) == {40: ON_TIME}
    world.forge.faults.clear()
    assert marks(world, late) == {40: OVERDUE}


@pytest.mark.parametrize(("lang", "pr", "home", "line", "ask"), [
    ("es", "revisión pending, atrasada)", "[en revision, atrasada]", "hace 150.0 h, atrasado",
     "  Pide la revisión al suplente, @bruno."),
    ("en", "review pending, overdue)", "[in review, overdue]", "150.0 h ago, overdue",
     "  Ask the deputy, @bruno, for the review."),
])
def test_the_text_views_say_it(world: World, lang: str, pr: str, home: str, line: str, ask: str) -> None:
    t, late = translator(lang), OPENED + 150 * HOUR
    board = world.run("status", now=late)
    text = status.render_text(board, t)
    assert pr in text and ask in text.splitlines()
    extras = status.HomeExtras(project=None, parts=(), evidence=(), lang=lang)
    assert home in status.render_home(board, extras, t)
    listed = review_list.render_text(world.run("review.list", login="ana", now=late), t)
    assert line in listed and ask in listed.splitlines()
    on_time = world.run("status", now=OPENED + HOUR)
    assert not any(x in status.render_text(on_time, t) for x in ("atrasada", "overdue", "@bruno"))
