# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Corregir la parte de otra persona (00-marco D-74; 04-tareas §3.1), con FakeForge.

En el fixture ``basic``, ``methods`` es de carla, ``results``, de bruno (suplente) e
``introduction``, de ana (responsable); dario no tiene ninguna. La base lleva ``owner-review.yml``,
con el que un proyecto admite correcciones; ``test_without_the_workflow_nothing_changes`` lo quita.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from aucove import _meta
from aucove.config.schemas import validate_result
from aucove.domain.checks import OWNER_REVIEW_WORKFLOW
from aucove.forge.base import ChangedFile, RefActivity
from aucove.forge.fake import Fault
from aucove.i18n import translator
from aucove.localstore.store import IdentityCache, Store
from aucove.ops import claim as claim_op
from aucove.ops import expire_claims, status
from aucove.ops.result import Result
from aucove.ops.snapshot import parse_markers
from tests.board_world import NOW, PROJECT, Typed, World, human, new_world
from tests.task_world import add_claim, clone, message, remote_head

WORKFLOW = {OWNER_REVIEW_WORKFLOW: "name: owner-review\n"}
METHODS = "sections/methods/methods.tex"
DAY = timedelta(days=1)


def valid(result: Result) -> Result:
    envelope = result.to_dict()
    assert validate_result(envelope) == [], json.dumps(envelope, ensure_ascii=False, indent=1)
    return result


def failed(result: Result) -> dict[str, Any]:
    """``{code, details, options}`` de una operación que falló, con el sobre válido."""
    assert valid(result).error is not None, result.data
    return {"code": result.error.code, "details": result.error.details,  # type: ignore[union-attr]
            "options": (result.data or {}).get("options")}


def codes(result: Result) -> list[str]:
    return [w.code for w in result.warnings]


def bodies(w: World, n: int) -> list[str]:
    return [c.body for c in w.forge.list_comments(n)]


def anomalies(w: World, n: int) -> list[str]:
    data = valid(w.run("status", login="ana", task=n)).data
    assert data is not None
    return list(data["tasks"][0]["anomalies"])


def state(w: World, n: int, *, now: Any = None) -> str:
    data = w.run("status", login="ana", task=n, now=now).data
    assert data is not None
    return str(data["tasks"][0]["state"])


@pytest.fixture
def world(tmp_path: Path) -> World:
    return new_world(tmp_path, extra_files=WORKFLOW)


def correction(w: World, n: int = 20, *, by: str = "dario", sections: tuple[str, ...] = ("methods",)) -> Result:
    """La tarea ``n``, propuesta por ``by`` y sin aceptar, reclamada por quien la propuso."""
    w.task(n, author=by, accepted=False, sections=sections)
    return valid(w.run("claim", login=by, task=n, checkout=False))


# -- empezar ----------------------------------------------------------------------------------


def test_a_correction_starts_without_waiting(world: World) -> None:
    result = correction(world)
    assert result.ok, result.error
    data = result.data
    assert data["foreign_sections"] == [{"section": "methods", "owner": "carla"}]  # type: ignore[index]
    assert data["task"]["state"] == "claimed" and data["task"]["sections"] == ["methods"]  # type: ignore[index]
    (comment,) = [b for b in bodies(world, 20) if any(k == "claim" for k, _ in parse_markers(b))]
    assert "@carla: @dario va a corregir `methods`" in comment and f"`{_meta.NAME} release 20`" in comment
    assert "state:proposed" in world.forge.get_issue(20).labels  # type: ignore[union-attr]  # nadie la aceptó
    assert anomalies(world, 20) == [] and state(world, 20) == "claimed"
    again = valid(world.run("claim", login="dario", task=20, checkout=False))  # REQ-TASK-24
    assert again.ok and again.data["created"] is False and len(bodies(world, 20)) == 1  # type: ignore[index]


