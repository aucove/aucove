# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""El servidor MCP de Codex sin ``GH_TOKEN`` (issue #52; 01-arquitectura §10.3 y 05-operaciones §9.2).

Codex no le pasa la variable del token a un servidor MCP si su configuración no la nombra. Con el
``.codex/config.toml`` del issue, sin ``env_vars``, las herramientas aparecían, pero ``get_context``
respondía «Sin red» y ``get_status`` fallaba con ``E_AUTH_NOT_AUTHENTICATED``. ``doctor`` no decía
nada desde la terminal, donde el token sí está, y desde Codex mandaba a crear otro.

Ahora ``doctor`` avisa en ``mcp_config`` con la línea que falta, en los dos lugares, y ``get_context``
dice que falta el token. Ninguna salida muestra su valor.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from datetime import timedelta
from pathlib import Path

import pytest

from aucove import _meta
from aucove.forge.auth import resolve_token
from aucove.forge.base import Identity, NoTokenError, token_sources
from aucove.forge.fake import FakeForge
from aucove.i18n import LANGS, translator
from aucove.ops import doctor as doctor_op
from aucove.ops import get_context
from aucove.ops.result import Result, dumps
from aucove.render.mcp import CODEX_CONFIG_PATH, codex_config
from tests.board_world import NOW, World, new_world
from tests.conftest import GitRepo
from tests.unit.test_op_doctor import checks_of, env_for, fake_forge, new_repo, run_op

SERVER = _meta.MCP_SERVER_NAME
ISSUE = f'[mcp_servers.{SERVER}]\ncommand = "{_meta.NAME}"\nargs = ["mcp", "--stdio"]\n'.encode()
FIXED = ISSUE + b'env_vars = ["GH_TOKEN"]\n'
TOKEN = "github_pat_11SIMULADO"
OWN, GH, ACTIONS, _ = token_sources(_meta.ENV_PREFIX)


def without_token(env: Mapping[str, str]) -> dict[str, str]:
    """``env`` sin el token de quien corre las pruebas."""
    return {k: v for k, v in env.items() if k.upper() not in (OWN, GH, ACTIONS)}


def in_codex(config: bytes, env: Mapping[str, str]) -> dict[str, str]:
    """El entorno del servidor en Codex: de las variables del token, solo las que ``config`` nombra."""
    named = tomllib.loads(config.decode())["mcp_servers"][SERVER].get("env_vars", [])
    return without_token(env) | {k: v for k, v in env.items() if k in named}


class Forge(FakeForge):
    """La forja falsa que, como la de GitHub, busca el token en el entorno del servidor."""

    env: Mapping[str, str]

    def identity(self, *, refresh: bool = False) -> Identity:
        resolve_token(self.env)
        return super().identity(refresh=refresh)


def forge_for(env: Mapping[str, str], state: FakeForge, login: str) -> Forge:
    forge = Forge.__new__(Forge)
    forge._bind(state._s, login)
    forge.env = env
    return forge


def doctor(repo: GitRepo, env: Mapping[str, str], lang: str = "es") -> Result:
    return run_op(repo.path, env, lang=lang, forge=forge_for(env, fake_forge(), "bruno"))


@pytest.fixture
def repo(tmp_path: Path) -> GitRepo:
    return new_repo(tmp_path)


@pytest.fixture
def person(tmp_path: Path, repo: GitRepo) -> dict[str, str]:
    """La terminal de la persona: con el token en ``GH_TOKEN``, donde lo guarda el README."""
    return without_token(env_for(tmp_path, repo.env)) | {GH: TOKEN}


def configure(repo: GitRepo, config: bytes) -> None:
    """El archivo como lo crea el responsable: todavía sin guardar en git."""
    path = repo.path / CODEX_CONFIG_PATH
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(config)


def test_codex_only_passes_the_token_it_names(person: dict[str, str]) -> None:
    """La causa: con la configuración del issue, el servidor no tiene token."""
    with pytest.raises(NoTokenError):
        resolve_token(in_codex(ISSUE, person))
    for config in (FIXED, codex_config()):
        assert resolve_token(in_codex(config, person)).source == GH


