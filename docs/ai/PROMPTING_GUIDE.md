# Prompting guide

Working rules for Claude Code on a long hardware project, taken from building this chip. How the work was run and what it cost: [AI_USAGE.md](../AI_USAGE.md).

## Rules

| Do | Don't | Instead | Why (one line) | Example from this project |
|---|---|---|---|---|
| Keep rules and handoff in files | Repeat rules and history in each prompt | Standing rules in CLAUDE.md, machine-local ones in a gitignored CLAUDE.local.md, a run file per campaign, a dated plan, PROGRESS.md as handoff | Files survive `/clear`, usage limits and model switches | A multi-family protocol run was started and resumed with a short prompt pointing at its run file |
| Point to file paths; paste logs as text | Attach whole files or screenshots | "Read PROGRESS.md and `src/jspe_seq.v`", plus the few failing log lines | Claude reads only the ranges it needs; text is greppable and exact | CLAUDE.md: targeted reads, never paste full sim logs, never open waveform files |
| Set an output budget | Let replies restate plans and files | End with "Reply ≤N lines" and name what the lines must hold | Output costs tokens and buries the result | "Reply ≤10 lines with the measured bit rate and word count" |
| Split work by model | Use one model for everything | Opus (or stronger): planning, design notes, subtle RTL, formal, timing, reviews. Sonnet: pattern-based programs, cleanup, CI, flow sweeps. Smallest: running tests | Judgement is worth paying for; repetition is not | Architecture and spec on Fable, implementation and formal on Opus, `test-runner` on Haiku |
| Match effort to the output | Run long writing jobs at max effort | xhigh for design notes only; high for implementation; medium for cleanup; avoid max when the output is long | Thinking counts against the same output cap as the files | The spec stages at max had the highest output per message ([AI_USAGE.md](../AI_USAGE.md) section 3) |
| Summarise large specs once into markdown | Re-feed the source documents each session | Distil batch by batch with parallel agents, check the summaries, then feed only those | One expensive read, many cheap ones | `/phase1-distill` produced REQUIREMENTS.md; later phases worked from `docs/spec/` |
| Keep specs in markdown (plus YAML for tables) | Work from PDFs | Convert once; cite section numbers | Markdown can be grepped, diffed, reviewed and generated from | `isa.yaml` generates the RTL header and the formal decoder predicate (D110) |
| Put a timeout on every long command | Wait with `pgrep -f` or `until grep` loops | `timeout 1800 make test` in the foreground, or `wait $pid` / `tail --pid` | A pattern wait can match its own shell and never end | One wait matched itself for 1 h 25 min; a [hook](../../.claude/hooks/no_pgrep_wait.sh) now blocks the pattern |
| Run agents in the foreground and bound every wait | Leave a background agent unwatched | One agent at a time on shared files; on failure check `git status` before starting another | A dead agent leaves half-written files and no report | The first Ethernet agent died on a usage limit; its work had to be stashed and re-reviewed |
| Commit per item | Commit once at the end of a run | "Write files to disk and commit after each program" | An interruption then loses one item, not a family | Rule of the protocol run after the lost agent; CLAUDE.md commits after every subtask |
| `/clear` between tasks, one task per session | Chain unrelated tasks in one long session | Finish, commit, update PROGRESS.md, `/clear`, start from files | Every turn re-reads the context; stale context misleads | `/checkpoint` and `/resume` in [.claude/commands](../../.claude/commands) |
| Give a reading budget with named templates | Say "follow the existing style" | "Use `<program>.s` and `test_<program>.py` as templates; read nothing else unless needed" | Open exploration in a subagent can spend the budget before any file is written | Subagent prompts name their template files; "Do not search old session transcripts" |
| Gate with numeric pass criteria | Ask to "improve timing" | State the limit, the number of attempts and the fallback before the run | The result decides itself; no argument afterwards | Slow setup ≥ +1.5 ns and fast hold ≥ +0.08 ns, else main keeps its config (D280) |
| Fix the cause of a failing check | Loosen a check to pass | Say "never touch margins or assertions to get green"; log any exception as a user decision | A relaxed check hides the next real bug | Clock and hold margins were off limits in the flow runs (D119); relaxing NO COVER was rejected (D275) |
| Build safety nets | Trust a green summary alone | Equivalence check, CI, and a planted failure that must turn the step red for the stated reason | A check that cannot fail proves nothing | `make equiv` (D248); CI requires the planted assert to report `a_tick FAIL` (D256, D275) |
| Chain `tests && push` | Push as a separate step without reading the result | `timeout 1800 make test && git push`; make sure the test command's exit status survives any pipe | A failing run then cannot be pushed by habit | `make swtest` pipes into `tail`, so it exits 0 on failures: CI calls pytest directly (D256) |
| Start the heaviest work at the start of a usage window | Launch a long agent run near the limit | Heavy design and sweeps first; commits, docs and cleanup late | A limit mid-task costs a restart and a re-read | Block and protocol work was cut off by usage limits; a resume prompt began with `git status` and commit |

## Prompt shape

| Part | Content |
|---|---|
| Goal | one sentence, or a phase command plus scope |
| Inputs | file paths, run IDs, pasted failing lines |
| Limits | what must not change (for example `src/`), area or time budget, number of attempts |
| Done = | numeric criteria and the tests that must pass |
| Stop rule | what to do when it cannot be done: record the measured reason, stop, ask |
| Output | "Reply ≤N lines with ..." |

## Lessons learned

| # | Incident | Cost | Rule now |
|---|---|---|---|
| 1 | One prompt asked for the whole CAN program and its tests; the answer exceeded the 128k output-token cap ([prompt 48](PROMPT-LIST/prompts.md)) | nothing written | Design note to a file first, then ≤ 1 file or feature per response (CLAUDE.md) |
| 2 | The test agent waited with `pgrep -f` on the command text, which matched itself | hung 1 h 25 min | Foreground with timeout; a PreToolUse hook blocks self-matching waits |
| 3 | The family 3 background agent ran about 30 minutes without a commit and died on a usage limit | unfinished files stashed, reviewed and committed in a later session | Commit per program; bounded runs; check the tree after any failed agent |
| 4 | The CI step with a planted false assert was red even without the plant, and 17 asserts had no cover (D275) | the safety net proved nothing | The step requires the planted assert's own failure; every assert needs a cover |
| 5 | Block tests were not in CI: 8 `jspe_lfsr` and 4 `jspe_link` tests had broken unnoticed (D284) | stale "all pass" assumption | Block tests run in CI (D285) |
| 6 | In a shell without the repo's Python setup, `make swtest` died on an import error while the `tail` pipe returned exit 0 | a run that tested nothing could look fine | Plugin autoload off (D207); `make` refuses to run without `.venv` (D285); read the summary, not only the exit status |
| 7 | A +2.87 ns timing fix estimated from local STA; the GDS run failed at −0.133 ns slow setup (D278, D279) | full GDS runs spent | Estimates are not results: gate on the signoff run, keep the known-good config |
| 8 | A hand-kept mutant count was wrong (46/49 reported, 47/49 real; PROGRESS.md) | wrong number in the record | `make mutate` replays every mutant and writes the count itself (D113) |
