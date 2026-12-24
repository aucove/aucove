# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Subcomando interno ``ci owner-review`` (09-ci §4.5, REQ-CI-57 a REQ-CI-63; 00-marco D-74).

Publica ``aucove/owner-review``: la aprobación del dueño de cada parte ajena que toca el PR. La
decisión es ``domain.approvals.owner_verdict`` (R3 de 06 §3.2), y lo demás, de ``ops.ci_checks``. Con
``format: latex`` publica también ``aucove/editor-review``, para que un proyecto tenga un solo par de
workflows de aprobaciones; no lo hace si la base todavía tiene ``editor-review.yml``, que ya lo
publica: dos escritores dejarían dos check runs con el mismo nombre (REQ-CI-59 y REQ-CI-63).

Lo llama el job ``evaluate`` de ``owner-review.yml``, siempre con la definición de la rama por
defecto: en ``pull_request_target``, al abrir o actualizar el PR, y en ``workflow_run``, cuando
termina ``owner-review-trigger.yml`` tras una revisión. En stdout, ``conclusion`` y ``reason`` son los
de ``aucove/owner-review``; los del editor, si los publica, llevan el prefijo ``editor_``.

Con 3000 archivos o más, el tope de la API, no se puede saber qué partes toca (REQ-PERM-15): el check
falla con ``too_many_files``, como ``aucove/validate``.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

from ..domain.approvals import foreign_parts, owner_verdict
from ..domain.checks import EDITOR_REVIEW_WORKFLOW, OWNER_REVIEW
from .ci_checks import Check, Evaluation, add_arguments, publish_checks
from .ci_editor_review import EDITOR_CHECK
from .registry import CiCommand

if TYPE_CHECKING:
    import argparse

    from ..config.base import BaseSnapshot
    from ..forge.base import PullRequest
    from .ci_checks import PullReads
    from .context import OpContext

__all__ = ["COMMANDS", "OWNER_CHECK", "decide", "main"]


def _named(parts: Sequence[tuple[str, str]]) -> dict[str, str]:
    """Las partes con su dueño y los dueños, para el texto: «`intro` (@ana)» y «@ana»."""
    owners = dict.fromkeys(owner for _part, owner in parts)
    return {"parts": ", ".join(f"`{part}` (@{owner})" for part, owner in parts),
            "owners": ", ".join(f"@{owner}" for owner in owners)}


def decide(reads: PullReads, pull: PullRequest, snap: BaseSnapshot) -> Evaluation:
    """La decisión sobre ``pull`` con la política ``snap`` (REQ-CI-62)."""
    from .reviews import approval_policy, pr_sections, review_states
    from .rules.scope import MAX_PR_FILES

    pol = approval_policy(snap)
    if pol.individual:
        return Evaluation("success", "individual")
    files = reads.files()
    if len(files) >= MAX_PR_FILES:
        return Evaluation("failure", "too_many_files", {"limit": str(MAX_PR_FILES)})
    owners = snap.roles.section_owner()
    parts = foreign_parts(pull.author, pr_sections(files, owners), owners)
    reviews = review_states(reads.reviews()) if parts else []
    v = owner_verdict(pull.author, pull.head_sha, parts, reviews, pol)
    return Evaluation("success" if v.passed else "failure", v.reason, _named(v.parts))


OWNER_CHECK = Check(OWNER_REVIEW, "owner_review", decide)


def _add_arguments(p: argparse.ArgumentParser) -> None:
    p.description = "ci.command.owner-review"
    add_arguments(p)


def main(args: argparse.Namespace, ctx: OpContext, out: TextIO) -> int:
    """``ci owner-review``: 0, 1 o 3; nunca 2."""

    def checks(snap: BaseSnapshot | None) -> list[Check]:
        editor = (snap is not None and snap.project.format == "latex"
                  and not (Path(args.policy) / EDITOR_REVIEW_WORKFLOW).is_file())
        return [OWNER_CHECK, *([dataclasses.replace(EDITOR_CHECK, prefix="editor_")] if editor else [])]

    return publish_checks(args, ctx, out, checks)


COMMANDS: tuple[CiCommand, ...] = (CiCommand("owner-review", _add_arguments, main),)
