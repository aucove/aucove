# Changelog

Todos los cambios relevantes se registran aquí. / All notable changes are recorded here.

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). The release notes of each version are taken from this file.

## [0.1.0rc12] - 2026-12-29

Twelfth preliminary release of `0.1.0`. It fixes what the first real correction found. In a public repository, the checks of aucove run again: GitHub started to block them on 2 December 2026, and `init` now creates the policy that allows them. In a public project that already exists, the lead runs `aucove init` again after updating. The record of authorship is also right when a PR has commits from more than one account, and when git is set up with an account that is not yours. The lock of the release does not change.

### Fixed

- The squash commit of a PR with commits from more than one account no longer loses its trailers. GitHub adds a line of dashes and a `Co-authored-by` for each of the other accounts, which happens in every handoff, and aucove stopped seeing `Task`, `Section`, `AI-Use` and `Signed-off-by`. The audit then commented on the PR that they had been lost, although they were there. The commits already merged are read correctly too (11-trazabilidad REQ-TRACE-30).
- Your commits no longer end up in the name of another account. git may be set up with someone else's, which happens with two accounts or on a shared computer, and then GitHub credited that person as a co-author. The commits that aucove makes now carry the account you are working with, and the operation says so with the new warning `W_AUTH_COMMIT_AUTHOR`. `doctor` gives the command that fixes it, and `aucove/validate` points out, without blocking, the commits of other accounts in a PR (`E_VALIDATION_COMMIT_AUTHOR`; 11-trazabilidad REQ-TRACE-95 and REQ-TRACE-96).
- In a public repository, `init` now creates the Actions policy that lets the checks run. Since 2 December 2026, GitHub blocks `pull_request_target` in public repositories unless a policy allows it: `aucove/validate` and `aucove/owner-review` never arrived, no PR could be merged, and `init` only said to allow it on the web. The policy, `aucove-events`, covers only the workflows of aucove that use that event. In a project that already exists, the lead runs `aucove init` again; `doctor` says so when GitHub blocks a run (06-permisos REQ-PERM-63 and REQ-PERM-64).
- `aucove/base-audit` no longer fails in the push that `init` makes in a project created from the template. It read the repository from the previous commit, which still had the one of the example (09-ci REQ-CI-65).
- `init` no longer suggests inviting someone to the organization when the repository belongs to a personal account.
- The guides call the button to approve "Submit review", which is its current name on GitHub.

## [0.1.0rc11] - 2026-12-24

Eleventh preliminary release of `0.1.0`. Anyone on the team can correct another person's part, with the approval of its owner (#51); a project created with an earlier version needs a few steps from the lead to allow it (see Changed). aucove says when GitHub rejects a change because your account has no verified email address, and a second PR from the same branch no longer turns `aucove/validate` green or passes for the PR of the task. The lock of the release does not change.

### Added

- Anyone on the team can correct another person's part, with the approval of its owner (#51; 00-marco D-74). Until now, fixing a typo in someone else's part took four steps and three people: propose a task, have the lead accept it, and wait for the owner to make the change. Now whoever sees the mistake corrects it in a task that declares that part, the owner approves the PR, and the lead approves and merges it. The task does not have to be accepted first, unless it also touches a part of your own. The new check `aucove/owner-review` requires the owner's approval of the current head; the new workflows `owner-review.yml` and `owner-review-trigger.yml` publish it, with LaTeX or without it (09-ci §4.5). The owner is mentioned when the correction starts, sees it in `context` (alert `section_held`) and is asked for the review.
- One part, one person at a time (04-tareas §3.1). While someone works on a part, nobody else can start a task there, not even its owner, and if two people start at once only one stays. `claim` then fails with `E_CLAIM_SECTION_BUSY`, which now says who works there and what can be done. With `task propose --note-in <n>` (`note_in` in `propose_task`), the correction is left as a comment in that person's task, for them to include it. The owner can release a correction of their part, and a correction expires after 2 days without activity (`limits.correction_expiry_days`). An expired claim is not renewed if someone else has already started on that part: `save` still pushes the work, and warns with `W_CLAIM_NOT_RENEWED`.
- `init --regenerate` adds the template workflows that the project does not have yet, once its base branch runs the installed version. It does not touch the ones that are already there (01-arquitectura §10.7).

### Changed

