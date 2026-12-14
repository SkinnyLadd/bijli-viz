# Repository workflow

This guide is for contributors working in an editor, Codex, or Claude Code.

## Read the repository

Start with [README.md](../README.md), [CONVENTIONS.md](../CONVENTIONS.md), and [project context](PROJECT_CONTEXT.md). Consult the [dataset report](REWD_P_Dataset_and_Selection_Report.md) for measurement meaning and the [project statement](../references/Project_Statement.pdf) for assessment requirements.

[AGENTS.md](../AGENTS.md) gives coding agents the same reading order. [CLAUDE.md](../CLAUDE.md) imports it with `@AGENTS.md`, keeping one set of project instructions.

## Open the project

Open the repository root in your editor, or run `codex` or `claude` there once the client is installed and signed in. Keep the root instruction files beside README.md.

Inspect local files before a data-dependent task. Use the [data access instructions](../data/DATA_ACCESS.md) to acquire and verify the pinned inputs. Git-ignored data does not travel with a clone or appear in another environment.

## Perform a scoped change

1. Establish the task's inputs, required behavior, and observable completion criteria.
2. Read the relevant existing files and preserve other contributors' changes.
3. Implement the smallest complete solution that meets the task.
4. Run appropriate checks and report their actual results.
5. Update affected documentation and PDF exports, check links, and review the diff.

If an input is missing or a feature cannot be finished, state the specific blocker and leave the unfinished behavior out of the interface and the documentation, as the complete-feature and no-overengineering rules in CONVENTIONS.md require.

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

Track changes through focused commits. When switching tools or contributors, check out the intended branch and review its current files. Keep concurrent work on separate branches or worktrees, and review it before combining.

Keep shared rules in CONVENTIONS.md, current scope in PROJECT_CONTEXT.md, and dataset detail in the dataset report. Explain methods clearly enough that each team member can defend the observations, comparisons, and limitations.
