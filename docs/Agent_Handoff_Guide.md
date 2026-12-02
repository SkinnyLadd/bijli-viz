# Repository workflow

This guide applies to contributors using an editor, Codex, or Claude Code. The repository files provide the shared project context.

## Read the repository

Start with [README.md](../README.md), [CONVENTIONS.md](../CONVENTIONS.md), and [project context](PROJECT_CONTEXT.md). Consult the [dataset report](REWD_P_Dataset_and_Selection_Report.md) for measurement meaning and the [project statement](../references/Project_Statement.pdf) for assessment requirements.

[AGENTS.md](../AGENTS.md) gives coding agents the same reading order. [CLAUDE.md](../CLAUDE.md) imports it with `@AGENTS.md`, keeping one set of project instructions.

## Open the project

Open the repository root in your editor. For an installed and authenticated terminal client, run either `codex` or `claude` from that directory. Keep the root instruction files alongside README.md.

Inspect local files before a data-dependent task. The [data access document](../data/DATA_ACCESS.md) identifies the original sources and explains what is absent. Local ignored data do not travel with a Git clone or automatically appear in another execution environment.

## Perform a scoped change

1. Establish the task's inputs, required behavior, and observable completion criteria.
2. Read the relevant existing files and preserve other contributors' changes.
3. Implement the smallest complete solution that meets the task.
4. Run appropriate checks and report their actual results.
5. Update affected documentation and PDF exports, check links, and review the diff.

If required inputs are missing or a feature cannot be completed, describe the specific limitation. Keep unavailable behavior out of the delivered interface and capability descriptions. Follow the complete-feature and no-overengineering rules in CONVENTIONS.md.

## Starting instruction for a coding agent

```text
Read AGENTS.md, CONVENTIONS.md, and docs/PROJECT_CONTEXT.md.
Inspect the files relevant to the task and identify the actual inputs available.
Use docs/REWD_P_Dataset_and_Selection_Report.md for dataset interpretation.

Carry out the requested task within its agreed scope. Deliver complete,
verified behavior or explain the specific blocker. Report changed files,
checks actually run, and the resulting state. Update existing documentation
where the change affects it. Do not invent data, execution results, or features.
```

## Keep changes understandable

Use focused commits and Git history for change tracking. When changing tools or contributors, use the intended branch and review its current files. If work is concurrent, separate changes through branches or worktrees and review them before combining them.

Keep shared rules in CONVENTIONS.md, current scope in PROJECT_CONTEXT.md, and dataset detail in the dataset report. Explain methods clearly enough that each team member can defend the observations, comparisons, and limitations.
