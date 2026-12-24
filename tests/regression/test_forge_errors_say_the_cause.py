# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Los errores de la forja dicen la causa (05 §12.3, 08-forja REQ-FORGE-75).

Del 17 al 23/12/2026, la prueba nocturna falló porque una cuenta dejó de tener el correo verificado:
GitHub no dejaba abrir Issues ni PR. Con el mismo problema, ``submit`` decía «Pide al responsable
acceso de escritura», ``task propose``, «respuesta no prevista», y un push rechazado, que git no tenía
la sesión de GitHub: el sobre no llevaba lo que respondió GitHub. Tampoco llevaba ``retry_after_s``,
que la sugerencia del límite de uso manda a mirar.
"""

from __future__ import annotations

import json
import subprocess
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from aucove.config.schemas import validate_result
from aucove.domain.errors import exit_code
from aucove.forge.base import ForgeError, ForgeValidationError, NoCommitsBetween, RateLimited
from aucove.forge.fake import Fault, FakeForge
from aucove.ops.registry import forge_error_code
from aucove.ops.result import Result
from aucove.vcs.git import Git
from tests.board_world import NOW, World, new_world
from tests.submit_world import LEAD, claimed
from tests.task_world import remote_head

VERIFY_EMAIL = "At least one email address must be verified to do that."
SETTINGS = "https://github.com/settings/emails"
AI = {"ai_use": ["drafting"], "ai_tool": "claude-code", "ai_model": "claude-opus-5-5"}
PROPOSAL: dict[str, Any] = {"title": "Nueva", "sections": ["methods"], "body": "Medir.", "done": ["Hecho."]}


def envelope(result: Result) -> dict[str, Any]:
    env = result.to_dict()
    assert validate_result(env) == [], json.dumps(env, ensure_ascii=False, indent=1)
    return env


def codes(result: Result) -> list[str]:
    return [w.code for w in result.warnings]


def _edit(w: World) -> None:
    target = w.repo.path / "sections/introduction/introduction.tex"
    target.write_text(target.read_text(encoding="utf-8") + "\nUna oración nueva.\n", encoding="utf-8")


@pytest.fixture
def world(tmp_path: Path) -> World:
    w = new_world(tmp_path)
    w.task(11, title="Describir el muestreo", plan_refs=["RQ-1"])
    return w


# -- correo sin verificar -------------------------------------------------------------------


@pytest.mark.parametrize(("lang", "says"), [("es", "correo verificado"), ("en", "verified email address")])
def test_propose_says_that_the_email_is_not_verified(world: World, lang: str, says: str) -> None:
    world.forge.faults.add(Fault("create_issue", "email_unverified"))
    result = world.run("task.propose", lang=lang, **PROPOSAL)
    error = envelope(result)["error"]
    assert (error["code"], error["retryable"]) == ("E_AUTH_EMAIL_UNVERIFIED", False)
    assert says in error["message"] and SETTINGS in error["hint"]
    assert exit_code(False, error["code"]) == 5  # el área AUTH
    assert error["details"] == {
        "kind": "email_unverified", "status": 403,
        "message": {"trust": "untrusted", "source": "forge", "text": VERIFY_EMAIL, "truncated": False}}
    world.forge.faults.clear()  # verificó su correo: basta con repetir
    assert world.run("task.propose", **PROPOSAL).ok


def test_submit_says_it_and_can_be_repeated(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    _edit(w)
    args: dict[str, Any] = {"summary": "Redacté la introducción.", "note": {"done": "- Redacté la introducción."},
                            "sign_off": True, "compile": False, **AI}
    w.forge.faults.add(Fault("create_pull_request", "email_unverified"))
    env = envelope(w.run("submit", login=LEAD, **args))
    assert env["error"]["code"] == "E_AUTH_EMAIL_UNVERIFIED" and env["data"]["failed_step"] == "find_or_create_pr"
    assert w.forge.list_pull_requests(state="all") == []
    w.forge.faults.clear()
    again = w.run("submit", login=LEAD, **args)
    assert again.ok and again.data["pr"]["created"] is True, again.error  # type: ignore[index]


def test_claim_warns_before_the_person_starts_working(world: World) -> None:
    """REQ-OPS-25: el reclamo queda hecho, pero el comentario no, y repetir sin verificar no lo arregla."""
    world.forge.faults.add(Fault("create_comment", "email_unverified"))
    result = world.run("claim", task=11, checkout=False)
    env = envelope(result)
    assert result.ok and world.forge.get_ref("task/11") is not None
    (cause,) = [w for w in env["warnings"] if w["code"] == "W_AUTH_EMAIL_UNVERIFIED"]
    assert SETTINGS in cause["message"]
    assert codes(result).index("W_AUTH_EMAIL_UNVERIFIED") < codes(result).index("W_FORGE_REFLECTION_FAILED")
    world.forge.faults.clear()
    again = world.run("claim", task=11, checkout=False)
    assert again.ok and not {"W_AUTH_EMAIL_UNVERIFIED", "W_FORGE_REFLECTION_FAILED"} & set(codes(again))
    assert len(world.forge.list_comments(11)) == 1


def _reject_pushes(monkeypatch: pytest.MonkeyPatch, stderr: bytes) -> None:
    real = Git.run

    def run(self: Git, *args: str, **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        if args[:1] == ("push",):
            return subprocess.CompletedProcess(args, 128, b"", stderr)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Git, "run", run)


@pytest.mark.parametrize(("remote", "code", "details"), [
    (b"remote: You must verify your email address.\nremote: See https://github.com/settings/emails.\n",
     "E_AUTH_EMAIL_UNVERIFIED", {"kind": "email_unverified"}),
    (b"remote: Permission to lab/x.git denied to ana.\n", "E_FORGE_PUSH_REJECTED", {"reason": "permission"}),
])
def test_save_tells_a_rejected_push_apart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, remote: bytes, code: str,
                                          details: dict[str, str]) -> None:
    """Los dos llegan con un 403. El trabajo queda en un commit local: al repetir, solo falta subirlo."""
    w = claimed(tmp_path)
    _edit(w)
    with monkeypatch.context() as patch:
        _reject_pushes(patch, remote + b"fatal: unable to access 'https://github.com/lab/x.git/': "
                                       b"The requested URL returned error: 403\n")
        env = envelope(w.run("save", login=LEAD, message="Agrega una oración", **AI))
    assert (env["error"]["code"], env["error"]["details"]) == (code, details)
    assert env["data"]["failed_step"] == "push"
    again = w.run("save", login=LEAD, message="Agrega una oración", **AI)
    assert again.ok and remote_head(w.repo, "task/11") == w.repo.head(), again.error


def test_another_failure_does_not_blame_the_email(world: World) -> None:
    world.forge.faults.add(Fault("create_comment", "http_403"))
    result = world.run("claim", task=11, checkout=False)
    assert "W_FORGE_REFLECTION_FAILED" in codes(result) and "W_AUTH_EMAIL_UNVERIFIED" not in codes(result)


# -- lo que respondió la forja ----------------------------------------------------------------


@pytest.mark.parametrize(("fault", "code", "reason", "text"), [
    ("http_422", "E_FORGE_UNEXPECTED", "validation", "Validation Failed"),
    ("http_403", "E_AUTH_INSUFFICIENT_SCOPE", None, "Resource not accessible by personal access token"),
])
def test_a_rejection_carries_what_the_forge_answered(world: World, fault: str, code: str, reason: str | None,
                                                     text: str) -> None:
    world.forge.faults.add(Fault("create_issue", fault))  # type: ignore[arg-type]
    error = envelope(world.run("task.propose", **PROPOSAL))["error"]
    assert error["code"] == code and error["details"].get("reason") == reason
    assert error["details"]["message"] == {"trust": "untrusted", "source": "forge", "text": text, "truncated": False}


def test_the_two_kinds_of_an_unexpected_response_are_told_apart() -> None:
    for exc in (ForgeValidationError("x", http_status=422), NoCommitsBetween("x", http_status=422)):
        code, details = forge_error_code(exc)
        assert code == "E_FORGE_UNEXPECTED" and details["reason"] == exc.kind


@pytest.mark.parametrize("fault", ["http_401", "http_404", "http_5xx", "unreachable"])
def test_the_other_failures_do_not_carry_it(world: World, fault: str) -> None:
    """Su código ya dice qué pasó."""
    world.forge.faults.add(Fault("create_issue", fault))  # type: ignore[arg-type]
    result = world.run("task.propose", **PROPOSAL)
    assert result.error is not None and "message" not in (result.error.details or {})


def test_what_the_forge_answers_is_sanitized_and_bounded(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-OPS-37 y REQ-OPS-38: no lo escribió el núcleo."""

    def reject(*_: object, **__: object) -> None:
        raise ForgeValidationError("mal\u200b <!-- oculto -->" + "x" * 900, http_status=422)

    monkeypatch.setattr(FakeForge, "create_issue", reject)
    result = world.run("task.propose", **PROPOSAL)
    message = envelope(result)["error"]["details"]["message"]
    assert message["text"].startswith("mal xxx") and "oculto" not in message["text"]
    assert len(message["text"]) == 500 and message["truncated"] is True and message["sanitized"] is True
    (warning,) = [w for w in result.warnings if w.code == "W_VALIDATION_UNTRUSTED_SANITIZED"]
    assert warning.details is not None and warning.details["sources"] == ["forge"]


