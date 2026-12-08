# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""``sha256`` junto a ``dataset`` en los ``inputs`` de ``provenance.yaml`` (issue #39; 02-convencion §6.4).

02 §6.4 muestra un ``dataset`` de ``inputs`` con la huella opcional del archivo crudo, y REQ-CONV-58 pide
que sea el SHA-256 en hex, en minúsculas. ``validate`` exigía una sola clave en cada elemento de
``inputs``, así que daba ``conv.provenance.invalid`` a toda entrada con ``sha256``: la huella que
promete la guía de los datos no se podía anotar. Ahora se acepta junto a ``dataset`` y se revisa su
formato.
"""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from aucove.i18n import translator
from tests.conftest import load_tool
from tests.unit.test_rule_convention import SECTION, of, prov_files, run_on_render

DIGEST = "23cd13074f6d0cc855ed831e4063e46bf00ffcf214b84c30c7188ad19d40dd2b"


@pytest.fixture(scope="module")
def render() -> Mapping[str, Mapping[str, bytes]]:
    tool = load_tool("render_template")
    return {lang: tool.render_files(lang) for lang in ("es", "en")}


def provenance(digest: str) -> str:
    """Una salida que usa el dataset del índice de datos, con su huella, en la forma del issue."""
    return (
        "version: 1\noutputs:\n"
        "  - path: figures/sample-sizes.pdf\n    kind: figure\n    generator: analysis/sample_sizes.py\n"
        f"    inputs: [{{dataset: school-survey, sha256: {digest}}}]\n"
    )


def test_a_dataset_with_its_sha256_is_valid(render: Mapping[str, Mapping[str, bytes]]) -> None:
    findings = run_on_render(render, prov_files(provenance(DIGEST)))
    assert of(findings, "conv.provenance.invalid") == []


@pytest.mark.parametrize("digest", [DIGEST.upper(), DIGEST[:63], DIGEST[:-1] + "g"])
def test_a_malformed_sha256_is_reported(render: Mapping[str, Mapping[str, bytes]], digest: str) -> None:
    [invalid] = of(run_on_render(render, prov_files(provenance(digest))), "conv.provenance.invalid")
    assert invalid.path == SECTION + "provenance.yaml"
    assert translator("es")("convention.provenance.sha256") in invalid.message