@pytest.mark.parametrize("lang", LANGS)
def test_doctor_in_the_terminal_warns(repo: GitRepo, person: dict[str, str], lang: str) -> None:
    """En la terminal el token está y todo lo demás va bien: el aviso es la única señal."""
    t = translator(lang)
    healthy = checks_of(doctor(repo, person, lang))
    configure(repo, ISSUE)
    checks = checks_of(doctor(repo, person, lang))
    check = checks["mcp_config"]
    assert check["status"] == "warn"
    assert t("doctor.mcp_config.warn_codex_token", name=_meta.NAME, var=GH) in str(check["message"])
    assert 'env_vars = ["GH_TOKEN"]' in str(check["fix"]) and f"[mcp_servers.{SERVER}]" in str(check["fix"])
    assert {k: v for k, v in checks.items() if k != "mcp_config"} == {k: v for k, v in healthy.items() if k != "mcp_config"}
    for config in (FIXED, codex_config()):
        configure(repo, config)
        assert checks_of(doctor(repo, person, lang)) == healthy


@pytest.mark.parametrize("lang", LANGS)
def test_doctor_from_codex_does_not_ask_for_another_token(repo: GitRepo, person: dict[str, str], lang: str) -> None:
    """Desde el propio servidor no hay token: ``identity`` falla, y la causa es la configuración."""
    t = translator(lang)
    link = doctor_op.token_link("example-org/demo")
    configure(repo, ISSUE)
    checks = checks_of(doctor(repo, in_codex(ISSUE, person), lang))
    assert checks["identity"]["status"] == "fail"
    assert checks["identity"]["fix"] == t("doctor.identity.fix_token_codex", url=link)
    assert checks["mcp_config"]["status"] == "warn" and 'env_vars = ["GH_TOKEN"]' in str(checks["mcp_config"]["fix"])
    configure(repo, FIXED)
    checks = checks_of(doctor(repo, in_codex(FIXED, person), lang))
    assert (checks["identity"]["status"], checks["mcp_config"]["status"]) == ("ok", "ok")


def test_without_any_token_the_configuration_is_fine(repo: GitRepo, person: dict[str, str]) -> None:
    """Quien todavía no tiene token sí tiene que crearlo: la configuración ya nombra la variable."""
    configure(repo, FIXED)
    checks = checks_of(doctor(repo, without_token(person)))
    link = doctor_op.token_link("example-org/demo")
    assert checks["identity"]["fix"] == translator("es")("doctor.identity.fix_token", url=link)
    assert checks["mcp_config"]["status"] == "ok"


@pytest.mark.parametrize(("variables", "config", "missing"), [
    pytest.param({OWN: TOKEN}, FIXED, OWN, id="nombra-otra-variable"),
    pytest.param({ACTIONS: TOKEN}, ISSUE, ACTIONS, id="github-token"),
    pytest.param({OWN: TOKEN, GH: TOKEN}, ISSUE, OWN, id="dos-variables"),  # la primera de REQ-FORGE-37
    pytest.param({OWN: TOKEN, GH: TOKEN}, FIXED, None, id="dos-variables-y-basta-una"),
    pytest.param({GH: "  "}, ISSUE, GH, id="variable-vacia"),  # no hay token: la recomendada
    pytest.param({GH: TOKEN}, ISSUE + b'env_vars = [{ name = "GH_TOKEN", source = "local" }]\n', None, id="tabla"),
    pytest.param({GH: TOKEN}, ISSUE + b'env = { GH_TOKEN = "x" }\n', None, id="env"),
    pytest.param({GH: TOKEN}, b"\xef\xbb\xbf" + FIXED, None, id="con-bom"),  # algunos editores de Windows
    pytest.param({GH: TOKEN}, b'model = "x"\n', None, id="sin-el-servidor"),
])
def test_which_variable_is_missing(repo: GitRepo, person: dict[str, str], variables: Mapping[str, str], config: bytes,
                                   missing: str | None) -> None:
    configure(repo, config)
    check = checks_of(doctor(repo, without_token(person) | dict(variables)))["mcp_config"]
    if missing is None:
        assert check["status"] == "ok" and check["fix"] is None
    else:
        assert check["status"] == "warn" and f'env_vars = ["{missing}"]' in str(check["fix"])


