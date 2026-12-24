# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Los checks que un job publica por la API sobre la cabeza de un PR (09-ci §4.5).

Lo que comparten ``ci editor-review`` y ``ci owner-review``: leen la política de ``--policy``
(``project.yaml`` y ``roles.yaml`` del checkout de la rama por defecto, con el respaldo de
REQ-PERM-4, como ``validate``) y el PR ``--pr`` por la API, sin nada de su árbol; publican cada
decisión como un solo check run por cabeza, que cada evaluación actualiza (``upsert_check_run``,
REQ-CI-59), y escriben el mismo texto en el resumen del job.

Fallan cerrados (REQ-CI-8): sin política legible o con un error de la API, el check queda en
``failure`` y la salida es 1. No se evalúa un PR cerrado ni uno hacia otra base: el check es de la
cabeza, no del PR, y desde la misma rama se puede abrir otro PR cuyo diff no muestre lo que cambia el
que va a la base (REQ-CI-59). Sin el PR no hay cabeza donde publicar. Salida: ``conclusion=success|failure|none`` y ``reason=<motivo>`` en stdout; 0 si todo
quedó publicado (aunque sea en ``failure``) o el PR está cerrado, 1 si no se pudo evaluar o publicar
y 3 en un error de uso; nunca 2.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

from ..forge.base import ForgeError
from ..i18n import Translator, resolve_lang, translator
from .ci_comment import append_summary
from .ci_plan import EXIT_ERROR, EXIT_OK
from .result import OpError

if TYPE_CHECKING:
    import argparse

    from ..config.base import BaseSnapshot
    from ..forge.base import ChangedFile, ForgeAdapter, PullRequest, Review
    from .context import OpContext

__all__ = ["ERRORS", "Evaluation", "PullReads", "add_arguments", "publish_checks"]

_MAX_PR = 2**31 - 1
# Motivos de error: el check queda en failure y la salida es 1.
ERRORS: frozenset[str] = frozenset({"policy_unavailable", "forge_error", "internal"})


@dataclass(frozen=True)
class Evaluation:
    """Lo que se publica de un check: la conclusión, su motivo y lo que lo explica."""

    conclusion: str  # success | failure
    reason: str  # el de la decisión o uno de ERRORS
    params: Mapping[str, str] = field(default_factory=dict)  # marcadores del texto del motivo
    code: str = ""  # el código o el tipo del error de los motivos de ERRORS


class PullReads:
    """Los archivos y las revisiones del PR, leídos una sola vez aunque los pidan dos checks."""

    def __init__(self, forge: ForgeAdapter, number: int) -> None:
        self._forge = forge
        self._number = number
        self._files: Sequence[ChangedFile] | None = None
        self._reviews: Sequence[Review] | None = None

    def files(self) -> Sequence[ChangedFile]:
        if self._files is None:
            self._files = self._forge.list_pull_request_files(self._number)
        return self._files

    def reviews(self) -> Sequence[Review]:
        if self._reviews is None:
            self._reviews = self._forge.list_reviews(self._number)
        return self._reviews


@dataclass(frozen=True)
class Check:
    """Un check que publica el job: su nombre, su área del catálogo y su decisión."""

    name: str  # aucove/<check>
    area: str  # ci.<area> del catálogo
    decide: Callable[[PullReads, PullRequest, BaseSnapshot], Evaluation]
    prefix: str = ""  # de sus líneas de stdout: "" para el check principal del subcomando


def _say(text: str) -> None:
    try:
        sys.stderr.write(text + "\n")
        sys.stderr.flush()
    except (OSError, UnicodeError, ValueError):
        pass


def _code(exc: BaseException) -> str:
    return exc.code if isinstance(exc, OpError) else str(getattr(exc, "kind", "unexpected"))


def _policy(path: str) -> tuple[BaseSnapshot | None, str]:
    from ..config.base import read_policy_dir

    try:
        return read_policy_dir(Path(path)), ""
    except OpError as exc:
        return None, exc.code
    except Exception:  # noqa: BLE001 - sin política se publica failure (REQ-CI-8)
        return None, "E_INTERNAL_UNEXPECTED"