- In a project created with 0.1.0rc10 or earlier, nothing changes until the lead adds `owner-review.yml`: each person changes only their own parts. The lead raises the version as usual; once that is merged, runs `init --regenerate` in another task, which adds the workflows; and once that is merged, runs `init`, which makes the check required. `doctor` reminds the lead, `init` says which step comes next, and "If something fails" explains the three. Sections 3, 4 and 5 of the project's `AGENTS.md` also have to be copied from the template, because the old ones tell the agent never to edit another part; until then, `validate` warns with `conv.agents.modified`, without blocking.
- `owner-review.yml` also publishes `aucove/editor-review` when the project uses LaTeX, so the template no longer brings `editor-review.yml` and `editor-review-trigger.yml`. A project that has them can keep them (09-ci REQ-CI-63).
- The owner of a part that a PR touches can approve it with `review approve`; before, they could only request changes. That approval does not replace the lead's or the deputy's (06-permisos REQ-PERM-62). When it is the only one missing, `ask_review_from` names the owner.

### Fixed

- `aucove/editor-review` could turn green without the editor's approval: the check belongs to the head commit, so a second PR from the same branch, to a branch that already had the changes, did not touch any LaTeX and overwrote the failure of the first one. Only the PRs to the base branch are evaluated now (09-ci REQ-CI-59), here and in `aucove/owner-review`.
- `aucove/validate` could turn green the same way: the diff of the second PR did not show the changes, so it passed, and GitHub shows its check on the first one too. `scope` now fails in a PR that does not go to the base branch, with the new finding `E_VALIDATION_PR_BASE`, whose hint says how to continue (09-ci REQ-CI-64). A project gets this by moving to this version, without changing its workflows.
- `submit` took any open PR of the branch as the PR of the task. If someone had opened one by hand to another branch, `submit` updated that one and answered `in_review`, while `status` kept the task in `claimed`. It now looks for the PR to the base branch and opens it if there is none, as 04-tareas §7 asks, and the new warning `W_STATE_PR_BASE` says which PR to close. `record-assessment` looks for the same PR.
- `init --regenerate` failed with `E_CONFIG_CORE_MISMATCH` in the task that raises `core_pin`, which is where the guides ask to run it. It compared the installed version with the `core_pin` of the base branch; now, with the one in the working tree (01-arquitectura REQ-ARCH-87).
- aucove now says when GitHub rejects a change because your account has no verified email address. `submit` answered "Ask the lead for write access to the repository", `task propose`, "The forge gave an unexpected response", and a rejected push, that git did not have your GitHub session, although the token, the permissions and the session were fine. They now fail with the new code `E_AUTH_EMAIL_UNVERIFIED`, whose hint links to the page where you verify it, and `claim` warns with `W_AUTH_EMAIL_UNVERIFIED` before you start working (08-forja REQ-FORGE-75). Step 1 of the initial setup checks it, and "When something happens" has an entry about it.
- When GitHub rejects a request with a 403 or a 422, `details.message` now carries what it answered, with the detail of `errors[]`: a 422 usually says only "Validation Failed" and gives the reason in that list (05-operaciones §12.3). It is marked as untrusted text. `E_FORGE_UNEXPECTED` also carries `details.reason`, which the specification already asked for.
- `E_FORGE_RATE_LIMITED` now carries `details.retry_after_s`, the seconds to wait (05-operaciones REQ-OPS-19). Its hint already pointed to it, but nothing filled it in.

## [0.1.0rc10] - 2026-12-23

