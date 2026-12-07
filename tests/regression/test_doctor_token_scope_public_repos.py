# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""El alcance de un token fine-grained en una cuenta con repos públicos (issue #41; 08-forja §5.2).

Todo token fine-grained lee los repos públicos, y ``GET /user/repos`` lista también los públicos de la
cuenta, de sus organizaciones y de otros dueños con los que colabora, estén o no en su Repository access.
``doctor`` contaba ese listado y, con más de un repo, decía ``owner_wide``: toda cuenta con algún repo
público recibía el aviso, aunque su token estuviera limitado al proyecto. Ahora solo cuenta los privados
(``visibility=private``): ``owner_wide`` si ve uno que no es el del proyecto. Y en el repo de tu propia
cuenta, el aviso dice que basta con editar el token, no que hay que crear otro.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx2
import pytest

from aucove.forge import github as gh
from aucove.i18n import translator
from aucove.ops import doctor as op
from tests.unit.test_forge_github import Api, make, user
from tests.unit.test_op_doctor import PROJECT, checks_of, env_for, fake_forge, new_repo, run_op

# Lo que lista GET /user/repos sin visibility en el caso del issue: el repo del proyecto
# (lab/articulo) y 6 públicos, 3 de ellos de otros dueños.
ACCOUNT = [
    {"full_name": "lab/articulo", "private": True},
    {"full_name": "ana/apuntes", "private": False},
    {"full_name": "ana/dotfiles", "private": False},
    {"full_name": "ana/sitio", "private": False},
    {"full_name": "bruno/notas", "private": False},
    {"full_name": "otro-lab/herramienta", "private": False},
    {"full_name": "red-abierta/datos", "private": False},
]


class GitHub(Api):
    """Como GitHub: ``/user/repos`` filtra por ``visibility`` (``all`` por omisión) y pagina."""

    def __init__(self, repos: list[dict[str, Any]]) -> None:
        super().__init__()
        self.on("GET", "/user", user())
        self.repos = repos

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path != "/user/repos":
            return super().__call__(request)
        self.requests.append(request)
        visibility = request.url.params.get("visibility", "all")
        shown = [r for r in self.repos if visibility == "all" or r["private"] == (visibility == "private")]
        return httpx2.Response(200, json=shown[: int(request.url.params.get("per_page", 30))])


@pytest.fixture(autouse=True)
def _unblock() -> None:
    gh._BLOCKED.clear()  # el bloqueo por límite es del proceso (REQ-FORGE-51)


def test_public_repos_of_the_account_do_not_count() -> None:
    """El caso del issue: el token solo tiene el repo del proyecto, y la cuenta tiene repos públicos."""
    api = GitHub(ACCOUNT)
    assert make(api).identity(refresh=True).token_scope == "repo_restricted"
    (request,) = api.calls("GET", "/user/repos")
    assert request.url.params["visibility"] == "private"


def test_another_private_repo_still_warns() -> None:
    """Con «All repositories», el token ve también los otros repos privados del dueño."""
    api = GitHub([*ACCOUNT, {"full_name": "lab/borradores", "private": True}])
    assert make(api).identity(refresh=True).token_scope == "owner_wide"


def test_on_a_repo_of_your_own_account_it_is_enough_to_edit_the_token(tmp_path: Path) -> None:
    """El propietario del token ya es tu cuenta: no hace falta crear otro."""
    repo = new_repo(tmp_path, extra={"project.yaml": PROJECT.replace("example-org/demo", "bruno/demo")})
    forge = fake_forge()
    forge.seed_user("bruno", token_scope="owner_wide")
    identity = checks_of(run_op(repo.path, env_for(tmp_path, repo.env), forge=forge))["identity"]
    t = translator("es")
    assert identity["status"] == "warn" and t("doctor.identity.warn_owner_wide") in str(identity["message"])
    assert identity["fix"] == t("doctor.identity.fix_owner_wide_own")


@pytest.mark.parametrize("lang", ["es", "en"])
@pytest.mark.parametrize("name", ["example-org/demo", "laboratorio-de-fisica-aplicada/analisis-de-variantes-geneticas"])
def test_on_an_organization_repo_the_warning_keeps_both_ways(tmp_path: Path, name: str, lang: str) -> None:
    """Si el propietario del token es tu cuenta y no la organización, hay que crear otro.

    El enlace prellenado llega completo: con el límite de 500 de los mensajes, salía cortado.
    """
    repo = new_repo(tmp_path, extra={"project.yaml": PROJECT.replace("example-org/demo", name)})
    forge = fake_forge()
    forge.seed_user("bruno", token_scope="owner_wide")
    env = env_for(tmp_path, repo.env, email="bruno@example.org")  # suma el arreglo del correo
    result = run_op(repo.path, env, lang=lang, forge=forge)
    t = translator(lang)  # type: ignore[arg-type]
    fix = str(checks_of(result)["identity"]["fix"])
    assert fix.startswith(t("doctor.identity.fix_owner_wide", url=op.token_link(name)))
    assert "[...truncated" not in fix and fix.endswith("`.")  # el `git config user.email ...` del final
