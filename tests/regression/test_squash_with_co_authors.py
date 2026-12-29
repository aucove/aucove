# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Los trailers del commit de squash cuando el PR tiene commits de más de una cuenta.

GitHub acredita entonces a las otras: agrega al final del mensaje una línea de guiones y, debajo, un
``Co-authored-by`` por cada una. El analizador unía el párrafo de los coautores con el anterior, pero el
anterior es esa línea y no el de los trailers: para aucove, el commit no tenía ``Task``, ``Section``,
``AI-Use`` ni ``Signed-off-by``, y la auditoría comentaba en el PR que se habían perdido. Salió en la
primera corrección real (29/12/2026), y pasa en todo traspaso, porque la rama conserva los commits de
quien tenía la tarea. Ahora se salta la línea (REQ-TRACE-30), también en los commits ya integrados.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from aucove.domain.trailers import parse_trailers, validate_trailers
from tests.board_world import at, new_world
from tests.github_squash import SEPARATOR, squash_message
from tests.unit.test_ci_audit import comments_with_marker, merged_pr, run_all, traced_squash
from tests.unit.test_rule_traceability import NOTE

SIGN_OFF = "Carla Soto <123+carla@users.noreply.github.com>"
BLOCK = f"Task: #12\nSection: methods\nAI-Use: drafting\nAssisted-by: claude-code:claude-opus-5-5\nSigned-off-by: {SIGN_OFF}\n"
OTHER = "Dario Luna <456+dario@users.noreply.github.com>"
THIRD = "Ana López <7+ana@users.noreply.github.com>"


@pytest.mark.parametrize("co_authors", [(OTHER,), (OTHER, THIRD), ("Claude <noreply@anthropic.com>",)])
def test_the_co_authors_do_not_hide_the_trailers(co_authors: tuple[str, ...]) -> None:
    message = squash_message("Tarea 12", 20, f"## Resumen\n\nAlgo.\n\n{BLOCK}", co_authors)
    assert f"\n\n{SEPARATOR}\n\nCo-authored-by: {co_authors[0]}" in message
    t = parse_trailers(message)
    assert (t.task, t.sections, t.ai_use) == (12, ("methods",), ("drafting",))
    assert t.assisted == (("claude-code", "claude-opus-5-5"),) and t.signed_off == (SIGN_OFF,)
    assert t.co_authors == tuple(who.partition("<")[2].rstrip(">") for who in co_authors)
    assert validate_trailers(message, "squash-commit", task=12).problems == ()


def test_a_wrapped_block_with_co_authors() -> None:
    """Los dos cambios de GitHub a la vez: la firma partida a 72 columnas y los coautores."""
    long = "María Hernández Ramírez <12345678+maria-hernandez@users.noreply.github.com>"
    message = squash_message("Tarea 12", 20, BLOCK.replace(SIGN_OFF, long), [OTHER])
    assert "\nSigned-off-by: María Hernández Ramírez\n<12345678+" in message
    t = parse_trailers(message)
    assert t.task == 12 and t.signed_off == (long,) and t.co_authors == ("456+dario@users.noreply.github.com",)


@pytest.mark.parametrize("body", [
    "Un texto que no es de trailers.",  # la línea de guiones no convierte en trailers lo que hay antes
    f"Task: #12\nuna línea suelta\n\n{SEPARATOR}\n\nMás texto.",
])
def test_the_separator_alone_adds_nothing(body: str) -> None:
    t = parse_trailers(squash_message("Tarea 12", 20, body, [OTHER]))
    assert t.task is None and t.co_authors == ("456+dario@users.noreply.github.com",)


def test_the_title_is_never_the_block() -> None:
    """Un PR sin descripción: antes de los coautores solo está el título, aunque parezca un trailer."""
    assert parse_trailers(f"Task: #9\n\n{SEPARATOR}\n\nCo-authored-by: {OTHER}\n").task is None


def test_the_audit_reports_nothing_lost(tmp_path: Path) -> None:
    """La integración de un traspaso, de punta a punta: ni comentario ni anotaciones."""
    w = new_world(tmp_path)
    w.task(12, claimant="carla", sections=("methods",))
    sha = traced_squash(w, {"sections/methods/x.tex": "% x\n"}, co_authors=[OTHER])
    assert f"{SEPARATOR}\n\nCo-authored-by: {OTHER}" in w.repo.git("log", "-1", "--format=%B", sha)
    merged_pr(w, 20, task=12, author="carla", sha=sha, files=["sections/methods/x.tex", NOTE],
              reviews=[("bruno", "APPROVED", at(-20))])
    code, lines = run_all(w, w.base_sha, sha)
    assert code == 0 and lines == [f"merge_audit=compliant sha={sha} pr=20"]
    assert comments_with_marker(w.forge, 20) == []
