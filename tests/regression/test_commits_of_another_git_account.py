# SPDX-FileCopyrightText: 2026 The aucove Authors
# SPDX-License-Identifier: Apache-2.0
"""Los commits de aucove cuando git está configurado con otra cuenta de GitHub.

En la primera corrección real (29/12/2026), git tenía la cuenta de quien aprobaba, y no la de quien
trabajaba: ``save`` hizo un commit a nombre de la otra, ni ``doctor`` ni el CI lo notaron, y GitHub la
acreditó como coautora del commit integrado. Puede pasar con dos cuentas o en una computadora compartida,
y la historia no se reescribe. Ahora el commit queda a nombre de la cuenta con la que se trabaja y la
operación avisa (REQ-TRACE-95); ``doctor`` lo dice antes, y el CI señala los commits de otras cuentas que
lleguen por fuera del núcleo (REQ-TRACE-96).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest

from aucove.config.roles import other_account, parse_roles
from aucove.ops.result import Result
from tests.board_world import World, new_world
from tests.conftest import GitRepo, roles_fixture
from tests.submit_world import LEAD
from tests.submit_world import claimed as template_claimed
from tests.task_world import add_claim, claimed, clone
from tests.unit.test_op_init_repo import fresh_world, run_repo
from tests.unit.test_op_submit import _submit
from tests.unit.test_rule_traceability import CHANGES, Branch, branch, run  # noqa: F401 - fixture

METHODS = "sections/methods/methods.tex"
OTHER = "456+dario@users.noreply.github.com"
UNKNOWN = "author@example.invalid"  # el de las pruebas: no se sabe de quién es
FORMAT = "%an|%ae|%cn|%ce"


def git_as(email: str) -> dict[str, str]:
    """El entorno de una computadora con git configurado con ``email``."""
    return {"GIT_AUTHOR_NAME": "Otra Persona", "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": "Otra Persona", "GIT_COMMITTER_EMAIL": email}


def who(repo: GitRepo, rev: str = "HEAD") -> str:
    return repo.git("log", "-1", f"--format={FORMAT}", rev)


def of(w: World, login: str, name: str) -> str:
    """Autor y committer de un commit a nombre de ``login``, con su dirección noreply."""
    email = f"{w.as_user(login).identity().id}+{login}@users.noreply.github.com"
    return f"{name}|{email}|{name}|{email}"


def warned(result: Result) -> list[Mapping[str, object]]:
    return [w.details or {} for w in result.warnings if w.code == "W_AUTH_COMMIT_AUTHOR"]


def test_save_signs_with_the_account_that_works(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    config = w.repo.path / ".git" / "config"
    before = config.read_bytes()
    w.repo.write({METHODS: "% con la cuenta de otra persona\n"})
    result = w.run("save", message="Cambio", ai_use=["none"], env=git_as(OTHER))
    assert result.ok and who(w.repo) == of(w, "carla", "Carla Soto") == who(w.repo, "origin/task/11")
    [details] = warned(result)
    assert (details["account"], details["login"]) == ("dario", "carla")
    [text] = [x.message for x in result.warnings if x.code == "W_AUTH_COMMIT_AUTHOR"]
    assert "@dario" in text and f"git config user.email {details['email']}" in text
    assert config.read_bytes() == before  # la configuración de git es de la persona


def test_nothing_changes_with_your_own_account_or_an_unknown_email(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    mine = w.as_user("carla").identity().id
    for n, email in enumerate([f"{mine}+carla@users.noreply.github.com", "carla@users.noreply.github.com",
                               f"{mine}+carla-antes@users.noreply.github.com", UNKNOWN]):
        w.repo.write({METHODS: f"% cambio {n}\n"})
        result = w.run("save", message="Cambio", ai_use=["none"], env=git_as(email))
        assert result.ok and warned(result) == []
        assert who(w.repo) == f"Otra Persona|{email}|Otra Persona|{email}"


def test_without_a_commit_there_is_no_warning(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    assert warned(w.run("save", message="Nada", env=git_as(OTHER))) == []
    w.repo.write({METHODS: "% x\n"})
    assert warned(w.run("save", message="Plan", ai_use=["none"], env=git_as(OTHER), dry_run=True)) == []


def test_the_email_that_roles_gives_to_someone_else(tmp_path: Path) -> None:
    """Una computadora del laboratorio con el correo institucional de otra persona del proyecto."""
    roles = roles_fixture("basic").replace("  - login: dario\n", "  - login: dario\n    email: dario@lab.example\n")
    assert "dario@lab.example" in roles
    w = new_world(tmp_path, extra_files={"roles.yaml": roles})
    w.task(11, claimant="carla", sections=("methods",))
    add_claim(w, 11, login="carla")
    w.repo.write({METHODS: "% x\n"})
    result = w.run("save", message="Cambio", ai_use=["none"], env=git_as("Dario@Lab.example"))
    assert result.ok and who(w.repo) == of(w, "carla", "Carla Soto") and warned(result)[0]["account"] == "dario"


def test_the_merges_of_update(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    w.repo.write({METHODS: "% lo mío\n"})
    assert w.run("save", message="Lo mío", ai_use=["none"]).ok
    other = clone(w, tmp_path, "otra")
    other.commit("Otro PR", files={"sections/results/results.tex": "% lo de otra persona\n"})
    other.push("main")
    result = w.run("update", env=git_as(OTHER))
    assert result.ok and result.data["result"] == "merged"  # type: ignore[index]
    assert len(w.repo.git("rev-list", "--parents", "-1", "HEAD").split()) == 3
    assert who(w.repo) == of(w, "carla", "Carla Soto") and warned(result)[0]["account"] == "dario"


def test_release_archives_the_pending_work_in_your_name(tmp_path: Path) -> None:
    w = claimed(tmp_path)
    w.repo.write({METHODS: "% sin guardar\n"})
    result = w.run("release", task=11, reason="No puedo seguir", env=git_as(OTHER))
    assert result.ok, result.error
    w.repo.git("fetch", "-q", "origin", "task/11")  # lo que subió antes de archivar
    assert "% sin guardar" in w.repo.git("show", f"FETCH_HEAD:{METHODS}")
    assert who(w.repo, "FETCH_HEAD") == of(w, "carla", "Carla Soto") and warned(result)[0]["login"] == "carla"


def test_submit_and_its_session_note(tmp_path: Path) -> None:
    w = template_claimed(tmp_path)
    path = w.repo.path / "sections/introduction/introduction.tex"
    path.write_text(path.read_text(encoding="utf-8") + "\nUna oración.\n", encoding="utf-8", newline="\n")
    w.env.update(git_as("456+otra@users.noreply.github.com"))
    result = _submit(w)
    assert result.ok, result.error
    authors = set(w.repo.git("log", "--format=%ae", "origin/main..origin/task/11", "--", "sections", "memory").splitlines())
    assert authors == {f"{w.as_user(LEAD).identity().id}+{LEAD}@users.noreply.github.com"}
    assert warned(result)[0]["account"] == "otra"


def test_the_commit_of_init(tmp_path: Path) -> None:
    w = fresh_world(tmp_path)
    w.env.update(git_as("456+otra@users.noreply.github.com"))
    result = run_repo(w, language="es")
    assert result.ok, result.error
    assert who(w.repo) == of(w, "ana", "ana") and warned(result)[0]["account"] == "otra"


@pytest.mark.parametrize(("email", "expected"), [
    ("123+carla@users.noreply.github.com", None),
    ("123+carla-antes@users.noreply.github.com", None),  # cambió de login: decide el id
    ("9+carla@users.noreply.github.com", "carla"),  # otra cuenta que tomó su login
    ("Carla@Users.Noreply.GitHub.com", None),
    ("456+dario@users.noreply.github.com", "dario"),
    ("41898282+github-actions[bot]@users.noreply.github.com", "github-actions[bot]"),
    ("noreply@anthropic.com", None),  # una sesión web de Claude Code: no es una cuenta de GitHub
    ("noreply@github.com", None),
    ("carla@example.org", None),
    ("", None),
    (None, None),
])
def test_whose_email_it_is(email: str | None, expected: str | None) -> None:
    roles, problems = parse_roles(roles_fixture("basic").encode("utf-8"))
    assert roles is not None, problems
    assert other_account(email, login="carla", forge_id=123, roles=roles) == expected
    assert other_account(email, login="carla", forge_id=123) == expected


# -- el CI (REQ-TRACE-96) --------------------------------------------------------------------------


def _commit_as(b: Branch, email: str, n: int) -> None:
    env = {**b.repo.env, **git_as(email)}
    b.head = GitRepo(b.repo.path, b.repo.origin, env).commit(
        f"Cambio {n}\n\nTask: #12\nSection: methods\nAI-Use: none", files={"sections/methods/x.tex": f"% {n}\n"})


def test_the_ci_points_out_the_commits_of_other_accounts(branch: Branch) -> None:  # noqa: F811
    for n, email in enumerate([OTHER, "123+carla@users.noreply.github.com", OTHER, "7+ana@users.noreply.github.com",
                               "noreply@anthropic.com"]):
        _commit_as(branch, email, n)
    found = [f for f in run(branch, changes=CHANGES) if f.code == "E_VALIDATION_COMMIT_AUTHOR"]
    assert [f.severity for f in found] == ["warning", "warning"]  # informa: en un traspaso es lo correcto
    assert "@dario" in found[0].message and found[0].message.count("`") == 4 and "@carla" in found[0].message
    assert "@ana" in found[1].message and "Co-authored-by" in (found[1].hint or "")


def test_a_branch_of_one_person_has_nothing_to_point_out(branch: Branch) -> None:  # noqa: F811
    _commit_as(branch, "123+carla@users.noreply.github.com", 1)
    assert [f for f in run(branch, changes=CHANGES) if f.code == "E_VALIDATION_COMMIT_AUTHOR"] == []