def test_with_an_own_part_it_waits_for_the_acceptance(world: World) -> None:
    """Si no, bastaría declarar una parte ajena para saltarse la aceptación."""
    world.task(20, author="bruno", accepted=False, sections=("results", "methods"))
    assert failed(world.run("claim", login="bruno", task=20, checkout=False)) == {
        "code": "E_STATE_INVALID_TRANSITION", "options": None,
        "details": {"state": "proposed", "own_sections": ["results"]}}
    assert human(world, "task.accept", login="ana", task=20).ok
    result = valid(world.run("claim", login="bruno", task=20, checkout=False))
    assert result.ok and result.data["foreign_sections"] == [  # type: ignore[index]
        {"section": "methods", "owner": "carla"}]


def test_the_lead_may_correct_too(world: World) -> None:
    result = correction(world, by="ana")
    assert result.ok and result.data["foreign_sections"][0]["owner"] == "carla"  # type: ignore[index]


def test_without_the_workflow_nothing_changes(tmp_path: Path) -> None:
    w = new_world(tmp_path)
    w.task(20, author="dario", accepted=False)
    assert failed(w.run("claim", login="dario", task=20, checkout=False))["code"] == "E_STATE_INVALID_TRANSITION"
    w.task(21, author="dario")
    denied = failed(w.run("claim", login="dario", task=21, checkout=False))
    assert denied["code"] == "E_PERM_SECTION_NOT_OWNED"
    assert denied["options"] == ["split", "owner_claims", "reassign_section"]
    w.task(12, claimant="carla")
    w.task(22)
    shared = w.run("claim", task=22, checkout=False)  # P6 sigue como antes: la misma persona, con aviso
    assert shared.ok and "W_CLAIM_SECTION_SHARED" in codes(shared) and "foreign_sections" not in shared.data  # type: ignore[operator]


# -- una parte, una persona a la vez (P6) ---------------------------------------------------------


def test_someone_is_already_working_there(world: World) -> None:
    world.task(12, claimant="carla")
    world.task(20, author="dario", accepted=False)
    world.forge.calls.clear()
    assert failed(world.run("claim", login="dario", task=20, checkout=False)) == {
        "code": "E_CLAIM_SECTION_BUSY", "options": ["note", "wait"],
        "details": {"section": "methods", "tasks": [12], "claimed_by": "carla"}}
    assert world.forge.calls.writes() == [] and world.forge.get_ref("task/20") is None


def test_the_owner_waits_too_or_releases_the_correction(world: World) -> None:
    assert correction(world).ok
    world.task(21, author="carla")
    assert failed(world.run("claim", task=21, checkout=False)) == {
        "code": "E_CLAIM_SECTION_BUSY", "options": ["release", "wait"],
        "details": {"section": "methods", "tasks": [20], "claimed_by": "dario"}}
    released = valid(world.run("release", task=20, reason="Lo corrijo yo."))
    assert released.ok and released.data["ref_deleted"] is True  # type: ignore[index]
    assert world.run("claim", task=21, checkout=False).ok
    assert failed(world.run("claim", login="dario", task=20, checkout=False))["code"] == "E_CLAIM_SECTION_BUSY"


@pytest.mark.parametrize(("task", "busy"), [
    ({"pr": 40}, True),  # en revisión
    ({"labels": ("state:expired",)}, False),  # vencida
    ({"pr": 40, "merged": True}, False),
    ({"issue_state": "closed"}, False),
])
def test_which_tasks_hold_the_part(world: World, task: dict[str, Any], busy: bool) -> None:
    world.task(12, claimant="carla", **task)
    if task.get("labels"):
        world.as_user("ana").add_labels(12, ["state:expired"])
    result = correction(world)
    assert result.ok is not busy
    if busy:
        assert failed(result)["code"] == "E_CLAIM_SECTION_BUSY"


def test_the_same_person_only_gets_a_warning(world: World) -> None:
    assert correction(world, 20).ok
    second = correction(world, 21)
    assert second.ok and [w.details for w in second.warnings if w.code == "W_CLAIM_SECTION_SHARED"] == [
        {"section": "methods", "tasks": [20]}]


