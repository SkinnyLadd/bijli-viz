# Project conventions

These rules apply to documentation, analysis, code, and visualizations in this repository. The official [project statement](references/Project_Statement.pdf) governs assessment requirements.

## 1. Self-contained documentation

- Write for someone who has only this repository. State the relevant facts directly.
- Internal references must point to files that exist in the repository. Use relative Markdown links and update them when files move.
- Do not rely on conversations, external generated reports, or undocumented decisions. Cite original external sources when factual attribution is needed; distinguish source URLs from repository files.
- Omit administrative confirmation dates, progress timestamps, and narrative about how instructions were received. Retain observation dates, source versions, and actual execution metadata when they are necessary to interpret or reproduce results.
- Keep one main location for each fact or rule. Link to it instead of copying long passages into several documents.
- Use clear headings, consistent terms, plain language, and tables where they help comparison. Explain enough to support understanding without repeating disclaimers or status notes.

## 2. Current capability only

- Describe only files, commands, outputs, and functionality that exist and have been checked.
- A feature must be complete within its agreed scope or absent from the deliverable. Complete means its required inputs, behavior, outputs, integration, and relevant failure cases work together.
- Do not expose placeholder controls, dummy results, unfinished execution paths, or claims that an unavailable feature works.
- Do not promise future features or use "coming soon" language. Research questions may be recorded as questions; they are not commitments to build a feature.
- If a task cannot be completed, state the specific blocker and the actual state. Do not present partial work as finished or manufacture evidence of success.

## 3. No overengineering

- Use the simplest design that meets a demonstrated requirement.
- Add a dependency, abstraction, service, framework, or configuration layer only when it solves a current problem.
- Avoid speculative infrastructure, generic platforms, unnecessary wrappers, and scaffolding for unrequested features.
- Prefer readable, direct code and small, complete changes. All three team members should be able to explain the implementation.

## 4. Evidence and data integrity

- Separate source descriptions, recorded findings, newly executed results, and hypotheses. Never invent statistics, tests, screenshots, or student contributions.
- Verify actual files and inputs before claiming that an analysis ran. A documented result alone does not make a computation reproducible.
- Preserve original inputs. Keep derived results distinguishable from raw data and document substantive transformations where they are implemented.
- Preserve units, observation levels, keys, denominators, and coverage. Do not silently turn missing or unmonitored values into zero.
- Treat observational relationships as associations unless stronger evidence supports a causal claim. Make the population and limits of a result clear.
- Keep credentials and sensitive data out of commits. Check source terms before redistributing data.

## 5. Code and verification

- Prefer a straightforward Python workflow for analysis; use another tool when it has a clear practical benefit. Do not add a stack solely to demonstrate complexity.
- Use descriptive names and short comments that explain non-obvious choices. Avoid comments that merely repeat the code.
- Use portable paths and record real dependencies and execution commands when runnable code exists.
- Verify changes at a level appropriate to their effect. Tests should check meaningful behavior, not mirror the implementation or create unnecessary work.
- Report only checks that actually ran, including material limitations or failures.

## 6. Visualization and interpretation

- Every visualization must answer an identifiable analytical question.
- Use accurate units, readable labels, suitable scales, and accessible colors with additional cues where needed.
- Display relevant coverage and sample support. Avoid comparisons based on incompatible observations or unexplained filtering.
- Interactive controls must perform a useful, fully implemented action. A decorative filter does not count as analytical interactivity.
- Keep factual observations separate from possible explanations and recommendations. The team owns and reviews the interpretation.

## 7. Repository maintenance

- Update affected documentation when behavior or evidence changes. Remove inaccurate claims instead of preserving them as promises.
- Keep Markdown reports and their PDF exports consistent. Check internal links and references before delivery.
- Preserve other contributors' work, review the diff, and keep each commit focused on a coherent change.
- Use Git history for change chronology rather than adding administrative timelines to project documents.

## 8. Git workflow

- Write commit subjects as `type(target): short description`. Choose a type that reflects the change and name what it affects, such as `feat(visualization): add hourly load profiles`, `fix(data): preserve missing readings`, or `chore(repo): document Git conventions`.
- Work on a dedicated branch for each task. Name it `type/branch-name`, using a short, lowercase, hyphen-separated name, for example `feat/hourly-load-profiles`, `fix/missing-readings`, or `chore/git-conventions`.
- Open a pull request from the task branch into `main` and review it before merging. Reserve direct pushes to `main` for exceptional, minimal-risk changes.
- Run a documentation check before a pull request is merged. Confirm that internal links and heading anchors resolve, that every quoted figure matches the current script output, that release names and script checksums match the current build, and that no document describes behaviour the change removed. Record the result in the pull request.
- Get explicit confirmation before pushing any branch unless the user has already authorized that push. This rule also applies to direct pushes to `main`.
