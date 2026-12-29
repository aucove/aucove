# When something happens

[User guide](README.md) › When something happens

You do not need to learn this beforehand. If it happens, the agent or CI tells you and suggests what to do.

## With your work

<details>
<summary>You are asked for changes</summary>

You come back with `/start` and the task number, fix it and submit again. It is a new round of the same submission, and it is sealed again.

</details>

<details>
<summary>You want to switch tasks</summary>

Tell the agent "switch to 24": it saves what is pending and brings up the other one. You can have up to 3 active tasks; those in review do not count.

</details>

<details>
<summary>You are away for a few days</summary>

A task expires after 14 days without activity, with a warning 3 days before; a correction of another person's part, after 2. Expiring deletes nothing: if you come back and save, it is still yours. If you do not come back, the lead can hand it to someone else, and your work is archived.

</details>

<details>
<summary>You need a new macro or reference</summary>

With LaTeX, the agent writes the explicit form and leaves the macro request for the paper's editor. References are added to Zotero and pasted into `pending.bib` in your part; the editor moves them into the shared bibliography.

</details>

<details>
<summary>You work from the browser</summary>

Everything works the same, except releasing a task, which is done from the terminal or from Claude Desktop. Open each session with a single repository: with several, the project rules are not loaded. Remember that on the web the code runs on a cloud machine that only sees the repo ([Where the code runs](how-it-works.md#where-the-code-runs)).

</details>

<details>
<summary>You use two GitHub accounts, or a shared computer</summary>

git usually has a single identity for the whole computer, and it may be that of your other account or of someone else. The commits that aucove makes are in your name anyway, because it uses the account of your token, and it tells you. So that the ones you make by hand are right too, run this in the project folder, with your name and your `noreply` address:

```bash
git config user.name "Your Name"
git config user.email "<number>+<your-username>@users.noreply.github.com"
```

Without `--global`, they apply only to that project. `aucove doctor` gives you the second command already filled in.

If a commit is already in the name of another account, validation points it out in the submission, and whoever merges it can delete that account's `Co-authored-by` line from the message.

</details>

## With other people

<details>
<summary>You see a mistake in someone else's part</summary>

Ask your agent to correct it. Here Luis finds a mistake in the introduction, which is Ana's:

> **Luis:** In the introduction, the sign in equation 3 is the wrong way round. Fix it.
>
> **Agent:** The introduction is Ana's. I can correct it in a separate task, and she will have to approve the change. Shall I open it?
>
> **Luis:** Yes.
>
> *The agent opens task 20 and starts, without waiting for anyone to accept it. Ana gets a notice. Luis submits as usual; Ana looks at the change on GitHub and approves it, and then the lead approves it and merges it.*

Nothing enters Ana's part without her approval, and the correction is recorded under Luis's name.

While Luis works there, nobody else can start a task in that part, so that the same thing is not done twice. That is why a correction expires sooner than other tasks: after 2 days without activity.

If someone is already working on that part, your agent tells you who it is and offers to leave them a note with the correction in their task, so they can include it.

</details>

<details>
<summary>Someone is correcting your part</summary>

GitHub tells you when they start, and your agent reminds you when you open a session. You do not have to do anything until the submission arrives. Then open it on GitHub, look at the change in the "Files changed" tab and press "Submit review" → "Approve", or "Request changes" with a comment. Merging it is up to the lead.

In the meantime you cannot start another task in that part. If you need it right away, tell your agent "release task 20", with the number of the correction: the part becomes free, and what that person had done is archived.

</details>

<details>
<summary>Your work clashes with another task</summary>

When you claim and when you submit, the agent compares your work with the active tasks. If it sees a possible clash, such as the same macro defined in two ways, it leaves it as a warning on the submission and mentions the lead. It blocks nothing: the lead decides, usually with a decision.

</details>

<details>
<summary>Someone changed something you use</summary>

Ask the agent to "update" to bring the new changes into your task. If the change is in a file that is not yours and it breaks your work, the agent does not fix it on its own: it escalates to the lead, and the task is marked as blocked, without expiring, until it is resolved.

</details>

<details>
<summary>Nobody reviews your submission</summary>

Ask the agent how it is going, with `/project-status`. Once 72 hours have passed since you submitted, or the time the lead has set, it shows as overdue. At twice that time, it suggests asking the deputy for the review, who can approve it too, or the owner of the part, if you corrected someone else's and only their approval is missing. Submitting again restarts the clock.

</details>

<details>
<summary>The shared version stops building</summary>

CI opens a notice with the suspect commits, and everyone sees it in `/project-status`. Whoever broke it submits a fix. When it builds again, the notice closes by itself.

</details>

<details>
<summary>The plan no longer fits</summary>

With `/direction` you propose the change and cite the affected question or hypothesis. The lead decides and edits the plan. The submissions that touch that part of the plan are flagged for a careful review.

</details>

## Data and people

<details>
<summary>Where does the project data go?</summary>

Raw data never enters the repository, whether it comes from simulations, measurements, surveys or clinical records. It stays where it already lives: your computer, the cluster, the hospital's server or a data repository. `data/README.md` says what it is, where it is and how to request access.

What reaches the repo is the analysis code, the aggregated results (tables, figures and metrics) and, in `provenance.yaml`, which script produced each result and the SHA-256 fingerprint of the data it used. No file in the repo can exceed 5 MiB; models and large datasets go to their own repository, such as Hugging Face, Zenodo or your institution's.

</details>

<details>
<summary>Can the agent see my data?</summary>

Using real data is normal. What changes with how sensitive it is, is whether the AI may see it. The lead sets this when preparing the project:

- **Public or internal**, unpublished but with no personal data, which is the most common case: yes. The agent can read and analyze it on your computer, with a commercial account or, if the group agreed to it, with a consumer account with training turned off.
- **Restricted**: personal data even if pseudonymized, health data, data under a confidentiality agreement or with ethics committee conditions. In v0.1 it is not given to the AI, except under an institutional zero data retention contract with the committee's approval, and always outside the repository. The usual approach is for the agent to help write the code with test data of the same shape (synthetic data) and for the person to run it on the real data, without AI, wherever it lives.
- **Local only**, data that cannot leave the institution: only with models that run on the institution's own infrastructure.

Remember that what the agent reads, including the output of the commands it runs, reaches the model ([Where the code runs](how-it-works.md#where-the-code-runs)).

</details>

<details>
<summary>Someone does not use AI</summary>

They can work with aucove without any agent. They do the same as everyone else in "Before the first day" (install aucove, create their token and clone the repo), except for the agent, and write their parts with the editor they prefer, such as TeXstudio or VS Code, inside the project folder. Their day looks like this:

```bash
aucove                                    # the board: tasks and parts
aucove claim 30                           # claims task 30 and creates its branch
# … edits their files with their editor …
aucove save -m "Clinical background" --ai-use none
aucove submit --summary "Background: Sepsis-3 criteria" --note-file ../note.json --ai-use none
```

`note.json` is their session note, a small file outside the project folder:

```json
{"done": "Wrote the clinical background with the Sepsis-3 criteria.", "next": "Add the criteria table."}
```

If they are asked for changes, they go back to the task with `aucove switch 30`, fix it, save and submit again. They review and approve on the GitHub website, like anyone else. Their commits say "AI-Use: none"; without that option they would be recorded as "undeclared".

</details>

<details>
<summary>Someone leaves the project</summary>

Before their access is removed, their evidence is exported: their copy of the seals, the records of their submissions and their parts. With that, they can later prove what they did and when.

</details>

<details>
<summary>There is a priority dispute</summary>

An arbitrator checks, without installing the project, that a file is exactly the one that was sealed on a given date: they use `aucove evidence verify` with that day's record and that file's opening. The rest of the work stays hidden.

</details>

## If something fails

<details>
<summary><code>aucove doctor</code> says that <code>owner-review.yml</code> is missing, or nobody can correct another person's part</summary>

The project was created with a version of aucove that did not bring that file yet. Everything keeps working as before: each person changes only their own parts. For someone else to be able to correct them, with the owner's approval, the lead does this:

1. Move the project to the new version, if that is not done yet. In a task of their own, install the version, raise `core` and `core_pin` in `project.yaml`, run `aucove init --regenerate` and submit.
2. Once it is merged, run `aucove init --regenerate` again in another task: now it adds `owner-review.yml` and `owner-review-trigger.yml`. In that same submission, change `AGENTS.md`, which tells the agent never to edit another part: copy sections 3, 4 and 5 from [the template's version](../../template/l10n/en/AGENTS.md). Until you do, `aucove validate` warns that those sections changed, without blocking anything.
3. Once it is merged, run `aucove init`, so that GitHub requires the owner's approval.

There are two submissions because the first one is still checked by the earlier version, which does not know the new files.

</details>

<details>
<summary><code>aucove doctor</code> says there is no token, or that GitHub rejected it</summary>

The token is missing, expired or was deleted. Create a new one and store it in `GH_TOKEN`, with [steps 5 and 6 of the initial setup](../../README.md#5-create-your-github-token), and reopen the terminal and your agent.

</details>

<details>
<summary>Your terminal sees the token, but your agent does not</summary>

In a new terminal, the check in [step 6](../../README.md#6-store-the-token-in-gh_token) says "GH_TOKEN ready", but `aucove doctor`, run by your agent, says there is no token. Your agent's app was opened before you stored the token, or it stayed open in the background:

1. Quit the app completely: Claude Desktop from its icon in the system tray (on macOS, Claude → Quit Claude); VS Code by closing all its windows.
2. Open it again and start a new session in the project folder.
3. Ask the agent to run `aucove doctor`.

On macOS, Claude Desktop opened from the Dock does not take your variables from `~/.zshrc`, even after a restart: store the token in its local environment editor, as [step 6](../../README.md#6-store-the-token-in-gh_token) says. Open VS Code with `code .` from Terminal.

</details>

<details>
<summary>In Codex, aucove says your token is missing, but your terminal sees it</summary>

Codex does not pass `GH_TOKEN` to aucove if its configuration does not name it. `aucove doctor` warns about it in `mcp_config`. The lead adds `env_vars = ["GH_TOKEN"]` to `[mcp_servers.aucove]` in `.codex/config.toml`, as in [If you use Codex](setup-with-your-agent.md#if-you-use-codex), and each person opens a new Codex session.

</details>


<details>
<summary>The token is new, but GitHub says you do not have permission</summary>

Most likely the organization has not approved it yet. The lead approves it in the organization: Settings → Personal access tokens → Pending requests. If that is not it, check that the token includes the project repo. If `aucove doctor` says that GitHub does not show the repo, also look at the token's Resource owner: it has to be the project's organization. If it is your account, create another one, because the owner cannot be changed.

</details>

<details>
<summary>aucove says that your GitHub account has no verified email address</summary>

Without a verified email, GitHub lets you read the repo, but not open tasks or submissions or comment, and sometimes not push your branch either. It can happen even if it worked before, if your address is no longer verified. Go to [Settings → Emails](https://github.com/settings/emails), click **Resend verification email** under your address and open the link you receive. Then repeat what you were doing: your work and your token stay the same.

If aucove only shows `Validation Failed` when you propose a task, check your email on that page too.

</details>

<details>
<summary>The agent does not see the project context</summary>

Run `aucove doctor` in the terminal before editing: it says what is missing (the installation, the token or the permissions) and how to fix it. Also check that you opened the agent inside the project folder.

</details>

<details>
<summary>aucove is not installed or the version does not match</summary>

The agent stops and asks you to install it with the command from the guide. It does not install it on its own.

</details>

<details>
<summary>The agent sees a different version of aucove than your terminal, or cannot find it</summary>

On Windows, Claude Desktop is a packaged app: whatever is installed from inside it, by the agent or from its Terminal panel, stays in a private copy that only that app sees and that hides the one you install from PowerShell. `aucove doctor`, run from PowerShell, tells you whether it exists and where. To remove it:

1. Quit Claude Desktop from its icon in the system tray.
2. In a PowerShell opened from the Start menu, check whether it exists; if it shows nothing, there is no copy:

   ```powershell
   Get-Item "$env:LOCALAPPDATA\Packages\Claude_*\LocalCache\Roaming\uv\tools\aucove"
   ```

3. If it exists, delete it with `Remove-Item -Recurse -Force` followed by the path that step 2 showed, in quotes.
4. Open Claude Desktop and ask the agent to run `aucove --version`: it must show the same version as your PowerShell.

From then on, install and update aucove only from PowerShell.

</details>

<details>
<summary>Updating aucove on Windows stops with "Access is denied (os error 5)", and then aucove does not start</summary>

The update ran with your agent's app open. Its aucove server kept the installed copy in use, and uv could not delete its `Scripts` folder: the previous version was already removed and the new one was left half installed. Since then, `aucove --version` says `No module named 'aucove'`. To repair it:

1. Quit your agent's app; Claude Desktop, from its icon in the system tray.
2. In a PowerShell opened from the Start menu, repeat the commands of ["4. Install aucove"](../../README.md#4-install-aucove), but with `uv tool install --force --reinstall` instead of `uv tool install`.
3. Open another terminal and check with `aucove --version` that it shows the new version.
4. Open your agent again.

</details>

<details>
<summary><code>aucove status</code> shows a task with <code>parts: -</code></summary>

aucove cannot read the task's form, almost always because its text repeats a heading, such as `### Definition of done` (`### Criterio de terminado` in a project in Spanish, where you see `partes: -`). Until then the task has no parts, and it cannot be accepted or claimed. Whoever proposed it, or the lead, fixes it on GitHub: open the Issue, press the three dots → **Edit**, leave a single heading for each section, with the conditions under the one for done, and save. Then `aucove status` shows its parts.

</details>

<details>
<summary>The submission does not build the PDF on your computer because Perl is missing</summary>

On Windows with MiKTeX, `latexmk` needs Perl, which MiKTeX does not include. With `compile_on_submit: if_available` in `project.yaml`, the submission then skips the build on your computer (the `local-build` check stays at `skip`); if it stops at `local-build` saying that MiKTeX cannot find Perl, what it already did stays saved and it resumes from there. CI builds the PDF anyway. To build on your computer too, install [Strawberry Perl](https://strawberryperl.com/) in a terminal opened from the Start menu, with `winget install --id StrawberryPerl.StrawberryPerl -e`, and restart your agent's app, which only sees what was installed before it opened. If you do not want to build on your computer, submit from your terminal with `aucove submit --no-compile`.

</details>

<details>
<summary>In a public repo, the checks of the submissions never arrive, and Actions says "Startup failure"</summary>

Since 2 December 2026, GitHub blocks in public repos the event that the checks of aucove use, unless the repo allows it with a policy. Without them nothing can be merged. `aucove init` creates that policy: if the project is older, the lead updates aucove and runs `aucove init` again. The submissions that were already open are validated with their next change, or when their PR is closed and reopened.

</details>

<details>
<summary><code>main</code> turns red because <code>aucove/base-audit</code> ends with <code>permission</code></summary>

After a submission is merged, the `aucove/base-audit` job of the `main-broken` workflow says "The audit did not finish (`permission`)", also when you run it again. The rest passes, the validation, the PDF and the seal, so you can keep working. It is an aucove bug in the projects whose `.github/workflows/main-broken.yml` does not let that job read the checks of the merged submission: in the `audit` job, the permissions line says

```yaml
    permissions: { contents: read, pull-requests: write, issues: write }
```

The lead changes it by hand, in a task of theirs, to

```yaml
    permissions: { contents: read, pull-requests: write, issues: write, checks: read, statuses: read }
```

and submits the task as usual. The agent does not edit `.github/`, so you make that change yourself. From the next merge on, the audit finishes.

</details>

<details>
<summary><code>aucove/validate</code> fails in the submission that raises <code>core_pin</code>, or <code>aucove/expire-claims</code> fails every day</summary>

In the submission, `aucove/validate-pin` stays green, but `aucove/validate` says that it could not evaluate `schemas`, `roles-sync` and `generated-sync` because the report of the `pin` job is not a valid envelope. And the scheduled `aucove/expire-claims` job ends with `E_CONFIG_POLICY_UNAVAILABLE` (`origin/HEAD`, `ref_missing`). It is an aucove bug up to 0.1.0rc7: in GitHub Actions it looked for the base branch in a reference that the checkout does not create.

It is fixed by moving the project to 0.1.0rc8 or later. The lead, in a task of their own, installs the new version, raises `core` and `core_pin` in `project.yaml`, runs `aucove init --regenerate` and submits. That submission already passes `aucove/validate`, because the `pin` job runs with the new version, and `expire-claims` works again once it is merged. The workflows do not need to change.

</details>

<details>
<summary>The sealing says that a merge was left without the project signature</summary>

The job summary, a yellow warning in Actions and the comment on the submission say so, with the reason. The record was sealed anyway, because the date comes first, and the signature of the milestone index covers it later. So that the next ones are signed:

- `no_secret`: the secret `AUCOVE_EVIDENCE_KEY` is missing from the `aucove-evidence` environment. Add it with [step 3](project-signature.md#3-with-ci-mode-keep-the-key-on-github).
- `key_mismatch`: the key in the secret is not a current key of `project.yaml`, for example because you changed it in one place and not in the other. Check that both match.
- `sign_failed`: the secret is not an `ssh-ed25519` key without a passphrase. Upload it again without the passphrase.

</details>

<details>
<summary><code>init</code> stops because the project key is a secret of the repo or of the organization</summary>

A workflow on any branch can read a secret of the repo or of the organization, so the key cannot be there. Delete it on GitHub (Settings → Secrets and variables → Actions), put it in the `aucove-evidence` environment ([step 3](project-signature.md#3-with-ci-mode-keep-the-key-on-github)) and run `aucove init` again. If the key was exposed, change it.

</details>

<details>
<summary><code>init --repo</code> says that the folder or the repo is not empty</summary>

`init --repo` only creates the project in an empty folder and for an empty GitHub repo, so that it overwrites nothing. If the folder has files, use another one or empty it; system files (`.DS_Store`, `Thumbs.db` and `desktop.ini`) do not count. If the repo already has commits, for example because you created it with a README, delete it and create it again with nothing in it. If it already has the project, clone it and run `aucove init`, without `--repo`, inside the clone.

</details>

<details>
<summary><code>init --repo</code> says that git does not have your credentials, or GitHub rejects the push</summary>

`init` pushes the project with the GitHub session that git has already saved, without asking for it. If the error says `git_credentials`, git does not have yours: run `git ls-remote https://github.com/<organization>/<repo>.git` once in your terminal, which opens the browser to sign in with Git Credential Manager ([step 3 of the initial setup](../../README.md#3-git-and-your-identity)), and run `init` again. If GitHub rejects the push with `permission` or with `workflow_permission`, git pushed with credentials that cannot write to the repo or create workflows. This happens, for example, if you set up git with `gh auth setup-git` and have `GH_TOKEN`: GitHub CLI gives git that token, which cannot create workflows. Remove that setting with `git config --global --unset-all credential.https://github.com.helper`, sign in with `git ls-remote` and run `init` again. In both cases `init` leaves the folder empty, so it is enough to run it again.

</details>

<details>
<summary><code>init --repo</code> says that git does not have your identity</summary>

git needs your name and email for the `init` commit, and it does not have them for your account: perhaps you set them only inside another repo. Set them with your `noreply` address ([step 3 of the initial setup](../../README.md#3-git-and-your-identity)) and run `init` again: the folder is still empty.

</details>

<details>
<summary>You lost the project key, or it was stolen</summary>

Give the key an end date and create another: [Changing the key, or revoking a stolen one](project-signature.md#changing-the-key-or-revoking-a-stolen-one). What was signed and sealed before that date stays valid.

</details>
