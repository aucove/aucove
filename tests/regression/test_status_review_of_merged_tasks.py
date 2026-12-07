# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""La revisión de una tarea integrada en ``status`` y ``get_status`` (issue #40; 05 §9.6).

``status`` deriva las tareas integradas con lo leído en bloque, sin las revisiones de su PR, y
``derive_state`` fijaba ``approved=True`` en la rama ``merged`` (04-tareas §1.5). Así, toda tarea
integrada salía con ``review: approved``, aunque su PR no tuviera ninguna aprobación: en
``mode: individual``, donde nadie revisa (04-tareas REQ-TASK-80), y con el perfil ``advisory``, que
deja integrar sin aprobación. Ahora ``derive_state`` no evalúa la aprobación de una tarea integrada
(REQ-TASK-6), y su ``review`` es ``unknown``, como su CI; con ``mode: individual``, ``none``.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from aucove.forge.fake import Fault
from aucove.i18n import translator
from aucove.ops.status import render_text
from tests.board_world import NOW, at, new_world
from tests.unit.test_op_context import PROJECT_INDIVIDUAL, SOLO_ROLES
from tests.unit.test_op_status import envelope, tasks_of


def test_individual_mode_says_nobody_reviewed(tmp_path: Path) -> None:
    """El caso del issue: integrada con «Squash and merge», sin que nadie la revisara."""
    w = new_world(tmp_path, extra_files={"project.yaml": PROJECT_INDIVIDUAL, "roles.yaml": SOLO_ROLES},
                  viewer="ana", profile="advisory")
    w.task(24, author="ana", claimant="ana", pr=25, merged=True, merged_at=at(-120), title="Resultados",
           accepter="ana")
    result = w.run("status", login="ana")
    envelope(result)
    assert tasks_of(result)[24]["pr"]["review"] == "none"  # type: ignore[index]
    assert "(PR #25: CI unknown, revisión none)" in render_text(result, translator("es"))


def test_group_mode_does_not_claim_an_approval(tmp_path: Path) -> None:
    w = new_world(tmp_path, profile="advisory")
    w.task(13, claimant="bruno", sections=("results",), pr=50, title="Abierta")
    w.task(14, claimant="carla", pr=51, merged=True, merged_at=at(-120), title="Sin revisar")
    w.task(17, claimant="carla", pr=53, merged=True, merged_at=at(-60), title="Aprobada")
    w.forge.seed_review(50, author="ana", state="APPROVED", submitted_at=at(-90))
    w.forge.seed_review(53, author="ana", state="APPROVED", submitted_at=at(-90))
    result = w.run("status")
    envelope(result)
    review = {n: t["pr"]["review"] for n, t in tasks_of(result).items() if t["pr"] is not None}  # type: ignore[index]
    # La 17 tiene una aprobación, pero status no lee las revisiones de un PR integrado:
    # dice que no lo sabe, en vez de afirmar algo que no leyó. El PR abierto sí se evalúa.
    assert review == {13: "approved", 14: "unknown", 17: "unknown"}

    w.forge.faults.add(Fault("list_issues", "unreachable"))
    cached = w.run("status", now=NOW + timedelta(minutes=30))
    assert cached.data["source"] == "cache"  # type: ignore[index]
    assert tasks_of(cached)[14]["pr"]["review"] == "unknown"  # type: ignore[index]