def _evaluate(check: Check, reads: PullReads, pull: PullRequest, snap: BaseSnapshot | None, code: str) -> Evaluation:
    if snap is None:
        return Evaluation("failure", "policy_unavailable", code=code)
    try:
        return check.decide(reads, pull, snap)
    except ForgeError as exc:
        return Evaluation("failure", "forge_error", code=exc.kind)
    except Exception as exc:  # noqa: BLE001 - REQ-CI-8: un fallo interno publica failure
        return Evaluation("failure", "internal", code=type(exc).__name__)


def _text(t: Translator, check: Check, e: Evaluation, pull: PullRequest) -> str:
    """Texto del check run y del resumen del job (Markdown)."""
    from .. import _meta

    if e.reason in ERRORS:
        reason = t(f"ci.check.reason.{e.reason}", code=e.code)
    else:
        reason = t(f"ci.{check.area}.reason.{e.reason}", **e.params)
    lines = [t("ci.check.headline", check=check.name, sha=pull.head_sha[:12], verdict=reason)]
    if e.reason in ("missing", "changes_requested"):
        cli = f"{_meta.NAME} review approve {pull.number}"
        lines.append(t(f"ci.{check.area}.hint.{e.reason}", cli=cli, **e.params))
    return "\n\n".join(lines) + "\n"


def _line(out: TextIO, prefix: str, conclusion: str, reason: str) -> None:
    out.write(f"{prefix}conclusion={conclusion}\n{prefix}reason={reason}\n")
    out.flush()


def publish_checks(args: argparse.Namespace, ctx: OpContext, out: TextIO,
                   checks: Callable[[BaseSnapshot | None], Sequence[Check]]) -> int:
    """Evalúa el PR ``--pr`` y publica en su cabeza los checks que da ``checks(política)``."""
    env = ctx.inv.env
    snap, policy_error = _policy(args.policy)
    language = snap.project.language if snap is not None else None
    t = translator(resolve_lang(cli=None, env=env, project=language))  # mensajes (REQ-ARCH-69)
    try:
        forge = ctx.forge()
        pull = forge.get_pull_request(args.pr)
    except (OpError, ForgeError) as exc:
        _say(t("ci.check.pr_unavailable", pr=args.pr, code=_code(exc)))
        _line(out, "", "none", "pr_unavailable")
        return EXIT_ERROR
    if pull is None:
        _say(t("ci.check.pr_unavailable", pr=args.pr, code="not_found"))
        _line(out, "", "none", "pr_unavailable")
        return EXIT_ERROR
    if pull.state != "open":
        _say(t("ci.check.not_open", pr=pull.number))
        _line(out, "", "none", "not_open")
        return EXIT_OK
    if snap is not None and pull.base_branch != snap.project.base_branch:
        _say(t("ci.check.other_base", pr=pull.number, base=pull.base_branch, expected=snap.project.base_branch))
        _line(out, "", "none", "other_base")
        return EXIT_OK
    reads = PullReads(forge, pull.number)
    rc = EXIT_OK
    for check in checks(snap):
        e = _evaluate(check, reads, pull, snap, policy_error)
        summary = _text(t, check, e, pull)
        if e.reason in ERRORS:
            rc = EXIT_ERROR
        try:
            forge.upsert_check_run(pull.head_sha, check.name, conclusion=e.conclusion, summary=summary)
        except ForgeError as exc:
            _say(t("ci.check.publish_failed", check=check.name, code=exc.kind))
            rc = EXIT_ERROR
        if args.summary and not append_summary(Path(args.summary), summary):
            _say(t("ci.check.summary_failed", path=str(args.summary)))
        _say(t("ci.check.done", check=check.name, sha=pull.head_sha[:12], conclusion=e.conclusion, reason=e.reason))
        _line(out, check.prefix, e.conclusion, e.reason)
    return rc


def _pr_number(value: str) -> int:
    import argparse

    if not value.isascii() or not value.isdigit() or value.startswith("0") or int(value) > _MAX_PR:
        raise argparse.ArgumentTypeError(value)
    return int(value)


def add_arguments(p: argparse.ArgumentParser) -> None:
    """``--pr``, ``--policy`` y ``--summary``."""
    p.add_argument("--pr", required=True, type=_pr_number, metavar="N", help="ci.check.arg_pr")
    p.add_argument("--policy", required=True, metavar="DIR", help="ci.check.arg_policy")
    p.add_argument("--summary", default="", metavar="FILE", help="ci.check.arg_summary")
