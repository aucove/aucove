# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""``.mcp.json`` del render de la plantilla (01-arquitectura §10.3; 02-convencion §8.6;
05-operaciones §13; 10-seguridad SB04): solo el servidor del núcleo, en forma exec, y
``mcp_problem``, la comprobación de SB04 que usa ``doctor``. Y el ``.codex/config.toml`` que
recomiendan las guías, con las variables que Codex le pasa al servidor (issue #52)."""

from __future__ import annotations

import json
import re
import tomllib

import pytest

from aucove import _meta
from aucove.domain.licenses import category
from aucove.domain.paths import classify
from aucove.domain.trailers import detect_tool
from aucove.render.mcp import CODEX_CONFIG_PATH, MCP_JSON_PATH, codex_config, codex_env, mcp_json, mcp_problem, server
from tests.conftest import REPO_ROOT, load_tool


@pytest.mark.parametrize("fmt", ["latex", "none"])
@pytest.mark.parametrize("lang", ["es", "en"])
def test_the_render_has_the_mcp_server(lang: str, fmt: str) -> None:
    files = load_tool("render_template").render_files(lang, fmt=fmt)
    assert files[MCP_JSON_PATH] == mcp_json()  # sin idioma ni formato


def test_only_the_core_server_in_exec_form() -> None:
    """SB04: un solo servidor, ``<nombre> mcp --stdio``, sin shell ni variables."""
    data = json.loads(mcp_json().decode("utf-8"))
    assert data == {"mcpServers": {_meta.MCP_SERVER_NAME: {"command": _meta.NAME, "args": ["mcp", "--stdio"]}}}
    assert server() == data["mcpServers"][_meta.MCP_SERVER_NAME]
    raw = mcp_json()
    assert raw.endswith(b"}\n") and b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf")


def test_mcp_json_is_lead_class_code() -> None:
    """Lo cambia solo el responsable (02 §2.2) y su licencia es la de ``code`` (02 S-8)."""
    assert classify(MCP_JSON_PATH, frozenset(), symlinked=False).cls == "lead"
    assert category(MCP_JSON_PATH) == "code"


def _with(entry: object, **others: object) -> bytes:
    return json.dumps({"mcpServers": {_meta.MCP_SERVER_NAME: entry, **others}}).encode("utf-8")


CORE = {"command": _meta.NAME, "args": ["mcp", "--stdio"]}


@pytest.mark.parametrize(("raw", "problem"), [
    (mcp_json(), None),
    (_with({**CORE, "type": "stdio"}), None),  # la forma explícita de Claude Code
    (b"\xff\xfe", "invalid"),
    (b"[]", "invalid"),
    (b'{"mcpServers": []}', "invalid"),
    (b'{"mcpServers": {}}', "servers"),
    (_with(CORE, otro={"command": "otro"}), "servers"),
    (json.dumps({"mcpServers": {"otro": CORE}}).encode(), "servers"),
    (_with({"command": _meta.NAME, "args": ["mcp"]}), "command"),
    (_with({"command": "sh", "args": ["-c", f"{_meta.NAME} mcp --stdio"]}), "command"),  # con shell
    (_with({**CORE, "env": {"PATH": "."}}), "command"),
    (_with({**CORE, "type": "http"}), "command"),
    (_with([CORE]), "command"),
])
def test_mcp_problem_is_sb04(raw: bytes, problem: str | None) -> None:
    """10-seguridad SB04: solo el servidor del núcleo, ``<nombre> mcp --stdio``, en forma exec."""
    assert mcp_problem(raw) == problem


def test_the_codex_config_is_the_same_server_with_the_token_and_the_tool() -> None:
    """01 §10.3: el servidor de ``.mcp.json``, el nombre de la variable del token y la herramienta (11 §2.4)."""
    entry = tomllib.loads(codex_config().decode("utf-8"))["mcp_servers"][_meta.MCP_SERVER_NAME]
    env = entry.pop("env")
    assert entry == {**server(), "env_vars": ["GH_TOKEN"]}
    tool = detect_tool(env, via_mcp=True)
    assert tool is not None and tool.tool == "codex"
    assert codex_env(codex_config()) == {"GH_TOKEN", *env}
    assert classify(CODEX_CONFIG_PATH, frozenset(), symlinked=False).cls == "lead"


@pytest.mark.parametrize("guide", ["docs/es/configurar-con-agente.md", "docs/en/setup-with-your-agent.md"])
def test_the_guides_show_the_codex_config(guide: str) -> None:
    text = (REPO_ROOT / guide).read_text(encoding="utf-8")
    assert re.findall(r"```toml\n(.*?)```", text, re.DOTALL) == [codex_config().decode("utf-8")]


CODEX = f"[mcp_servers.{_meta.MCP_SERVER_NAME}]\n"


@pytest.mark.parametrize(("text", "names"), [
    (CODEX, set()),
    (CODEX + 'env_vars = ["A", { name = "B", source = "remote" }, { source = "local" }, 3]\n', {"A", "B"}),
    (CODEX + 'env_vars = "A"\nenv = ["B"]\n', set()),  # Codex no los acepta así
    (CODEX + 'env_vars = ["A"]\nenv = { B = "valor" }\n', {"A", "B"}),
    ("[mcp_servers.otro]\nenv_vars = ['A']\n", None),
    ("mcp_servers = 1\n", None),
    (f"[mcp_servers]\n{_meta.MCP_SERVER_NAME} = 1\n", None),
    ("", None),
])
def test_codex_env(text: str, names: set[str] | None) -> None:
    assert codex_env(text.encode("utf-8")) == names


@pytest.mark.parametrize("raw", [b"[mcp_servers", b"\xff\xfe"])
def test_codex_env_rejects_what_is_not_toml(raw: bytes) -> None:
    with pytest.raises(ValueError):
        codex_env(raw)