Tenth preliminary release of `0.1.0`. A squash commit no longer loses its trailers when GitHub wraps the description of the PR (#47), `doctor` detects that Codex does not pass the GitHub token to aucove (#52), and `status` and `review list` mark the overdue reviews (#48). The lock of the release brings `cryptography` 51.0.1, `httpx2` 2.18.1 and `pyyaml` 6.0.5.

### Changed

- "Publish and safeguard" says to turn off Actions in the public mirror before the first push (11-trazabilidad §8.9). The copy brings the project's workflows, which in the mirror would run on the push, every day and on every PR anyone opens.
- "Publish and safeguard" has a new section, "After publishing". The changes that Issues and PRs in the mirror ask for are made in the project's repo, in a task, and reach the mirror with the next milestone, which is pushed to the same mirror: its concept DOI identifies the project (11-trazabilidad §8.9). The example mirror is now called `ising-diluido-public`, without `-v1`.

### Fixed

- A squash commit lost its whole trailer block for aucove when GitHub wrapped its `Signed-off-by` line (#47). GitHub wraps the PR description at 72 columns when it uses it as the squash message, and the email of the sign-off often ended up on a line of its own. `parse_trailers` then rejected the paragraph, so the commit had no `Task`, `AI-Use`, `Assisted-by` or `Signed-off-by`. It now undoes that wrap, also in commits that are already merged (11-trazabilidad REQ-TRACE-30). What a merge really loses, for example because someone rewrote the message, is now noted once on the PR: `aucove/base-audit` only reported it in a check that ends green (REQ-TRACE-41). The lead's guide says not to change the message that GitHub proposes.
- In Codex, aucove had no GitHub token when `.codex/config.toml` did not name its variable, and nothing said so (#52). Codex passes an MCP server a few basic variables and the ones its configuration names, so without `env_vars = ["GH_TOKEN"]` the tools were listed, but `get_context` answered "No network" and `get_status` failed with `E_AUTH_NOT_AUTHENTICATED`. Now, when that file declares the `aucove` server, the `mcp_config` check of `doctor` warns if it does not pass the variable that holds the token, and gives the missing line, with the name of the variable and never its value (05-operaciones §9.2). Run from Codex, `doctor` no longer only says to create another token. `get_context` says that the token is missing or was rejected, instead of blaming the network (REQ-OPS-43), and the hint of `E_AUTH_NOT_AUTHENTICATED` points to `doctor`. "Setting up aucove with your agent" has a new section, "If you use Codex", with the file to add and, apart from the token, the project trust that Codex needs to read it.
- `review.sla_hours` had no effect: nothing read it, so no PR was ever marked as overdue (#48). Now `status` and `review list` say with `review_overdue` which PRs have waited longer than that (72 hours by default) since their last submission and, from twice that time, `ask_review_from` gives the deputy to ask for the review (06-permisos REQ-PERM-49). The text views and the start screen show it too. The clock stops when the PR is approved or gets changes requested, and there is none with `mode: individual`. The `age_h` of `review list` now follows the same clock; it counted from the last activity of the PR, so any comment set it back to zero.

### Security

- `requirements-lock.txt`, the lock published with the release that the README installs with, pins `pyyaml` 6.0.5 instead of 6.0.4. That version limits the length of base-60 integers, which a crafted YAML file could use for a denial of service (CVE-2026-142207). aucove was not exposed: the YAML of a project goes through its strict loader, which only reads decimal numbers (03-esquemas §2.1).

## [0.1.0rc9] - 2026-12-08

Ninth preliminary release of `0.1.0`. `status` and `get_status` no longer say that a merged task was approved when nobody approved its PR (#40), `doctor` no longer warns about a fine-grained token limited to the project's repository when the account has public repositories (#41), and `validate` accepts the SHA-256 of the raw data next to a `dataset` in `provenance.yaml` (#39). The lock of the release brings `pyyaml` 6.0.4.

### Fixed

- `status` and `get_status` said `review: approved` for every merged task, even when its PR had no approval (#40). `status` derives a merged task with what it reads in bulk, without the reviews of its PR, and `derive_state` set `approved` to true in the `merged` branch (04-tareas §1.5). Now `derive_state` does not evaluate the approval of a merged task (REQ-TASK-6), and its `review` is `unknown`, like its CI; with `mode: individual`, where nobody reviews, it is `none` (05-operaciones §9.6). The `review` of `pr_brief` in `result.schema.json` gains the value `unknown`. The approval record that the CI seals (11-trazabilidad §4.2) was not affected: it reads the reviews on its own.
- `doctor` warned that a fine-grained token limited to the project's repo saw every repository of its owner when the account had any public repository (#41). Every fine-grained token can read public repositories, and `GET /user/repos` also lists the public ones of the account, of its organizations and of other owners it collaborates with, whether or not they are under its Repository access. Now `doctor` counts only the private ones (`visibility=private`): the token is `owner_wide` if it sees a private repository other than the project's (08-forja §5.2). Limit: a token with "All repositories" from an owner without other private repositories counts as `repo_restricted`. On a repository of your own account, the warning now says that editing the token is enough, and both versions ask to check Repository access before saving, because GitHub may switch it back to "All repositories" when you edit a token. The `fix` of a `doctor` check is now clipped at 1000 characters instead of 500: the prefilled token link was cut off for longer repository names.
- `validate` rejected `sha256` next to `dataset` in the `inputs` of `provenance.yaml` with `conv.provenance.invalid`, although 02-convencion §6.4 shows it and REQ-CONV-58 defines it (#39): each item of `inputs` had to have a single key. Now an item may have `dataset` with an optional `sha256`, or only `path`, and `validate` checks that `sha256` is the SHA-256 of the raw file in lowercase hex.

### Security

- `requirements-lock.txt`, the lock published with the release that the README installs with, pins `pyyaml` 6.0.4 instead of 6.0.3. That version fixes an exponential expansion of merge keys (`<<`) that a crafted YAML file could use for a denial of service. aucove was not exposed: the YAML of a project goes through its strict loader, which rejects merge keys, anchors and aliases (03-esquemas §2.1).

## [0.1.0rc8] - 2026-11-27

Eighth preliminary release of `0.1.0`. It fixes two CI failures of 0.1.0rc7 and earlier, both caused by `actions/checkout` not creating `origin/HEAD`: `aucove/validate` failed in every PR that changed `core_pin`, and the scheduled `aucove/expire-claims` job failed every day (#31). An existing project gets both fixes when it moves to this version (02-convencion §11), without changing its workflows. The README now says to close the agent's app before installing or updating aucove: on Windows, with the app open, the update failed halfway and left aucove broken (#32).

### Changed

- The README and each project's README say to close the agent's app before installing or updating aucove (#32). On Windows, its `aucove mcp --stdio` server keeps the installed copy in use, and the update fails halfway with "Access is denied (os error 5)". "If something fails" explains how to repair it with `uv tool install --force --reinstall`, and what to do about the two CI failures of 0.1.0rc7 and earlier.
- The template self-test makes its checkouts the way `actions/checkout` does, without `origin/HEAD`. With `git clone` it did not see #31.

### Fixed

- In every PR that changed `core_pin`, `aucove/validate` failed with three `E_INTERNAL_UNEXPECTED`, for `schemas`, `roles-sync` and `generated-sync` (#31). The `pin` job runs `validate --mode tree`, which reads the policy from `origin/HEAD`, and `actions/checkout` does not create that reference. In GitHub Actions, the core now takes the default branch from the event (`repository.default_branch` of `GITHUB_EVENT_PATH`, written by the runner) when `origin/HEAD` is missing (07-hooks REQ-HOOK-41), so the workflows of existing projects work as soon as the submission raises `core_pin` to this version. The template's `pin` job also points `origin/HEAD` to the default branch with `git remote set-head`, and the `ci-policy` rule accepts that line (09-ci REQ-CI-29).
- The scheduled `aucove/expire-claims` job failed every day with `E_CONFIG_POLICY_UNAVAILABLE`, for the same reason. The template passes `--policy .`, as the next line already did, and existing projects work again once their base branch is on this version.
- The `pin` job fails when `validate` could not run (an exit code other than 0 and 3) and still uploads its report, and `validate` says which code it ended with, instead of "the report of the `pin` job is not a valid envelope". Before, `|| true` hid the error and `aucove/validate-pin` stayed green.
- `validate --mode tree` rejects `--policy` with `E_VALIDATION_INPUT` (`reason: mode`) instead of ignoring it: in that mode the policy is that of `origin/<base>` (05-operaciones §9.5). The help of `--policy` says so.
- With an installed core newer than `core_pin`, `aucove doctor` no longer only proposes going back to `core_pin` (#32). It also says that, when the project is moving to the new version, the lead raises `core` and `core_pin` in a task of their own. The fix of the `evidence` extra proposes the newer of the installed version and `core_pin`.

## [0.1.0rc7] - 2026-11-26

Seventh preliminary release of `0.1.0`. The abstract can go in the `abstract` environment of the class: an outline file of `tex/outline/` can be a block, a single environment, instead of a section, and the template brings the abstract as its first part (#30). With 0.1.0rc6, the abstract could only be an unnumbered section.

### Added

- An outline file of `tex/outline/` can be a block instead of a section: a single environment, from its `\begin{...}` on the first line to its `\end{...}` on the last, without `\section` or `\label` (02-convencion REQ-CONV-92; #30). The environment comes from the class or from `tex/notation.tex`, such as `abstract`, the keywords or the `frontmatter` of elsarticle, and the environments of 02-convencion §4.6 stay forbidden. `tex/main.tex` does not change: the block's `\input{outline/<id>}` goes before or after `\maketitle`, as the class needs. Before, every outline file had to start with `\section` and `\label`, so the abstract could only be an unnumbered section.
- The template brings an eighth part, `abstract`, first in `roles.yaml` (00-marco D-55). With LaTeX, its outline file is a block with the `abstract` environment of the class, right after `\maketitle`, and the article guide describes it. As with any part, the lead removes it from `roles.yaml` before `init` if the project does not need it. A project created with an earlier version adds it like any new part (02-convencion §4.2.1) and raises `core` and `core_pin` in `project.yaml` to this version, because earlier versions reject the block.

### Changed

- When `init` adds a part to an outline file that already exists and is a block, the part's `\input` goes inside the block, before its `\end`.
- A `\begin{...}` or `\end{...}` line in `tex/main.tex` still breaks `conv.main.grammar`, and its message now says that a block, such as the abstract, goes in its own file of `tex/outline/`.

## [0.1.0rc6] - 2026-11-26

Sixth preliminary release of `0.1.0`. `init --repo` now works on a private repository of a personal account, where it failed every time with 0.1.0rc5, and every `astral-sh/setup-uv` step refuses a uv whose checksum the action does not bring. The lock of the release brings `opentelemetry-api` 1.45.2.

### Changed

- The `evidence` extra requires `opentimestamps>=0.5,<0.6` (01-arquitectura §4). `evidence verify` reads proofs made by others, and 0.5.0 rejects malformed ones that 0.4.5 accepted: repeated operations after a fork, block heights over 32 bits and integers over 9 bytes.
- Every `astral-sh/setup-uv` step, in the template's workflows and in the framework's, sets `require-checksums: true` (09-ci REQ-CI-47): if the pinned uv has no sha256 bundled with the pinned action, the step fails instead of accepting the one from the remote versions manifest. The action is pinned to v10.4.0, the first version with that input.

### Fixed

- `init --repo` failed every time with `E_FORGE_UNEXPECTED` (`{"kind":"validation","status":422}`) on a private repository of a personal account: it asked GitHub for `allow_forking: false`, which GitHub only lets an organization change on a private repository. `init` and `doctor` now leave that setting out unless the repository is a private or internal one of an organization (06-permisos §4.2; #27).
- When a step of `init` fails, its readable output names the repository, the profile and the step where it stopped, instead of `init on None (None profile)`.

### Security

- `requirements-lock.txt`, the lock published with the release that the README installs with, pins `opentelemetry-api` 1.45.2 (brought by `mcp`) instead of 1.45.0. That version fixes the moderate advisories GHSA-xcq7-p3pf-p88h and GHSA-mf5v-w3w3-f6cg.

## [0.1.0rc5] - 2026-10-20

Fifth preliminary release of `0.1.0`. It brings what the first test session of a project of a single person taught: `aucove/base-audit` no longer fails after every merge through a PR, the agent gets the text of the declaration that it asks the person to confirm and a field for the definition of done of the tasks it proposes, and the guides cover working alone and the first steps after the setup task.

### Added

- `task propose` and `propose_task` take the definition of done (`--done`, `done`), one condition per item and from 1 to 20; before, that section always said `_No response_`. A summary that carries a heading of the form, such as `### Definition of done`, is rejected with `E_VALIDATION_INPUT` (`reason: form_heading`): it repeated a field, and aucove could no longer read the task.
- "If something fails" covers three new cases: `main` turning red because `aucove/base-audit` ends with `permission`, with the change by hand for projects created with an earlier version; a submission that cannot build the PDF on the computer because MiKTeX has no Perl; and a task that `status` shows with `parts: -`.
- The lead guide has a box for projects of a single person (`mode: individual`). It also explains that the submission is a PR with the same title as the task, how to accept several tasks at once and how to claim them.

### Changed

- The README's initial setup installs Git Credential Manager on macOS and Linux too, as Git for Windows already does: git signs in to GitHub in the browser with the permission to push the project's workflows, which `init --repo` needs, and aucove uses that session for every push. Before `init`, the lead signs in once with `git ls-remote`, because aucove runs git without prompts.
- Each project's README says that on Windows with MiKTeX, `latexmk` needs Perl, which MiKTeX does not include, and how to install Strawberry Perl.
- The hints of `E_AUTH_NOT_AUTHENTICATED` and `E_FORGE_PUSH_REJECTED` point to Git Credential Manager instead of `gh auth setup-git`, which hands git the `GH_TOKEN` token, without the Workflows permission, so the first push of `init` failed with it.
- The description of the `submit_task` tool carries the whole text of the `attest-v1` declaration, which the agent shows the person before calling it with `sign_off: true` (11-trazabilidad REQ-TRACE-23); the researcher guide shows it too.
- The setup task that `init` creates lists the topics of the interview and asks for one question at a time. The README, the lead guide and the agent guide give the exact message for the agent and say that the lead edits no file.
- When the token does not see the repository, `doctor` names the three common causes: its owner is not the organization, the repository is not selected, or the approval is pending. When the token sees every repository of its owner, it says that editing the token is enough. The README says that `GH_TOKEN` holds one token at a time.
- The comments of the template's `roles.yaml` list the valid values of `account_type` and the format of `credit`, and say that a consumer account needs `require_commercial: false` and a decision. The Perl note of each project's README also says to restart the agent's app.
- With `compile_on_submit: if_available`, `submit` checks with `latexmk -v` that latexmk runs before building: one that exists but does not run, such as MiKTeX's without Perl, counts as missing, and `local-build` is skipped, since CI builds the PDF anyway.
- `propose_task`, `propose_decision` and `propose_direction` also look for a plan ID that the local copy of the base lacks in the base on the forge: after a change to the plan is merged, `origin/<base>` stays behind until the next fetch.
- The slug of a new decision is cut at the last hyphen that fits, without splitting a word. Existing IDs do not change.

### Fixed

- `aucove/base-audit` failed after every merge through a PR, in every project: to audit a merged PR it reads the required checks of its head, and the `audit` job of `main-broken.yml` lacked `checks: read` and `statuses: read` (09-ci §7.1). Projects created with an earlier version add both to the `permissions` line of that job by hand, in a task of the lead, as "If something fails" describes.
- When `ci audit` fails because of the forge, it prints the call that was denied and, with a 403, the permission that GitHub names, not only `permission`.
- `task accept` refuses a task whose body it cannot read (`E_CLAIM_NO_SECTIONS`, with `details.reason`), instead of accepting a task with no parts.
- With `mode: individual`, `submit` no longer warns `W_PERM_DEPUTY_MISSING`: the mode has no deputy and no bypass (00-marco D-57), as `doctor` and `init` already said.

## [0.1.0rc4] - 2026-10-16

Fourth preliminary release of `0.1.0`. It brings what the first real run of `init --repo` against GitHub taught: the README's initial setup, step by step and by role, with a guide to do it with an agent; `doctor` finds the second copy of aucove that Claude Desktop keeps on Windows; and every release now installs itself from PyPI on Linux, macOS and Windows.

### Added

- A guide to set up aucove with an agent (`docs/es/configurar-con-agente.md`, `docs/en/setup-with-your-agent.md`): the messages to paste at each stage, by role, and what the agent checks and never does, such as installing, running `init` or asking for the token.
- After each release, `release.yml` installs the published version from PyPI as the README says, with the Release's `requirements-lock.txt`, on Linux, macOS and Windows, and checks its version, the template that the wheel renders and that `init --repo --dry-run` refuses to run in CI.
- `doctor` warns when a packaged Windows app, such as Claude Desktop, keeps its own copy of aucove in its private storage, which that app uses instead of the one installed from a terminal, and says how to remove it.

### Changed

- The readable output of `init` counts the new files instead of listing every one, describes what it did on GitHub in words, and its texts no longer cite the specification. When the organization's Actions policy cannot be read, the pending steps say where to check it on the web.
- Each project's README links to the initial setup, at the tag of its `core_pin`, and its installation commands match the README's: install only from a terminal outside the agent's app, with `UV_COMPILE_BYTECODE`.
- In each project's `AGENTS.md`, item 5 of section 2 asks the agent to tell the person which setup step is missing when `doctor` reports a mismatch, a missing token or a missing git identity, without doing it itself and without ever asking for the token (02-convencion §8.3). Projects created with an earlier version get `conv.agents.modified` on section 2 when they move to this one, until the lead copies that item from the template.
- The live and e2e test runs in CI list failures and errors in their summary (`-rfEs`), not only skips.
- In the first two days of a project, `doctor` no longer warns that `expire-claims` has never run, since the workflow runs once a day.
- Outside a project, `doctor` points to `init --repo <owner>/<repo> --dry-run`, which checks the token, the empty repository and git without writing anything.
- The README's "Installation" and "Getting started" become a single "Initial setup" in eight steps that say who does each one, the lead or a researcher: the GitHub account and the `noreply` email, the organization and the empty repo, git and its identity, aucove, the everyday token, storing it in `GH_TOKEN` on each system without showing it and checking it, the project (`init --repo`, with the one-day administration token and its own prefilled link, or `git clone`) and the agent. The researcher and lead guides link to it instead of repeating it, and "If something fails" covers a token that the terminal sees but the agent does not.
- The README and the guides: install and update aucove only from a terminal outside the agent's app, check `aucove --version` from the agent, quit Claude Desktop from its tray icon, check `init` first with `--dry-run`, and a new case in "If something fails" for a second copy of aucove.

### Fixed

- The researcher guide sets git's name as well as the `noreply` email, after installing git; the lead guide asks for it before `init --repo`, which stops without writing anything when git has no identity, and "If something fails" covers that case.

## [0.1.0rc3] - 2026-10-15

Third preliminary release of `0.1.0`. With `init --repo`, a project starts from an empty folder and an empty GitHub repository, without cloning the framework: preparing a project with the agent on `0.1.0rc2` took two sessions, one of them in the framework's own clone.

### Added

- `init --repo <owner>/<repo>` creates the project in an empty folder, for an empty GitHub repository, without cloning the framework. It writes the published template of the installed version with the answers to the usual questions, creates the git repository with `origin`, and pushes it in the `init` commit after the confirmation. Before writing anything it checks that the folder is empty, that the repository has no branches and that git has the identity for the commit; if writing, committing or pushing fails, it removes what it created and leaves the folder empty again. In a folder that is already the project with that `origin`, it works like `init`, so running it again completes a run that failed after the push. With `--dry-run`, it lists the plan and writes nothing.
- The README explains two ways to start a project, from the terminal or with the agent in a single folder; the lead guide uses `init --repo`, and the framework's `AGENTS.md` tells agents what to do when the person wants to use aucove rather than develop it.

### Changed

- The complete render of the template, with `CODEOWNERS`, `task.yml` and `.mcp.json`, lives in the core, and `tools/render_template.py` uses it, so the template repository and `init --repo` give the same files. The wheel carries `tools/template_vars.toml`.
- The messages of `E_STATE_DIRTY_WORKTREE`, `E_CONFIG_REMOTE_MISMATCH`, `E_CONFIG_GIT_UNAVAILABLE` and `E_AUTH_NOT_AUTHENTICATED` cover the cases of `init --repo`, and the hint of `E_FORGE_PUSH_REJECTED` says what to do when git has no credentials to push (`permission`).

## [0.1.0rc2] - 2026-10-15

Second preliminary release of `0.1.0`. It adds the project signature, so that anyone can check that a record was issued by the project and not only when it existed, and it brings what publishing `0.1.0rc1` showed: a fix in the GitHub adapter, the PyPI page, the installation commands that `doctor` suggests, and a new logo.

### Added

- Project signature: each project can have its own signing key (`ssh-ed25519`), kept by the admin of the repository, so that anyone can check that a record comes from the project, not only when it existed. The public keys go in `evidence_signing` of `project.yaml`, each with the dates it is valid; an old key is never removed, so its signatures still verify.
- With `evidence_signing.mode: ci`, the `integration` job of `seal.yml` signs `manifest.json` with the key stored as the secret `AUCOVE_EVIDENCE_KEY` of the environment `aucove-evidence`, and the timestamps cover the signature (`manifest.json.sig`). Without the secret, or with a key that is not a current key of the project, the record is still sealed without the signature, and the job says why in an annotation, in its summary and in the pull request comment. Submissions are never signed.
- `evidence sign <package> --key <file>` (human only): with `mode: admin`, the admin signs the `index.txt` of a milestone package with `ssh-keygen` and timestamps the signature in a `signature/` folder.
- `evidence verify` gives the origin of each record: `project`, `unknown` or `unsigned`. It uses the list of keys that the group publishes (`--keys`) or, inside the project, the keys of the base `project.yaml`. On a package it also verifies each `signature*/` folder and the files that its index lists. `VERIFY.md` explains how to check the signature with `ssh-keygen` alone.
- `init` creates the environment `aucove-evidence` with the base branch as its only deployment rule, and refuses the key as a secret of the repository or of the organization. `doctor` checks the mode, that a key is valid now and the environment.

### Changed

- The `evidence` extra declares `cryptography>=44`, which signs and verifies the project signature (it already came with `rfc3161-client`).
- `evidence verify` always reports a `signature` check. Records sealed with `0.1.0rc1` stay valid and show as unsigned.
- The administration token that `init` asks for also needs read access to Secrets and Environments, to check where the project key is kept.
- New logo: an open book with the aucove graph on its pages. The central vertex, in amber, is the shared repository and sits on the spine.
- The `requirements-lock.txt` of this release pins `mcp` and `mcp-types` 2.3.0 (were 2.2.0), `tzdata` 2026.5 (was 2026.4) and `cryptography` 50.0.2 (was 50.0.1), whose wheels are built with OpenSSL 4.0.3.
- The package summary on PyPI is in English, and the PyPI page links to the repository, the user guide, the issues and the changelog.
- The workflows of the template and of the framework use `actions/upload-artifact` 7.0.2 (was 7.0.1) and `actions/download-artifact` 8.0.2 (was 8.0.1).

### Fixed

- GitHub adapter: when a branch or tag write is rejected or its response is lost, the confirmation read is repeated after 0.5 and 1 s if GitHub still shows the previous state of the ref, since GitHub can serve it for a moment after a write. Before, claiming a task that someone had claimed a moment earlier could fail with a validation error instead of reporting that the task is already claimed, deleting a branch that was just deleted could fail instead of reporting that it did not exist, and an update whose response was lost could fail as a timeout although it was applied.
- The installation commands that `doctor` and the `E_CONFIG_CORE_MISMATCH` error suggest apply the `requirements-lock.txt` of the release, like the README, and `aucove --help` no longer says that the project must use LaTeX.
- The README no longer asks for `--force` to add the `evidence` extra to an existing installation: `uv tool install` adds it, or changes the version, without it.
- The PyPI page shows the logo and working links: the release rewrites the relative paths of the README, which is the package description, as absolute links pinned to the release tag. The README in the repository does not change.

## [0.1.0rc1] - 2026-10-12

First public version of the framework. `0.1.0rc1` is a preliminary release; the Claude Code hooks and skills, the published template repository and the devcontainer arrive with `0.1.0`.

### Added

- Core package with a CLI and an MCP server (stdio) generated from a single operation registry: `init`, `doctor`, `status`, `context`, `task propose`, `task accept`, `task cancel`, `claim`, `release`, `switch`, `save`, `update`, `submit`, `record-assessment`, `review list`, `review show`, `review approve`, `review request-changes`, `decision propose`, `direction propose`, `expire-claims`, `sync-roles`, `validate`, `check-path`, `metrics` and `evidence verify`.
- Human-only operations (`init`, accepting and cancelling tasks, approving and requesting changes) need a terminal and a typed confirmation; the MCP server does not expose them.
- Atomic task claims on a `task/<n>` branch, per-part permissions from `roles.yaml`, session notes, overlap assessments and the `enforced` and `advisory` forge profiles.
- Guided project setup: `init` creates and accepts the lead's setup task ("Prepare the project"), and `context` warns while the plan or the people are still the template's (`setup_pending`), so the agent offers to prepare the project in plain language. With `0.1.0`, the start skill runs that interview and, to anyone with no task in progress, shows their parts and the open tasks in them.
- GitHub adapter (REST) and a fake adapter with fault injection, with a contract suite that runs against both.
- Project template (`template/`) in Spanish and English, for LaTeX (`format: latex`) or without a compiled document (`format: none`), with CI workflows that validate, build the PDF and comment it on the pull request, report a broken base branch, expire stale claims and seal every submission and merge with verifiable timestamps (RFC 3161 and OpenTimestamps).
- Evidence verification for third parties (`evidence verify` and the `VERIFY.md` kit), with the optional `evidence` extra.
- User guide in English and Spanish (`docs/en/` and `docs/es/`): how it works and where the code runs, the researcher's and the lead's guides, publishing and safeguarding the evidence, what to do when something happens, and four example teams.
- Release pipeline: `release.yml` publishes to PyPI by Trusted Publishing, with PEP 740 and GitHub attestations, a CycloneDX SBOM and a `requirements-lock.txt` with hashes in each GitHub Release; `nightly.yml` runs the contract suite against real GitHub and checks that the published template matches its render.
- Licensing and governance of the framework repository: `LICENSE` (Apache-2.0), `NOTICE`, `LICENSES/`, `REUSE.toml` (REUSE 3.3), SPDX headers in every Python file, `CONTRIBUTING.md` (DCO and AI-assistance policy), `CODE_OF_CONDUCT.md`, `SECURITY.md`, `AGENTS.md`, `CLAUDE.md`, the pull request template, the maintenance guide (`.github/MAINTAINING.md`) and the v0.1 specification in `spec/` (CC-BY-4.0).
