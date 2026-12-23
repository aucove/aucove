# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""El mensaje que GitHub deja en el commit de squash, con ``PR_TITLE`` y ``PR_BODY``.

GitHub parte a 72 columnas las líneas más largas de la descripción del PR, salvo las de un bloque de
código: corta en el último espacio que cabe, cuenta caracteres y no agrega sangría. No está
documentado; se midió el 23/12/2026 en PR públicos (11-trazabilidad §2.10; issue #47).
"""

from __future__ import annotations

WIDTH = 72


def github_wrap(text: str) -> str:
    """``text`` con el corte a 72 columnas de GitHub."""
    out: list[str] = []
    code = False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
        if code or line.startswith("```"):
            out.append(line)
            continue
        current, *words = line.split(" ")
        for word in words:
            if current.strip() and len(current) + 1 + len(word) > WIDTH:
                out.append(current)
                current = word
            else:
                current += " " + word
        out.append(current)
    return "\n".join(out)


def squash_message(title: str, number: int, body: str) -> str:
    """El título del PR con ``(#<número>)`` y su descripción, partida como la deja GitHub."""
    return f"{title} (#{number})\n\n{github_wrap(body)}"
