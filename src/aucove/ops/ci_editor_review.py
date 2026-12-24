# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Subcomando interno ``ci editor-review`` (09-ci §4.5, REQ-CI-58 y REQ-CI-59; 00-marco D-56).

Publica ``aucove/editor-review``, la aprobación del editor del artículo. La decisión es
``domain.approvals.editor_verdict`` (R2 de 06 §3.2), y lo demás, de ``ops.ci_checks``. Con 3000
archivos o más, el tope de la API, no se puede saber si faltan (REQ-PERM-15): el PR cuenta como si
tocara LaTeX y hace falta la aprobación del editor.

Lo llama el job ``evaluate`` de ``editor-review.yml``, el workflow de los proyectos creados antes
de 00-marco D-74, que lo conservan. En los demás, el mismo check lo publica ``ci owner-review``. Lo
pesado se importa dentro de las funciones: ``cli/ci.py`` carga este módulo para cualquier subcomando
``ci``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TextIO

from ..domain.approvals import EditorVerdict, editor_verdict, touches_latex
from ..domain.checks import EDITOR_REVIEW
from .ci_checks import Check, Evaluation, add_arguments, publish_checks
from .registry import CiCommand

if TYPE_CHECKING:
    import argparse

    from ..config.base import BaseSnapshot
    from ..forge.base import PullRequest
    from .ci_checks import PullReads
    from .context import OpContext

__all__ = ["COMMANDS", "EDITOR_CHECK", "decide", "main"]


def _from_verdict(v: EditorVerdict) -> Evaluation:
    return Evaluation("success" if v.passed else "failure", v.reason, {"editor": v.editor or ""})


def decide(reads: PullReads, pull: PullRequest, snap: BaseSnapshot) -> Evaluation:
    """La decisión sobre ``pull`` con la política ``snap`` (REQ-CI-58)."""
    from .reviews import approval_policy, review_states
    from .rules.scope import MAX_PR_FILES

    pol = approval_policy(snap)
    verdict = editor_verdict(pull.author, pull.head_sha, False, [], pol)
    if verdict.reason != "no_latex":  # decide sin leer archivos ni revisiones
        return _from_verdict(verdict)
    files = reads.files()
    paths = [p for f in files for p in (f.path, f.previous_path) if p]
    if len(files) < MAX_PR_FILES and not touches_latex(paths):
        return _from_verdict(verdict)
    return _from_verdict(editor_verdict(pull.author, pull.head_sha, True, review_states(reads.reviews()), pol))


EDITOR_CHECK = Check(EDITOR_REVIEW, "editor_review", decide)


def _add_arguments(p: argparse.ArgumentParser) -> None:
    p.description = "ci.command.editor-review"
    add_arguments(p)


def main(args: argparse.Namespace, ctx: OpContext, out: TextIO) -> int:
    """``ci editor-review``: 0, 1 o 3; nunca 2."""
    return publish_checks(args, ctx, out, lambda _snap: [EDITOR_CHECK])


COMMANDS: tuple[CiCommand, ...] = (CiCommand("editor-review", _add_arguments, main),)
