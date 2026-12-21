# Working with issues

**Every piece of work starts as a GitHub issue and ends as a PR that closes it.** If it's not in an
issue, it's not happening. This keeps four people (and their AI agents) from colliding.

## Lifecycle

```mermaid
flowchart LR
  A[Open issue<br/>from template] --> B[Triage<br/>area · priority ·<br/>milestone · assignee]
  B --> C[Branch<br/>NN-short-name]
  C --> D[Draft PR early<br/>Closes #NN]
  D --> E[Review<br/>1 approval]
  E --> F[Squash merge<br/>to main]
  F --> G[CI deploys docs<br/>issue auto-closes]
```

## 1. Open an issue

Use a template (blank issues are disabled):

| Template | Use it for |
|---|---|
| **Task / feature** | Anything that ends in a PR. Keep it to 1–2 days; split bigger work. |
| **Bug** | Something broken. Include the prompt / `scene.json` if generation is involved. |
| **Spike / research** | Time-boxed question (e.g. "can we capture frames on the emulator?"). Ends in a written answer. |
| **Decision (ADR)** | Anything that changes a shared contract or architecture. See [Decisions](../decisions/index.md). |
| **Docs** | Missing or wrong documentation. |

## 2. Triage

New issues get `status:triage`. At the daily sync (or async, whoever sees it first) set:

- **one** `area:*` label → routes it to the [area owner](index.md)
- a priority: `P0` blocks the demo · `P1` needed for submission · `P2` nice to have (cut first)
- a **milestone** (W1 … W7)
- an **assignee**, then remove `status:triage`

Waiting on someone else? Add `status:blocked` and write *what* it's waiting on.

## 3. Branch & PR

```bash
git switch -c 42-validator-repair-retry      # <issue number>-<short-name>
# ...work...
git push -u origin HEAD
gh pr create --draft --fill                  # body: "Closes #42"
```

- Open the PR as **draft early** so others can see direction.
- Commit messages: imperative, reference the issue: `Add one-shot repair retry (#42)`.
- Mark ready when the issue's acceptance criteria are met.

## 4. Review & merge

- **One approval** required; two for [cross-cutting contracts](index.md#cross-cutting-contracts).
- Reviewer checks the acceptance criteria in the issue, not personal style.
- **Squash merge** into `main`. `Closes #N` auto-closes the issue.
- Never push directly to `main` (enable branch protection in repo settings).

## Project board

Create a GitHub Project (board view) with columns **Todo → In progress → In review → Done**, and turn
on its built-in workflows: *item added → Todo*, *PR opened → In review*, *closed → Done*. Group by milestone
to see the week at a glance.

## AI agents & issues

Agents (Claude Code, etc.) work well against issues because acceptance criteria are explicit:

- Read `AGENTS.md` (and `CLAUDE.md`, which delegates to it) for repository rules, hard constraints, and the documentation outline.
- Paste or link the issue as the agent's task: `gh issue view 42`.
- The agent works on the issue's branch and opens the PR. A **human** reviews and merges.
- Note agent-generated code in the PR description. It helps the Devpost "how it was built" write-up.

## One-time repo setup

```bash
gh auth login
./scripts/setup-github.sh            # creates labels + W1–W7 milestones
```

Then in **Settings → Pages**, set *Source* to **GitHub Actions**, and in **Settings → Branches**
protect `main` (require a PR, 1 approval, and the `Docs / build` check).
