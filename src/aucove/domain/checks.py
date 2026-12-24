# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Checks requeridos de la rama base (06-permisos REQ-PERM-34; 09-ci REQ-CI-9).

Una sola constante, compartida por ``init``, ``doctor`` y los workflows de la plantilla (una
prueba compara los nombres de sus jobs): ``aucove/build`` y ``aucove/validate``; con
``format: latex``, desde H3, ``aucove/editor-review`` (00-marco D-56), y ``aucove/owner-review``
si la base tiene el workflow que lo publica (D-74). Exigirlo sin ese workflow dejaría todos los
PR esperando un check que nunca llega.
"""

from __future__ import annotations

from typing import Final

from .. import _meta

__all__ = [
    "BUILD",
    "EDITOR_REVIEW",
    "EDITOR_REVIEW_WORKFLOW",
    "GITHUB_ACTIONS_APP_ID",
    "OWNER_REVIEW",
    "OWNER_REVIEW_WORKFLOW",
    "VALIDATE",
    "required_checks",
]

BUILD: Final = f"{_meta.NAME}/build"
VALIDATE: Final = f"{_meta.NAME}/validate"
EDITOR_REVIEW: Final = f"{_meta.NAME}/editor-review"
OWNER_REVIEW: Final = f"{_meta.NAME}/owner-review"
# El workflow que publica OWNER_REVIEW y, con LaTeX, EDITOR_REVIEW (09-ci §4.5). Un proyecto admite
# correcciones si su base lo tiene (00-marco D-74).
OWNER_REVIEW_WORKFLOW: Final = ".github/workflows/owner-review.yml"
# Su antecesor, que solo publica EDITOR_REVIEW: lo conservan los proyectos creados antes de D-74.
EDITOR_REVIEW_WORKFLOW: Final = ".github/workflows/editor-review.yml"
# integration_id de la app github-actions: solo cuentan los checks que emite Actions (06 §4.7).
GITHUB_ACTIONS_APP_ID: Final = 15368


def required_checks(fmt: str, *, corrections: bool) -> tuple[str, ...]:
    """Checks requeridos con ``format: fmt``; ``corrections`` dice si la base tiene ``OWNER_REVIEW_WORKFLOW``."""
    editor = (EDITOR_REVIEW,) if fmt == "latex" else ()
    owner = (OWNER_REVIEW,) if corrections else ()
    return (BUILD, VALIDATE, *editor, *owner)