def test_the_token_of_gh_needs_no_variable(repo: GitRepo, person: dict[str, str]) -> None:
    """Sin variables, pero con ``gh auth token``: hay identidad y nada que pasar."""
    configure(repo, ISSUE)
    checks = checks_of(run_op(repo.path, without_token(person)))
    assert (checks["identity"]["status"], checks["mcp_config"]["status"]) == ("ok", "ok")


def test_an_invalid_file_is_reported_and_does_not_hide_the_mcp_json(repo: GitRepo, person: dict[str, str]) -> None:
    t = translator("es")
    configure(repo, b"[mcp_servers.aucove\n")
    check = checks_of(doctor(repo, person))["mcp_config"]
    assert check["status"] == "warn" and check["fix"] == t("doctor.mcp_config.fix_codex_invalid")
    assert t("doctor.mcp_config.warn_codex_invalid") in str(check["message"])
    (repo.path / ".mcp.json").write_bytes(b"{")
    check = checks_of(doctor(repo, person))["mcp_config"]
    assert check["status"] == "fail"  # lo de Codex no baja la falla de .mcp.json
    assert check["fix"] == f"{t('doctor.mcp_config.fix', name=_meta.NAME)} {t('doctor.mcp_config.fix_codex_invalid')}"


@pytest.mark.parametrize("cached", [False, True], ids=["sin-cache", "con-cache"])
@pytest.mark.parametrize("lang", LANGS)
def test_get_context_says_that_the_token_is_missing(tmp_path: Path, lang: str, cached: bool) -> None:
    """Antes decía «Sin red», y nadie busca el token por eso (REQ-OPS-43)."""
    world = new_world(tmp_path)
    if cached:
        world.run("status")
    env = without_token(world.env)
    result = world.run("context", lang=lang, env=env, now=NOW + timedelta(minutes=20),
                       forge=forge_for(env, world.forge, "carla"))
    text, summary = (translator(x)("context.token.no_token", name=_meta.NAME) for x in (lang, "es"))
    (warning,) = [w for w in result.warnings if w.code == "W_NET_OFFLINE"]
    assert result.ok and result.data is not None and result.data["source"] == ("cache" if cached else "local")
    assert warning.message == text and f"`{_meta.NAME} doctor`" in text
    assert warning.details == {"reason": "no_token", "age_s": 1200 if cached else None}
    assert summary in get_context.render_text(result, translator(lang))  # en el idioma del proyecto


@pytest.mark.parametrize("lang", LANGS)
def test_get_status_points_to_doctor(tmp_path: Path, lang: str) -> None:
    world = new_world(tmp_path)
    env = without_token(world.env)
    result = world.run("status", lang=lang, env=env, forge=forge_for(env, world.forge, "carla"))
    assert result.error is not None and result.error.code == "E_AUTH_NOT_AUTHENTICATED"
    assert f"`{_meta.NAME} doctor`" in str(result.error.hint)


def test_the_value_of_the_token_is_never_shown(tmp_path: Path, repo: GitRepo, person: dict[str, str]) -> None:
    """En los dos casos del issue, y también si alguien escribió el token en el archivo."""
    world: World = new_world(tmp_path / "contexto")
    literal = ISSUE + f'env = {{ GH_TOKEN = "{TOKEN}" }}\n'.encode()
    for config in (ISSUE, FIXED, literal, literal[:-3]):
        configure(repo, config)
        for env in (person, without_token(person)):
            result = doctor(repo, env)
            shown = dumps(result).decode() + doctor_op.render_text(result, translator("es"))
            assert "mcp_config" in shown and TOKEN not in shown
    for env in (without_token(world.env), without_token(world.env) | {GH: TOKEN}):
        result = world.run("context", env=env, forge=forge_for(env, world.forge, "carla"))
        assert result.ok and TOKEN not in dumps(result).decode()