def test_a_part_added_later_passes_the_same_checks(world: World) -> None:
    """El marcador se reescribe con las partes actuales del Issue: REQ-TASK-85."""
    from aucove.domain.taskbody import render_task_body

    def declare(*sections: str) -> None:
        body = render_task_body({"summary": "Resumen.", "sections": list(sections), "plan_refs": [],
                                 "done": ["Hecho."]}, "es")
        world.as_user("bruno").update_issue(20, body=body)

    assert correction(world, by="bruno").ok
    world.task(12, claimant="ana", sections=("introduction",))
    declare("methods", "introduction")
    assert failed(world.run("claim", login="bruno", task=20, checkout=False))["details"]["claimed_by"] == "ana"
    declare("methods", "results")  # una propia, sin aceptar
    assert failed(world.run("claim", login="bruno", task=20, checkout=False))["details"]["own_sections"] == ["results"]
    declare("methods")
    assert world.run("claim", login="bruno", task=20, checkout=False).ok


# -- dos a la vez (REQ-TASK-84) -------------------------------------------------------------------


def on_another_computer(w: World, tmp: Path) -> World:
    """La misma forja desde otro clon: dos personas no comparten el candado local."""
    return World(repo=clone(w, tmp, "otro"), forge=w.forge, base_sha=w.base_sha, env=w.env)


def overtaken(w: World, tmp: Path) -> None:
    """Las tareas 20, de dario, y 21, de carla, que se reclama entera justo antes de que dario cree su ref."""
    other = on_another_computer(w, tmp)
    w.task(20, author="dario", accepted=False)
    w.task(21, author="carla")

    def carla(_state: object) -> None:
        result = other.run("claim", task=21, checkout=False)
        assert result.ok, result.error

    w.forge.faults.add(Fault("create_ref", "race", nth=1, race=carla))


