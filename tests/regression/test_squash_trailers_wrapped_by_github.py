# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Los trailers del commit de squash cuando GitHub parte sus líneas a 72 columnas (issue #47).

Al integrar con «Squash and merge», GitHub parte las líneas largas de la descripción del PR. Un
``Signed-off-by`` con nombre y correo noreply suele pasar de 72 columnas, y su correo queda solo en la
línea siguiente. ``parse_trailers`` rechazaba entonces el párrafo entero: para aucove, el commit no
tenía ``Task``, ``AI-Use``, ``Assisted-by`` ni ``Signed-off-by``. En un proyecto se perdieron así los de
17 de 18 integraciones, y la auditoría lo informaba en un check que termina en verde.

Ahora el analizador deshace ese corte (REQ-TRACE-30), también en los commits que ya están en la
historia, y la auditoría comenta en el PR lo que un commit integrado perdió de verdad (REQ-TRACE-41).
"""

from __future__ import annotations

import string
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aucove.domain.trailers import AI_USES, KNOWN_TOOLS, Entry, parse_trailers, trailer_block, validate_trailers
from aucove.ops.prbody import PR_META_BEGIN, PR_META_END, parse_pr_meta
from tests.board_world import World, at, new_world
from tests.conftest import roles_fixture
from tests.github_squash import WIDTH, github_wrap, squash_message
from tests.unit.test_ci_audit import comments_with_marker, merged_pr, run_all, squash, traced_squash
from tests.unit.test_rule_traceability import NOTE, body, note

LONG = ("Carla Patricia Soto Hernández", "123+carla@users.noreply.github.com")
SIGN_OFF = "Signed-off-by: María Hernández Ramírez <12345678+maria-hernandez@users.noreply.github.com>"
BLOCK = f"Task: #12\nSection: methods\nAI-Use: drafting\nAssisted-by: claude-code:claude-opus-5-5\n{SIGN_OFF}\n"


def test_the_case_of_the_issue_keeps_every_trailer() -> None:
    message = squash_message("Tarea 12", 20, f"## Resumen\n\nAlgo.\n\n{BLOCK}")
    assert "\nSigned-off-by: María Hernández Ramírez\n<12345678+" in message  # como lo deja GitHub
    t = parse_trailers(message)
    assert (t.task, t.sections, t.ai_use) == (12, ("methods",), ("drafting",))
    assert t.assisted == (("claude-code", "claude-opus-5-5"),)
    assert t.signed_off == (SIGN_OFF.partition(": ")[2],)
    assert validate_trailers(message, "squash-commit", task=12).problems == ()


@pytest.mark.parametrize("line", [
    "AI-Use: ideation, literature, drafting, editing, translation, code, analysis, figures, review",
    "Section: " + "parte-" * 11 + "larga",
    "Assisted-by: claude-code:arn:aws:bedrock:us-east-1:123456789012:inference-profile/us.anthropic.claude-opus-5-5",
])
def test_any_long_trailer_is_joined(line: str) -> None:
    key = line.partition(":")[0]
    lines = [x for x in BLOCK.splitlines() if not x.startswith(key + ":")]
    lines.insert({"Section": 1, "AI-Use": 2, "Assisted-by": 3}[key], line)
    message = "\n".join(lines)
    wrapped = github_wrap(message)
    assert wrapped.count("\n") == message.count("\n") + 2  # se partieron esta línea y la firma
    assert parse_trailers("Asunto\n\n" + wrapped) == parse_trailers("Asunto\n\n" + message)
    assert validate_trailers("Asunto\n\n" + wrapped, "squash-commit", task=12).problems == ()


@pytest.mark.parametrize("tail", [
    "y una línea que sí cabía",  # la firma corta no llena las 72 columnas: no es un corte
    "Texto que alguien agregó a mano debajo de los trailers al integrar, en una línea muy larga de verdad",
])
def test_text_added_by_hand_is_not_a_trailer(tail: str) -> None:
    short = BLOCK.replace(SIGN_OFF, "Signed-off-by: Ana <7+ana@users.noreply.github.com>")
    assert parse_trailers(f"Asunto\n\n{short}{tail}\n").task is None
    whole = f"Asunto\n\n{BLOCK}{tail}\n"  # la firma entera pasa de 72: el mensaje no pasó por el corte
    assert parse_trailers(whole).task is None


_WORD = st.text(string.ascii_letters + "áéíóúñÁÉÑ.'-", min_size=1, max_size=14)
_SLUG = st.from_regex(r"[a-z0-9]{1,12}(-[a-z0-9]{1,12}){0,6}", fullmatch=True)
_MODEL = st.text(string.ascii_letters + string.digits + "._-:@/+", min_size=1, max_size=128)
_USES = st.lists(st.sampled_from([u for u in AI_USES if u not in ("none", "undeclared")]), min_size=1, unique=True)


@given(name=st.lists(_WORD, min_size=1, max_size=9), login=_SLUG, sections=st.lists(_SLUG, max_size=4, unique=True),
       uses=_USES, assisted=st.lists(st.tuples(st.sampled_from(sorted(KNOWN_TOOLS)), _MODEL), min_size=1, max_size=3))
def test_the_wrap_never_changes_what_is_read(name: list[str], login: str, sections: list[str], uses: list[str],
                                             assisted: list[tuple[str, str]]) -> None:
    """Con cualquier nombre, parte, uso y modelo, se lee lo mismo del cuerpo del PR y del squash."""
    ordered = tuple(u for u in AI_USES if u in uses)
    block = trailer_block(task=12, sections=sections, ai_use=ordered,
                          assisted=[Entry(tool, model, "declared", "declared") for tool, model in assisted])
    text = f"Resumen.\n\n{block}Signed-off-by: {' '.join(name)} <1+{login}@users.noreply.github.com>"
    wrapped = github_wrap(text)
    assert all(len(line) <= WIDTH or " " not in line for line in wrapped.split("\n"))
    assert parse_trailers("Asunto\n\n" + wrapped) == parse_trailers("Asunto\n\n" + text)
    assert parse_trailers("Asunto\n\n" + wrapped).task == 12


def test_the_pr_meta_block_arrives_whole() -> None:
    """GitHub no parte los bloques de código: las líneas largas del ``pr-meta`` llegan enteras."""
    text = body(signer=LONG, sections=[f"parte-numero-{n}" for n in range(6)])
    block = text[text.index(PR_META_BEGIN):text.index(PR_META_END)]
    assert any(len(line) > WIDTH and " " in line for line in block.split("\n"))
    message = squash_message("Tarea 12", 20, text)
    assert block in message and f"\n<{LONG[1]}>" in message  # se partió la firma, no el bloque
    assert parse_pr_meta(message) == parse_pr_meta(text) and parse_pr_meta(text)[1] is None


# -- la auditoría (REQ-TRACE-41) -------------------------------------------------------------------


FILES = ["sections/methods/x.tex", NOTE]


def _merged(w: World, sha: str) -> None:
    w.task(12, claimant="carla", sections=("methods",))
    merged_pr(w, 20, task=12, author="carla", sha=sha, files=FILES, reviews=[("bruno", "APPROVED", at(-20))])


def test_a_wrapped_squash_has_nothing_to_report(tmp_path: Path) -> None:
    """La integración del issue, de punta a punta: la auditoría no encuentra nada que falte."""
    roles = roles_fixture("basic")
    assert roles.count("Carla Soto") == 1
    w = new_world(tmp_path, extra_files={"roles.yaml": roles.replace("Carla Soto", LONG[0])})
    sha = traced_squash(w, {"sections/methods/x.tex": "% x\n"}, signer=LONG)
    assert f"\nSigned-off-by: {LONG[0]}\n<{LONG[1]}>" in w.repo.git("log", "-1", "--format=%B", sha)
    _merged(w, sha)
    code, lines = run_all(w, w.base_sha, sha)
    assert code == 0 and lines == [f"merge_audit=compliant sha={sha} pr=20"]
    assert comments_with_marker(w.forge, 20) == []


def test_what_a_merge_really_lost_is_noted_once_on_the_pr(tmp_path: Path) -> None:
    """Quien integra cambió el mensaje: se ve en el PR, sin etiqueta y sin repetirse."""
    w = new_world(tmp_path)
    sha = squash(w, {"sections/methods/x.tex": "% x\n", NOTE: note()}, message="Tarea 12 (#20)\n\nTexto a mano.")
    _merged(w, sha)
    for _ in range(2):
        code, lines = run_all(w, w.base_sha, sha)
        assert code == 0 and lines[0] == f"merge_audit=compliant sha={sha} pr=20"
    [comment] = comments_with_marker(w.forge, 20)
    assert "Al integrar este PR se perdieron datos" in comment and sha[:12] in comment
    assert "`Task`" in comment and "`AI-Use`" in comment and "`Signed-off-by`" in comment
    assert "deja el mensaje como lo propone GitHub" in comment
    pull = w.forge.get_pull_request(20)
    assert pull is not None and pull.labels == ()
