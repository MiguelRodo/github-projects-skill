# GitHub Projects made easier

This repository provides one shared skill for ChatGPT, Codex and other agents that work with GitHub issues and Projects. Once a repository is set up, ordinary requests can stay short:

- `What should I work on next?`
- `Set example#313 to P2.`
- `Organise the existing issues and show me what changed.`

The optional [`projects` Go CLI](docs/cli.md) handles repeated operations that
benefit from one tested implementation. It validates the `.projects/` contract,
reads complete Project item sets, and supports issue and Project item changes
with a plan before applying them and an independent check afterwards. It can
also report whether a newer release exists.

## Which tool do I need?

| Goal | Start here |
| --- | --- |
| Ask an agent to manage issues in a repository | Install the `github-projects` skill in that repository and run the [guided setup](#2-install-the-skill-in-the-repository). |
| Check existing settings locally | Run `bash .agents/skills/github-projects/scripts/validate-contract.sh .` in the configured checkout. |
| Preview and apply changes from the terminal | Install the optional CLI [in your home directory](docs/cli.md#install-in-your-home-directory) or [through APT](docs/cli.md#install-on-ubuntu-or-debian). |
| Launch an agent in a local planning workspace | Install [pj](https://github.com/MiguelRodo/pj) separately. |
| Set up a whole project across Drive, GitHub and ChatGPT | Use [project-bootstrap](https://miguelrodo.github.io/projects/) from the separate `MiguelRodo/projects` repository. |

Release maintainers should use the [Go release and APT guide](docs/releasing.md).

## Install or update the optional CLI

On Linux (including HPC), macOS and Windows, the
[standalone installer](docs/cli.md#install-in-your-home-directory) verifies a
[GitHub Release](https://github.com/MiguelRodo/github-projects-skill/releases)
and installs `projects` under your home directory. Select `latest` or a specific
stable version. No checkout or administrator access is needed.

Run `projects update check` for a read-only release check. Version 0.6.0
predates `self-update`. Check `projects --help` before following the
[standalone update and rollback instructions](docs/cli.md#update-a-standalone-release).
For a managed installation, use its package manager. The CLI and the
[repository skill](#update-the-installed-skill) have separate update commands.

## Before you start

For the Linux setup below, use Git, Bash, Python 3 and [GitHub CLI](https://cli.github.com/) 2.96 or newer on the computer where the repository is checked out. Check GitHub CLI with:

```text
gh --version
gh skill install --help
```

The commands below are one line each. They work in Bash, Git Bash and WSL. They also work from PowerShell when `bash` is installed and available as a command.

Sign in to GitHub CLI if you have not already done so:

```text
gh auth login --web --scopes "project,read:org"
```

If you are already signed in but have not granted Project access, add the permissions instead:

```text
gh auth refresh --scopes "project,read:org"
```

Then check the active login:

```text
gh auth status
gh api user --jq .login
```

The initializer checks authentication and Project access again before asking any questions.

## 1. Create or find the GitHub Project

Open the **Projects** tab on your GitHub profile or organisation. Create the Project if it does not exist yet.

Keep the Project number handy. It is the number after `/projects/` in the web address:

```text
https://github.com/users/example/projects/40       Project number 40
https://github.com/orgs/example-org/projects/12    Project number 12
```

If one repository manages several Projects, have the first Project number ready. The initializer will add it and then ask whether you want to add another.

## 2. Install the skill in the repository

From the root of your Git checkout, install the skill for this repository.
A user-wide installation alone does not put the scripts in this checkout.

```text
gh skill install MiguelRodo/github-projects-skill github-projects --agent universal --scope project --pin main
```

Run the next command when you want to connect the repository to a Project.
It can write `.projects/project.md` and `AGENTS.md`. If the optional `projects`
command is installed, guided setup can also apply fields and the Backlog view
on GitHub. Organisation-wide schema changes require separate approval.

```text
bash .agents/skills/github-projects/scripts/init-project.sh
```

Before the questions begin, the initializer explains what it will configure. It discovers the repository, its privacy, the Project title and whether its owner is a GitHub user or organisation. It asks only:

- whether other people work with you on the Project;
- whether the repository uses one Project or several;
- for each Project you add, its owner, number, Project key and routing label.

This covers personal or collaborative repositories with one Project or several. Repository and Project privacy are discovered separately from GitHub.

For one Project, it creates `.projects/project.md` and adds a small starting section to `AGENTS.md`. It does not print the whole contract or ask you to edit either file.

For several Projects, it creates a validated dispatcher first. It then offers to add one Project, discovers the live Project, asks for the routing identity, creates its child contract and asks whether to add another. If you stop before adding one, the empty dispatcher is saved safely but cannot yet resolve ordinary Project requests. Rerun the initializer to continue.

The initializer writes only topology, routing, governance and field locations into the repository contract. Shared Class / Issue Type, Priority and Status semantics stay in the skill rather than being copied into every contract.

When the `projects` CLI is available, onboarding also reconciles the standard field profile and the `Backlog` view, with independent readback. Organisation-wide Issue Type or Priority changes are planned and reported but are never applied without a separate explicit `--allow-organization-schema` action. If `projects` is not installed, repository onboarding still completes and reports that the live profile remains pending.

Finally, it asks whether it may stage, commit and push only these onboarding files. If committing or pushing fails, the local work is kept and the initializer prints the command to continue. Saying no simply leaves the files for you to review. Commit and push the installed skill and configuration before expecting a remote chat or agent to retrieve them.

## 3. Set up a chat interface

Create or open a [ChatGPT Project](https://chatgpt.com/projects), make the GitHub repository available to it, and paste this into the Project instructions:

> For work concerning a GitHub repository, especially reading or updating GitHub issues or Projects, first retrieve and follow the target repository's `AGENTS.md`. Follow the skill and configuration files it references. If the repository or `AGENTS.md` is unavailable, say so rather than guessing.
>
> Treat my prompt as the desired outcome. If this chat cannot make an authorised GitHub issue or Project administration change, follow the repository's configured handoff. When its local Chat queue is enabled, mark the existing task issue for bounded administrative reconciliation, or create a temporary administration handoff, and add the authority comment described by the skill and report the change as queued. Queue mode is administrative-only by effect: it never authorises repository implementation, and ordinary task prose in a queued issue must not stop that issue's administration. Otherwise return the smallest executable command block with an independent result check.

You can then ask for the result you want. A request for a specific change supplies
authority for that change. For broad organisation, ask for a proposal first and
approve it before the chat applies it. The chat performs supported changes and
uses the configured handoff for anything its GitHub connection cannot do.

The [provider instruction reference](skills/github-projects/references/provider-project-instructions.md)
contains the reusable wording. For the full Drive, registry and ChatGPT setup,
start with the [project guide](https://miguelrodo.github.io/projects/).

## 4. Set up an execution-capable agent

Codex cloud is one execution-capable option. Open [Codex environments](https://chatgpt.com/codex/settings/environments), create an environment and choose the repository.

Use this setup command:

```text
bash .agents/skills/github-projects/scripts/setup.sh
```

Create a [classic GitHub personal access token](https://github.com/settings/tokens/new), give it an expiry, and select the `repo`, `read:org` and `project` scopes. If the organisation uses SSO, authorise the token for that organisation.

In the Codex environment:

- add the token as an environment variable named `GH_TOKEN`, not a setup-only secret;
- enable internet access during the agent phase;
- allow `github.com` and `api.github.com`.

Environment variables remain available while the agent works, whereas setup-only secrets do not. The [official Codex environment guide](https://developers.openai.com/codex/environments/cloud-environment) explains these settings.

## Add another GitHub Project

If the repository already has a dispatcher (`Mode | dispatcher` in
`.projects/project.md`), rerun the initializer from its root:

```text
bash .agents/skills/github-projects/scripts/init-project.sh
```

It preserves existing routes and child contracts, discovers the additional
Project and asks for its key and routing label. Validate the result, review the
diff and commit and push the configuration through the repository's normal
workflow; the initializer then applies or reports the same standard live setup
for that route.

For a single-Project contract, rerunning the initializer preserves that setup
and exits. Ask the agent to propose a conversion to a dispatcher that keeps the
existing Project's field mappings, governance and membership, then adds the
new route. Approve the concrete conversion before it is applied. Do not delete
the existing contract to start over. If the new Project belongs to a different
repository, install and initialise the skill there instead.

## Complete queued Chat administration locally

New resolved contracts include the historical
`Chat implementation label | pj:implement-chat`. Despite that label name, the
[local queue](skills/github-projects/references/local-implementation-queue.md)
is administrative-only. To prepare existing issues so routine administration is
machine-checkable, follow the [deterministic queue migration guide](skills/github-projects/references/pj-queue-migration.md).

The boundary is an effect boundary, not a request-type boundary. Queue mode
never performs the substantive work a task represents: no repository file edits,
product or configuration changes, implementation tests, task measurements or
analysis, implementation branches or pull requests, and no delegation of that
work to another coding agent. It may still use any tooling, including the
`projects` CLI, `gh`, REST, GraphQL and shell or Python helpers, because the
restriction applies to the resulting effects.

Queue mode accepts two shapes:

- an existing ordinary task issue marked with the configured label, reconciled
  for its own GitHub or Project administration; and
- a temporary handoff for an authorised mutation the current surface cannot make.

A labelled issue authored by the currently authenticated GitHub user is sufficient authority only where the resolved contract establishes solo administration. In collaborative or shared governance, and whenever governance is missing or ambiguous, require an unedited `PJ implementation authority:` comment from that same account stating the administrative delta itself, because the issue body is mutable collaborative text.

Ordinary imperative prose, such as "Build X", "Measure Y" or "Fix bug Y", describes the work the task represents and never causes the issue's administration to be skipped. Apply and verify only the administrative instruction the authority establishes, then remove the label. Do not close the underlying task issue merely because its administration is complete.

A temporary handoff still needs the configured label and a separate unedited `PJ implementation
authority:` comment stating the bounded administrative goal, and may be closed once the mutation is verified.

Install the local launcher using the
[pj operator guide](https://github.com/MiguelRodo/pj),
keep the managed repository checkouts and contracts in its workspace, and run:

```text
pj -i
pj -i --repo example/repository
```

The optional selector limits processing to the exact managed issue repository.
The local agent performs and independently verifies GitHub/Project
administration only. Substantive task work requires a separate explicit
non-queue invocation.

## Issue Type / Class defaults

The skill uses one classification dimension for the kind of work. The starter vocabulary is `Task`, `Bug`, `Enhancement`, `Data`, `Analysis`, `Deliverable`, `Documentation` and `Epic`.

`Task` is the ordinary fallback. Use a more specific type when the distinction improves planning. `Data` covers source-data acquisition and stewardship as well as transformation, validation and production of derived analysis-ready data. `Deliverable` supersedes `Report` and means one bounded formal output or event that is handed over, submitted, presented, released, assessed or otherwise consumed as an output. That includes reports, manuscripts, presentations, posters, submissions, grant applications, protocols, handovers and software releases.

`Epic` is deliberately narrow: use it for a broad coordination outcome that stays useful while several independently meaningful pieces of work are managed separately. Top-level issues do not need to be Epics, and parenthood does not imply Epic. A Deliverable, Analysis or Task may have children and keep its own type.

`Research` is not a default type. Ordinary exploratory or decision work can normally be a Task, analytical investigation can be Analysis, and work developing an existing method or system can be Enhancement. Repositories may still keep a deliberate local type when it adds useful meaning.

The active model does **not** use Workstream as a standard dimension. Routing or sub-project labels answer where the issue belongs; Issue Type/Class says what kind of work it is; native parent/sub-issue relationships carry scope and decomposition; Priority, Status and Due date carry planning state. Existing custom Workstream fields in older Projects are legacy/unmanaged unless a repository deliberately keeps them as non-standard metadata.

GitHub Milestones are optional for genuine shared checkpoints such as releases or submissions. They are not a replacement Workstream taxonomy, and a single formal output often needs only a Deliverable issue plus a due date.

Preferred colours make repeated types easier to recognise, but colour is presentational. Reuse provider-supported colours when there are more categories than distinct colours.

See the full [Issue Type and Class design guide](skills/github-projects/references/issue-types.md) for type meanings, hierarchy rules and migration guidance.

## Issue write-up styles

A resolved Project contract may set how much the agent reshapes an issue during creation or a substantial rewrite:

- `direct` derives the title and, when the supplied material supports one, a description, and fixes spelling and grammar without further rewriting or expansion;
- `tidy`, the default, may reword and organise supplied material but cannot add substantive information;
- `unrestricted` may add useful detail grounded in the request and required project sources.

The latest explicit instruction in the current request takes precedence. Existing contracts that use the retired `minimal` name should change it to `direct`.

## Issue prose style

A separate contract row controls how issue prose reads, regardless of the write-up level:

```text
| Issue prose style | natural-direct |
```

`natural-direct` is the default. It keeps GitHub titles and bodies plain, individual and easy to scan: UK English, natural sentence length, useful rather than templated Markdown, no added certainty, and no generic AI preambles or inflated wording. `Issue write-up style` still controls whether the agent is `direct`, `tidy` or `unrestricted`; the prose rule applies after that content boundary is respected.

## Update the installed skill

Run this in the repository and commit the changed files:

```text
gh skill update github-projects
```

Updating the shared skill does not replace `.projects/project.md` or a repository-specific `.projects/setup.sh`.

## Maintaining this repository

For `MiguelRodo/github-projects-skill` itself, the canonical skill is under `skills/`. Its Codex setup command is:

```text
bash skills/github-projects/scripts/setup.sh --install-skill-from .
```

The shorter operator guide is in [the skill README](skills/github-projects/README.md). [Issue #1](../../issues/1) contains the roadmap and [issue #67](../../issues/67) records the current architecture.

The [current architecture](docs/architecture/v1-boundaries.md) describes the
supported Markdown contracts and CLI. Files under `docs/spec/`, `schemas/` and
`examples/` retain the older `projectctl/v1` design as historical material; they
are not configuration instructions for `projects`.

The [live smoke test](docs/live-smoke.md) exercises the `projects` CLI against
a disposable sandbox repository and Project with the maintainer's own `gh`
login; it is not run in CI.

Changes use GitHub issues and pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md). This project uses the [MIT Licence](LICENSE).