def test_what_the_forge_answers_never_shows_a_token() -> None:
    """10-seguridad REQ-SEC-31."""
    exc = ForgeValidationError("a github_pat_TESTTOKEN_1 b ghp_secret, (gho_x) roughs_x", http_status=422)
    message = forge_error_code(exc)[1]["message"]
    assert isinstance(message, dict) and message["text"] == "a *** b ***, (***) roughs_x"


# -- límite de uso ----------------------------------------------------------------------------


def test_a_rate_limit_says_how_long_to_wait(world: World) -> None:
    """REQ-OPS-19: la sugerencia manda a ``details.retry_after_s``, que nadie llenaba."""
    world.forge.faults.add(Fault("create_issue", "rate_limit_primary"))
    error = envelope(world.run("task.propose", **PROPOSAL))["error"]
    assert (error["code"], error["retryable"]) == ("E_FORGE_RATE_LIMITED", True)
    assert "details.retry_after_s" in error["hint"] and error["details"]["retry_after_s"] == 3600


@pytest.mark.parametrize(("wait", "expected"), [(-5.0, 60), (12.0, 60), (90.2, 91)])
def test_the_wait_is_at_least_a_minute(wait: float, expected: int) -> None:
    exc: ForgeError = RateLimited("x", reset_at=NOW + timedelta(seconds=wait), http_status=403)
    assert forge_error_code(exc, now=NOW)[1]["retry_after_s"] == expected
