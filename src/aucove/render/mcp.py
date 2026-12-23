# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""``.mcp.json`` y ``.codex/config.toml`` del proyecto (01-arquitectura §10.3; 02-convencion §8.6;
05-operaciones §13).

``.mcp.json`` declara solo el servidor del núcleo, con ``<nombre> mcp --stdio`` (10-seguridad SB04).
Lo agrega el render de la plantilla junto a los generados y ``init`` lo crea si falta; es de clase
``lead``, así que después lo cambia solo el responsable. ``mcp_problem`` dice si cumple SB04.

``codex_config`` es el ``.codex/config.toml`` que recomiendan las guías, con la misma definición
(``server``). Lo agrega el responsable; desde H4 lo generará ``init``. Codex no le pasa la variable
del token a un servidor MCP si su configuración no la nombra, así que ``env_vars`` la nombra, sin su
valor. ``codex_env`` dice qué variables nombra una configuración. ``mcp_problem`` y ``codex_env``
los usa el check ``mcp_config`` de ``doctor``.
"""

from __future__ import annotations

import json
import tomllib
from typing import Final, Literal

from .. import _meta

__all__ = [
    "CODEX_CONFIG_PATH", "MCP_JSON_PATH", "TOKEN_VAR", "McpProblem", "codex_config", "codex_env", "mcp_json",
    "mcp_problem", "server",
]

MCP_JSON_PATH: Final = ".mcp.json"
CODEX_CONFIG_PATH: Final = ".codex/config.toml"
TOKEN_VAR: Final = "GH_TOKEN"  # donde el README pide guardar el token de uso diario
McpProblem = Literal["invalid", "servers", "command"]


def server() -> dict[str, object]:
    """La definición del servidor MCP del núcleo (forma exec, sin shell: 07-hooks)."""
    return {"command": _meta.NAME, "args": ["mcp", "--stdio"]}


def mcp_json() -> bytes:
    """Contenido de ``.mcp.json``: JSON con sangría de 2, UTF-8, LF y un salto final (REQ-ARCH-82)."""
    return (json.dumps({"mcpServers": {_meta.MCP_SERVER_NAME: server()}}, indent=2) + "\n").encode("utf-8")


def mcp_problem(raw: bytes) -> McpProblem | None:
    """Por qué ``raw`` no cumple 10-seguridad SB04, o ``None`` si lo cumple.

    - ``invalid``: no es JSON en UTF-8 con un objeto ``mcpServers``.
    - ``servers``: declara otro servidor además del núcleo, o no declara el del núcleo.
    - ``command``: el del núcleo no es ``<nombre> mcp --stdio`` en forma exec. Fuera de
      ``command`` y ``args`` solo se admite ``"type": "stdio"``: ``env``, ``cwd`` o una ``url``
      cambiarían qué se ejecuta.
    """
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return "invalid"
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict):
        return "invalid"
    if set(servers) != {_meta.MCP_SERVER_NAME}:
        return "servers"
    entry = servers[_meta.MCP_SERVER_NAME]
    if not isinstance(entry, dict) or entry.get("type", "stdio") != "stdio":
        return "command"
    return None if {k: v for k, v in entry.items() if k != "type"} == server() else "command"


def codex_config() -> bytes:
    """``.codex/config.toml`` recomendado: el servidor del núcleo, con el token y la herramienta.

    ``<PREFIJO>AI_TOOL`` es la vía por la que ``save`` sabe que el agente es Codex (11-trazabilidad §2.4).
    """
    entry = server()
    return (f"[mcp_servers.{_meta.MCP_SERVER_NAME}]\n"
            f"command = {json.dumps(entry['command'])}\n"
            f"args = {json.dumps(entry['args'])}\n"
            f'env = {{ {_meta.ENV_PREFIX}AI_TOOL = "codex" }}\n'
            f"env_vars = {json.dumps([TOKEN_VAR])}\n").encode()


def codex_env(raw: bytes) -> frozenset[str] | None:
    """Las variables que ``raw`` le pasa al servidor del núcleo en Codex; ``None`` si no lo declara.

    Son los nombres de ``env_vars`` (textos, o tablas con ``name``) y las claves de ``env``; nunca sus
    valores. ``ValueError`` si no es TOML en UTF-8, con o sin BOM.
    """
    servers = tomllib.loads(raw.decode("utf-8-sig")).get("mcp_servers")
    entry = servers.get(_meta.MCP_SERVER_NAME) if isinstance(servers, dict) else None
    if not isinstance(entry, dict):
        return None
    listed, fixed = entry.get("env_vars"), entry.get("env")
    names = [v.get("name") if isinstance(v, dict) else v for v in listed] if isinstance(listed, list) else []
    return frozenset(n for n in [*names, *(fixed if isinstance(fixed, dict) else ())] if isinstance(n, str))
