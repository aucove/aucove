# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Una parte, una persona a la vez: lo que se responde cuando ya hay alguien (04-tareas P6; 00-marco D-74).

La regla es ``domain.tasks.busy_section``. ``claim`` y ``submit`` fallan con ``busy_error``;
``save`` guarda el trabajo igual y lo avisa con los mismos ``details`` (REQ-TASK-85).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..domain.text import same_login
from .result import OpError

if TYPE_CHECKING:
    from ..domain.tasks import Authz, Hold

__all__ = ["busy_error", "hold_details"]


def hold_details(hold: Hold) -> dict[str, object]:
    """Qué parte está ocupada, en qué tareas y quién la tiene."""
    return {"section": hold.section, "tasks": list(hold.tasks), "claimed_by": hold.claimed_by}


def busy_error(hold: Hold, authz: Authz, me: str, **details: object) -> OpError:
    """``E_CLAIM_SECTION_BUSY`` con lo que se puede hacer en ``data.options``.

    El dueño de la parte puede liberar la corrección que la ocupa (``release``); a los demás les
    queda dejar la suya anotada en esa tarea (``note``: ``task propose --note-in``). ``wait`` vale
    siempre.
    """
    own = same_login(authz.section_owner.get(hold.section), me)
    return OpError("E_CLAIM_SECTION_BUSY", details={**hold_details(hold), **details},
                   data={"options": ["release" if own else "note", "wait"]})