def test_the_one_that_was_not_seen_stays(world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """carla pasa P6 y termina antes de que exista la ref de dario: no lo vio, así que se retira él."""
    slept: list[float] = []
    monkeypatch.setattr(claim_op, "_sleep", slept.append)
    overtaken(world, tmp_path)
    lost = failed(world.run("claim", login="dario", task=20, checkout=False))
    assert lost["code"] == "E_CLAIM_SECTION_BUSY" and lost["details"] == {
        "section": "methods", "tasks": [21], "claimed_by": "carla", "compensated": True}
    assert slept == [claim_op.RIVAL_WAIT_S] * (claim_op.RIVAL_POLLS - 1)
    assert world.forge.get_ref("task/20") is None and state(world, 21) == "claimed"
    assert not any("claim v1" in b for b in bodies(world, 20))  # el que se retira no comenta


def test_a_list_from_before_the_claim_is_read_again(world: World, tmp_path: Path,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    """GitHub puede responder con las refs de antes: sin la propia en la lista, no se decide nada."""
    slept: list[float] = []
    monkeypatch.setattr(claim_op, "_sleep", slept.append)
    overtaken(world, tmp_path)
    listed = type(world.forge).list_refs
    stale = [1]  # la primera lista de después de crear la ref 20 no la trae, ni la 21

    def late(self: Any, prefix: str, **kwargs: Any) -> Any:
        refs = listed(self, prefix, **kwargs)
        if stale and any(r.branch == "task/20" for r in refs):
            stale.pop()
            return []
        return refs

    monkeypatch.setattr(type(world.forge), "list_refs", late)
    lost = failed(world.run("claim", login="dario", task=20, checkout=False))
    assert lost["details"]["claimed_by"] == "carla" and not stale and len(slept) == claim_op.RIVAL_POLLS
    assert world.forge.get_ref("task/20") is None


def test_when_both_see_each_other_the_lower_number_stays(world: World, tmp_path: Path,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """Los dos pasan P6 antes de que exista ninguna ref, y ninguno mira hasta que existen las dos: queda
    el 20 y se retira el 21."""
    other = on_another_computer(world, tmp_path)
    world.task(20, author="dario", accepted=False)
    world.task(21, author="carla")
    both, loser_done = threading.Barrier(2, timeout=60), threading.Event()
    create = claim_op._create_ref

    def create_and_meet(*args: Any, **kwargs: Any) -> bool:
        both.wait()
        made = create(*args, **kwargs)
        both.wait()
        return made

    monkeypatch.setattr(claim_op, "_create_ref", create_and_meet)
    monkeypatch.setattr(claim_op, "_sleep", lambda _s: loser_done.wait(60))
    results: dict[int, Result] = {}

    def go(w: World, n: int, login: str, after: Callable[[], None]) -> None:
        try:
            results[n] = w.run("claim", login=login, task=n, checkout=False)
        finally:
            after()

    threads = [threading.Thread(target=go, args=(world, 20, "dario", lambda: None)),
               threading.Thread(target=go, args=(other, 21, "carla", loser_done.set))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(120)
    assert valid(results[20]).ok, results[20].error
    assert failed(results[21])["details"]["claimed_by"] == "dario"
    assert world.forge.get_ref("task/21") is None and state(world, 20) == "claimed"


def test_on_the_web_the_one_that_withdraws_stays_blocked(world: World, tmp_path: Path,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """En la web no se puede borrar la ref (REQ-TASK-22): repetir ``claim`` no se lo salta."""
    monkeypatch.setattr(claim_op, "_sleep", lambda _s: None)
    overtaken(world, tmp_path)
    web = {"CLAUDE_CODE_REMOTE": "true"}
    lost = failed(world.run("claim", login="dario", task=20, checkout=False, env=web))
    assert lost["details"]["compensated"] is False and world.forge.get_ref("task/20") is not None
    assert failed(world.run("claim", login="dario", task=20, checkout=False, env=web))["code"] == "E_CLAIM_SECTION_BUSY"


# -- liberar y vencer -----------------------------------------------------------------------------


def test_who_may_release_a_correction(world: World) -> None:
    assert correction(world).ok
    # bruno es el suplente, pero ni la parte ni la tarea son suyas
    assert failed(world.run("release", login="bruno", task=20))["code"] == "E_CLAIM_NOT_HELD"
    assert world.run("release", login="carla", task=20).ok
    (marker,) = [d for b in bodies(world, 20) for k, d in parse_markers(b) if k == "release"]
    assert (marker["released_by"], marker["previous_owner"]) == ("carla", "dario")
    assert state(world, 20) == "proposed"  # nunca se aceptó
    assert valid(world.run("claim", login="dario", task=20, checkout=False)).ok  # el reclamo nuevo vale
    assert anomalies(world, 20) == []


def test_the_owner_of_the_part_does_not_release_other_tasks(world: World) -> None:
    world.task(12, claimant="bruno", sections=("results",))
    assert failed(world.run("release", login="carla", task=12))["code"] == "E_CLAIM_NOT_HELD"


@pytest.fixture
def expired(world: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """La corrección de dario venció y carla ya trabaja en su parte."""
    monkeypatch.setattr(expire_claims, "WRITE_GAP_S", 0.0)
    add_claim(world, 20, login="dario", state="expired")
    world.task(20, author="dario", accepted=False, claimant="dario", labels=("state:expired",))
    world.as_user("ana").add_labels(20, ["state:expired"])
    world.task(21, author="carla")
    assert world.run("claim", task=21, checkout=False).ok
    return world


def test_it_expires_after_two_days(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(expire_claims, "WRITE_GAP_S", 0.0)
    world.task(12, claimant="bruno", sections=("results",))  # una tarea normal: sigue en 14 días
    assert correction(world).ok

    def expire(days: float) -> dict[str, Any]:
        world.forge.clock.set(NOW + days * DAY)
        data = valid(world.run("expire-claims", login="ana")).data
        assert data is not None and (data["threshold_days"], data["correction_threshold_days"]) == (14, 2)
        return {k: [e["task"] for e in data[k]] for k in ("warned", "expired")}

    assert expire(0.9) == {"warned": [], "expired": []}
    assert expire(1.1) == {"warned": [20], "expired": []}
    assert "vence en 1 día(s)" in bodies(world, 20)[-1] and "@carla" not in bodies(world, 20)[-1]
    assert expire(2.1) == {"warned": [], "expired": [20]}
    last = bodies(world, 20)[-1]
    assert "@dario @carla" in last and "@ana" not in last and "la parte queda libre" in last
    assert world.run("release", login="carla", task=20).ok  # o la libera, aunque ya no haga falta


def test_an_expired_correction_frees_the_part(expired: World) -> None:
    assert (state(expired, 20), state(expired, 21)) == ("expired", "claimed")
    busy = {"section": "methods", "tasks": [21], "claimed_by": "carla"}
    again = failed(expired.run("claim", login="dario", task=20, checkout=False))
    assert again["code"] == "E_CLAIM_SECTION_BUSY" and again["details"] == busy


def test_saving_keeps_the_work_and_does_not_renew(expired: World) -> None:
    (expired.repo.path / METHODS).write_text("% métodos, corregidos\n", encoding="utf-8")
    result = valid(expired.run("save", login="dario", message="Corrige una errata", ai_use=["none"]))
    assert result.ok and result.data["pushed"] is True, result.error  # type: ignore[index]
    assert "Corrige una errata" in message(expired.repo) and remote_head(expired.repo, "task/20") == expired.repo.git(
        "rev-parse", "HEAD").strip()
    (warning,) = [w for w in result.warnings if w.code == "W_CLAIM_NOT_RENEWED"]
    assert warning.details == {"task": 20, "section": "methods", "tasks": [21], "claimed_by": "carla"}
    assert "state:expired" in expired.forge.get_issue(20).labels  # type: ignore[union-attr]
    assert expired.run("release", login="ana", task=21).ok
    (expired.repo.path / METHODS).write_text("% métodos, corregidos otra vez\n", encoding="utf-8")
    renewed = expired.run("save", login="dario", message="Otra errata", ai_use=["none"])
    assert renewed.ok and "W_CLAIM_NOT_RENEWED" not in codes(renewed)
    assert "state:expired" not in expired.forge.get_issue(20).labels  # type: ignore[union-attr]


def test_submitting_an_expired_correction_is_refused(expired: World) -> None:
    result = expired.run("submit", login="dario", summary="Corrijo.", note={"done": "- Corregí."}, sign_off=True,
                         ai_use=["none"])
    assert failed(result)["code"] == "E_CLAIM_SECTION_BUSY"
    assert not expired.forge.list_pull_requests(state="all")


def test_late_activity_does_not_bring_it_back(expired: World) -> None:
    head = expired.forge.get_ref("task/20")
    assert head is not None
    expired.forge.seed_ref_activity("task/20", [RefActivity("push", "dario", NOW + DAY, head.sha, head.sha)])
    expired.forge.clock.set(NOW + 1.5 * DAY)
    data = valid(expired.run("expire-claims", login="ana")).data
    assert data is not None and data["unexpired"] == [] and {"task": 20, "reason": "section_busy"} in data["skipped"]
    assert state(expired, 20) == "expired"
    assert expired.run("release", login="ana", task=21).ok
    data = valid(expired.run("expire-claims", login="ana")).data
    assert data is not None and [e["task"] for e in data["unexpired"]] == [20]


def test_the_project_sets_the_deadline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(expire_claims, "WRITE_GAP_S", 0.0)
    w = new_world(tmp_path, extra_files={**WORKFLOW, "project.yaml": PROJECT + "limits:\n  correction_expiry_days: 10\n"})
    assert correction(w).ok
    for days, expected in ((6.9, []), (7.1, [20])):  # avisa expiry_warning_days (3) antes, no a la mitad
        w.forge.clock.set(NOW + days * DAY)
        data = w.run("expire-claims", login="ana").data
        assert data is not None and [e["task"] for e in data["warned"]] == expected


# -- lo que ve cada quien ---------------------------------------------------------------------------


def test_the_owner_is_told_in_the_context(world: World) -> None:
    assert correction(world).ok
    data = valid(world.context(refresh=True)).data
    assert data is not None
    (alert,) = [a for a in data["alerts"] if a["kind"] == "section_held"]
    assert alert["task"] == 20 and "@dario está corrigiendo `methods`, que es tuya" in alert["message"]
    for login in ("dario", "bruno"):
        other = world.context(login=login, refresh=True).data
        assert other is not None and not [a for a in other["alerts"] if a["kind"] == "section_held"]
    assert world.run("release", login="carla", task=20).ok
    after = world.context(refresh=True).data
    assert after is not None and not [a for a in after["alerts"] if a["kind"] == "section_held"]


def test_what_the_task_opens(world: World) -> None:
    add_claim(world, 20, login="dario")
    world.task(20, author="dario", accepted=False, claimant="dario")
    data = world.context(login="dario", refresh=True).data
    assert data is not None and data["current"]["allowed_paths"] == ["sections/methods/**", "memory/decisions/*.md"]
    Store(world.repo.path).write_identity(IdentityCache("dario", 1000, "2099-01-01T00:00:00Z"), token_fp=None)
    checked = valid(world.run("check-path", login="dario", paths=[METHODS, "sections/results/results.tex"])).data
    assert checked is not None
    mine, other = checked["results"]
    assert (mine["allowed"], mine["owner"]) == (True, "carla") and "la aprobación de esa persona" in mine["reason"]
    assert (other["allowed"], other["reason_code"]) == (False, "E_PERM_OUTSIDE_TASK")


# -- la revisión -----------------------------------------------------------------------------------


def reviewed(w: World, *, by: str = "dario") -> str:
    """El PR 40 de una corrección de ``by`` que toca ``methods``, con la entrega recién hecha."""
    head = w.task(20, author=by, accepted=False, claimant=by)["head"]
    assert head is not None
    w.forge.seed_pull_request(files=[ChangedFile(METHODS, "modified")], number=40, head_branch="task/20", head_sha=head,
                              author=by, created_at=NOW - timedelta(minutes=200))
    return head


def test_the_owner_approves_and_the_lead_merges(world: World) -> None:
    head = reviewed(world)
    shown = valid(world.run("review.show", pr=40)).data
    assert shown is not None and shown["approval"]["required_from"] == ["ana", "bruno", "carla"]
    assert [a["action"] for a in shown["human_actions"]] == ["approve", "request_changes"]
    assert shown["scope_violations"] == []
    listed = valid(world.run("review.list")).data
    assert listed is not None and [(r["pr"], r["role_in_review"]) for r in listed["reviews"]] == [(40, "owner")]
    typed = Typed()
    result = valid(human(world, "review.approve", typed, login="carla", pr=40))
    assert result.ok and result.data["role_in_review"] == "owner"  # type: ignore[index]
    assert "Apruebas el cambio en tu parte: methods." in typed.seen[0][2] and "integra en la web" not in typed.seen[0][2]
    from aucove.ops.reviews import render_decision
    assert "por tu parte" in render_decision(result, translator("es"))
    after = world.run("review.show", login="ana", pr=40).data
    assert after is not None and after["approval"]["required_from"] == ["ana", "bruno"]
    assert human(world, "review.approve", login="ana", pr=40).data["role_in_review"] == "approver"  # type: ignore[index]
    done = world.run("review.show", login="ana", pr=40).data
    assert done is not None and (done["approval"]["satisfied"], done["approval"]["required_from"]) == (True, [])
    task = world.run("status", login="ana", task=20).data["tasks"][0]  # type: ignore[index]
    assert task["pr"]["review"] == "approved" and world.forge.get_pull_request(40).head_sha == head  # type: ignore[union-attr]


def test_when_only_the_owner_is_missing_they_are_asked(world: World) -> None:
    head = reviewed(world)
    world.forge.seed_review(40, author="ana", state="APPROVED", commit_sha=head, submitted_at=NOW)
    late = NOW + 150 * timedelta(hours=1)
    result = valid(world.run("status", login="dario", now=late))
    pr = result.data["tasks"][0]["pr"]  # type: ignore[index]
    assert (pr["review"], pr["review_overdue"], pr["ask_review_from"]) == ("pending", True, "carla")
    assert "  Pide la revisión a @carla." in status.render_text(result, translator("es")).splitlines()
    world.forge.seed_review(40, author="carla", state="APPROVED", commit_sha=head, submitted_at=NOW)
    pr = world.run("status", login="dario", now=late).data["tasks"][0]["pr"]  # type: ignore[index]
    assert (pr["review"], pr["ask_review_from"]) == ("approved", None)


# -- proponer y dejar anotado ------------------------------------------------------------------------


def propose(w: World, *, by: str = "dario", sections: tuple[str, ...] = ("methods",), **kwargs: object) -> Result:
    return valid(w.run("task.propose", login=by, title="Corregir la ecuación 3", sections=list(sections),
                       body="El signo está al revés.", done=["La ecuación 3 coincide con el apéndice."], **kwargs))


def test_a_proposed_correction_can_be_claimed_next(world: World) -> None:
    result = propose(world)
    assert result.ok and result.data["next"] == ["claim"]  # type: ignore[index]
    assert propose(world).data["next"] == ["claim"]  # type: ignore[index]  # la misma, ya creada
    number = result.data["task"]["number"]  # type: ignore[index]
    assert world.run("claim", login="dario", task=number, checkout=False).ok
    assert "next" not in propose(world, by="carla").data  # type: ignore[operator]  # su parte: espera la aceptación


def test_leaving_it_in_the_task_of_whoever_works_there(world: World) -> None:
    world.task(12, claimant="carla", sections=("methods",), title="Ampliar el muestreo")
    before = len(world.forge.list_issues(labels=["task"], state="all"))
    plan = propose(world, note_in=12, dry_run=True)
    assert [e["target"] for e in plan.data["plan"]] == ["issue#12"]  # type: ignore[index]
    result = propose(world, note_in=12)
    assert result.ok and result.data["created"] is True, result.error  # type: ignore[index]
    assert result.data["task"]["number"] == 12 and result.data["note_url"]  # type: ignore[index]
    note = bodies(world, 12)[-1]
    assert note.startswith("@carla: @dario propone un cambio en `methods`") and "**Corregir la ecuación 3**" in note
    assert "- La ecuación 3 coincide con el apéndice." in note
    assert len(world.forge.list_issues(labels=["task"], state="all")) == before  # no crea otra tarea
    again = propose(world, note_in=12)
    assert again.data["created"] is False and again.data["note_url"] == result.data["note_url"]  # type: ignore[index]


@pytest.mark.parametrize(("by", "sections", "n", "expected"), [
    ("dario", ("results",), 12, ("E_VALIDATION_INPUT", {"errors": [{"param": "note_in", "reason": "no_common_section"}]})),
    ("carla", ("methods",), 12, ("E_VALIDATION_INPUT", {"errors": [{"param": "note_in", "reason": "own_task"}]})),
    ("dario", ("methods",), 13, ("E_STATE_INVALID_TRANSITION", {"task": 13, "state": "open"})),
    ("dario", ("methods",), 99, ("E_STATE_NOT_A_TASK", {"task": 99})),
])
def test_where_a_note_makes_sense(world: World, by: str, sections: tuple[str, ...], n: int,
                                  expected: tuple[str, dict[str, Any]]) -> None:
    world.task(12, claimant="carla")
    world.task(13)
    found = failed(propose(world, by=by, sections=sections, note_in=n))
    assert (found["code"], found["details"]) == expected


def test_the_cache_keeps_who_corrects(world: World) -> None:
    """Sin red, ``status`` sigue marcando el vencimiento de una corrección (el tablero en caché)."""
    assert correction(world).ok
    assert world.run("status", login="dario").ok
    world.forge.faults.add(Fault("list_issues", "unreachable"))
    offline = world.run("status", login="dario", now=NOW + 1.5 * DAY)
    assert offline.ok and "W_CLAIM_EXPIRING" in codes(offline)
    assert Store(world.repo.path).task(20) is not None
