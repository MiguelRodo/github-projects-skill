# Agent guidance

For GitHub issue or Project-administration work, use the repository's
`github-projects` skill and read `.projects/project.md`.

For repository changes, also follow `CONTRIBUTING.md` and the issue that
authorises the work.

When preparing existing issues for deterministic `pj -i` administration, follow
`.agents/skills/github-projects/references/pj-queue-migration.md`. Keep ordinary
task prose separate from the structured queue authority comment.

<!-- github-projects:start -->
## GitHub issues and Projects

For GitHub issue or Project administration, use
`.agents/skills/github-projects/SKILL.md` and read
`.projects/project.md` before acting.
<!-- github-projects:end -->

## Coding and review

For coding and code review, read `.agents/skills/ponytail/SKILL.md` and use full
mode. Preserve this repository’s correctness, security and validation requirements.

## Engineering principles

Optimise for operational simplicity, reliability, reproducibility and
recoverability. Assume capable coding agents will maintain the
implementation. Additional implementation complexity is acceptable when
it demonstrably improves these properties or reduces human intervention.
Prefer the simplest design that achieves those outcomes. Avoid unnecessary
coupling, dependencies and failure modes. Preserve deliberate safeguards
unless they are redundant, obsolete or better addressed by a simpler design.

Keep scientific assumptions, statistical methods, data transformations
and analytical decisions transparent, independently testable and
understandable to human researchers.
