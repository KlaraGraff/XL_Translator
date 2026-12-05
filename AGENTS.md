# Agent Instructions

This project enables "self-test after changes, before delivery" by default.

Read the entry points first:
- `agent/README.md`
- `agent/SELF_TESTING_PLAYBOOK.md`
- `agent/testing/README.md`

Hard rules:
1. Before delivering any code change, you must run `powershell -ExecutionPolicy Bypass -File .\quality_gate.ps1`.
   In a Linux cloud container without PowerShell, install `pwsh`, or run the same `python -m ruff check` command on the targets the PR checks use.
2. After static checks pass, you must also run at least 1 dynamic test directly related to this change.
3. Always prefer `./.venv/bin/python3`; don't mix in the system Python. The first-time bootstrap may only be used to create `.venv`.
4. Tests involving `settings.json`, `keys.json`, the TM database, temp directories, or the user directory must be isolated first.
5. Dynamic test artifacts all go under `.runtime\self-tests\<task-slug>\`.
6. For Tauri/vanilla TypeScript UI changes, prefer running the `ui/` TypeScript build and the `src-tauri/` Rust check, and verify by launching the dev shell with isolated app data; add screenshots or DOM state assertions when needed.
7. If testing can't be completed, state explicitly before delivery what wasn't run, why it was blocked, and the scope of the risk.
8. Before tagging a release, you must run `bash scripts/run_release_env_tests.sh` (about 8 seconds when warm).
   Not required for everyday changes. The build machine runs Python 3.11 without Microsoft Office, and dev machines
   usually differ on both — an all-green `.venv` doesn't mean the build machine will pass: code that depends on object
   lifetimes (typically using `id()` as an identity) can behave in exactly opposite ways under different versions'
   memory allocators, and any test that actually launches Excel will silently pass on a local machine with Office installed.
   V9.1.0 tripped on each of these once before this was discovered.
9. After tagging, the workflow produces a **draft Release**, not a published one. Only after the body has been hand-written
   to replace the 「整理中」 ("being prepared") placeholder is it formally published (draft cleared). The order must never be reversed: a draft isn't publicly visible, so if writing the notes is interrupted halfway,
   nobody sees a half-finished version; if you publish first and fill in the body afterward, then in the meantime what hangs on Latest is a single
   line 「发布说明整理中」 ("release notes being prepared"), with no guarantee it ever gets filled in. V9.2.0 was exposed like this for 11 minutes.
   Don't stitch it together from `docs/CHANGELOG.md` — the changelog is written for developers, and copying it over produces
   a pile of jargon. How to write it:
   - The reader is an ordinary user. One bold heading per item, followed by one or two sentences of "how it was before, how it is now."
     Terms like connection pool, SSE, TM, anchor, DISPIMG are always replaced with plain language or dropped entirely.
   - Chinese first, English after, matched item by item.
   - End with downloads: one line per platform with the filename, plus a one-sentence install hint.
   - Signing and notarization status must be checked against the actual result of that build (whether the `Configure Developer
     ID` step in the macOS job was skipped or success) — never copied from the previous version. The old notes for V8.1.0 and V8.0.1
     said `formal-release`, but the actual builds were neither signed nor notarized.
10. Tagging and formal publishing both use `.github/workflows/release.yml` (workflow_dispatch);
   don't ask a local machine to push tags or run `gh release edit` on your behalf anymore. `step=tag` waits until the handover list is empty (see Verification tiers). Cloud sessions can't push tags or edit
   Releases, but they can trigger this workflow; every step requires maple's confirmation in the conversation first.
   - `step=tag`: tags `v{version}` on main and triggers the formal build. It requires the PR checks for main's current commit
     to have passed (Python 3.11 + locked dependencies, no Office — the cloud equivalent of item 8);
     run the local `run_release_env_tests.sh` as well when possible.
   - `step=publish`: the body lives in `docs/release-notes/v{version}.md` and is merged into main first.
     The workflow first validates the body, then replaces the draft body, reads it back to compare, then clears the draft — fixed order;
     finally it confirms that the latest version installed apps see (`releases/latest`, `latest.json`) has switched over.
   - `step=prerelease`: same checks and body replacement as publish, but the release goes out marked Pre-release: visible and
     downloadable on the releases page, while `releases/latest`, `latest.json` and the README download link stay on the previous
     formal release (installed apps get no update prompt) and no feedback emails are sent. Use it to let specific users try a build.
     `step=promote` later turns it into the formal release (Latest, confirms both endpoints switched, then sends feedback emails);
     both need maple's confirmation, and promoting needs its own.
   - `step=notes`: revise the body after publishing; `step=retract`: revert to draft (no artifacts deleted, tag untouched),
     and confirm the latest version has fallen back to the previous formal release. Retracting also requires maple's confirmation.
   - `step=discard`: delete an unpublished draft and its tag so the same version number can be rebuilt; before deleting,
     preserve the original commit (an archive tag, or confirm it's already in main's history). A published release must be retracted first, likewise with
     maple's confirmation.
   - Step details are in the 「发版步骤」 ("Release steps") section of `docs/TAURI_DISTRIBUTION_WORKFLOW.md`.

Verification tiers (maple, 2026-11-28):
Every check runs in the cheapest, fastest place that can prove it, and moves to a later tier only when the earlier one truly cannot.
Cloud threads cannot reach maple's Mac, so there is no local-machine tier.
1. The thread's own cloud container (default, no queue): `quality_gate.ps1` (or its ruff command), pytest with isolated app data,
   the fake-model end-to-end CLI tests (`tests/fixtures/cli_engine.py`), the `ui/` type check and build, the Node tests,
   the UI text fit check (Playwright), and `cargo test` / `cargo check` in `src-tauri/`. Word, Excel and PDF output can be
   pre-checked by converting it with headless LibreOffice and reading the result.
2. GitHub hosted runners, on demand, for the shipped platforms (macOS on Apple silicon, Windows x64): packaging and the frozen
   smoke test (a manual run of `build-distributions.yml` builds an unsigned test package and never touches a Release),
   the one-click component installs, the SOCKS proxy check and the Windows file-name tests. The real-model check
   (`live-model` in `pr-checks.yml`) translates a tiny synthetic workbook and document with a real model; it reads the
   `ANTHROPIC_API_KEY` Actions secret, never runs for pull requests from forks, and skips with a notice when the secret is missing.
3. maple's handover list (only what no runner can do): real Microsoft Word and Excel behaviour (accepting or rejecting revisions,
   updating a table of contents, column alignment and images as Word draws them), maple's own files and drawings, and the upgrade
   check against the previous version's real data directory. Updating from the previous installed version through the app is not
   checked on each release (maple, 2026-11-30): `release.yml` already confirms `releases/latest`, `latest.json` and the updater
   signature key. It goes on the list only when a release changes the updater, signing or packaging code. Before an item goes on the list, try a substitute (synthetic data, a runner, LibreOffice);
   it goes on the list only when none can prove it.
- The handover list goes to maple through the coordinator in batches, once five items are waiting, not one at a time.
  Each entry says what tiers 1 and 2 already verified, with a link to the run or PR as evidence; the check itself, written so maple
  can mark it pass or fail; and where any file it needs is. A PR that leaves items for the list keeps the `needs-mac-check` label.
- **A release build never starts while any handover item is pending:** when maple asks for a new release, send the whole pending
  list first, however short, and build (`release.yml` `step=tag`) only after every item has passed.
- Test data is public or synthetic. maple's own and client files never go to the runners, to a model API or into the repository;
  samples such as `fb28_notes.pdf` stay in the thread's container and are never committed.
- CI caches follow "CI download caching" below. A new cache is accepted after two runs where the second hits the cache, with
  both times in the PR.

maple's Mac as a runner (maple, 2026-12-04, "two lanes"; shared with Moments and Lantern. The scripts on the Mac
(`/usr/local/libexec/maple-mac-ci/`, `/tmp/maple-mac-ci.d`) are maintained only by Lantern's runner thread: never edit
them or install another runner here; ask that thread for rule changes, which then apply to all three repositories):
- This repository has two runners on the Mac. Build lane `xl-translator-mac-build`: builds, unit tests, checks that open
  no window (up to 2 such jobs on the whole Mac). Window lane `xl-translator-mac-window` (the old label
  `xl-translator-mac` is also this lane): real windows, UI tests, Finder (1 at a time, beside 1 build-lane job). The guard
  on the Mac enforces this by label; jobs declare nothing else (`shared-` job ids no longer matter, existing ones stay).
  Repositories take turns on each lane. Concurrency drops to 1 while maple uses the Mac or it is busy or hot.
- The guard sets build parallelism to half the cores (`CARGO_BUILD_JOBS`, `MAKEFLAGS`, `CMAKE_BUILD_PARALLEL_LEVEL`,
  `MAPLE_MAC_CORES`). `xcodebuild` does not read these: pass `-jobs "${MAPLE_MAC_CORES:-4}"` (on 12-04 two full-core jobs
  overheated the Mac into forced sleep).
- This repository is public, so GitHub's Macs are free for it. Where a macOS job runs is decided by our `mac-route` job
  (`uses: ./.github/workflows/mac-route.yml`, `permissions: actions: read`, `want: ${{ vars.MAC_RUNNER }}`, `label:` the
  lane) and `runs-on` taken from its `runs-on` output: the Mac when `MAC_RUNNER` is `self` and this repository's health
  probe (`mac-health.yml`, every 15 minutes on the build lane) passed within the hour, otherwise GitHub's Mac.
  `MAC_RUNNER=hosted` forces GitHub; fork PRs always use GitHub. Where we pin a hosted version (macos-15 like the release
  build, macos-26 for actool), the job keeps the pin when the route says GitHub. The route and probe were copied from
  Lantern (PR #245, commit 572916c); copy Lantern's changes only when it announces them.
- Every workflow a PR triggers has `concurrency` with `cancel-in-progress: true` on the branch, so pushes do not pile up
  in the Mac's queue.
- `timeout-minutes` counts the wait in the Mac's queue too: at least 60 for any job that can land on the Mac. Keep
  window-lane jobs under 30 minutes (another repository's window job waits for them); split longer ones.
- Formal releases (tag pushes, `release.yml`) always build on GitHub's Mac. A manual test package (`build-distributions.yml`) follows the route on the build lane; its `mac-route` job runs on every run (a skipped job would skip the formal release with it), and releases ignore its answer.
- Anything heavy run by hand on that Mac (a local verification, a script, a simulator) takes a place with
  `mac-ci-turn <command>` (ahead of queued CI jobs, released when done; `--wait 600` gives up after 10 minutes with exit
  code 75); a timing that needs the whole Mac uses `mac-ci-turn --alone <command>`. Do not wait for "no Runner.Worker
  process" instead: a queued job keeps that process alive, so the wait never ends.
- While maple uses the Mac: no pop-ups, nothing that takes the foreground, none of maple's real data.
  `/Users/Shared/MomentsLab` and the `momentsowner` / `momentspartner` accounts belong to Moments; leave them alone.
  Retina screenshots are 4–7 MB each: shrink them before uploading.

Wrap-up for local Tauri UI testing (only for a session the owner starts on their own Mac; cloud threads verify by the tiers below):
- Whenever you've locally modified `ui/`, `src-tauri/`, the Tauri startup path, or code that affects UI state, after self-testing you must proactively shut down old `Translator` / `tauri dev` / `api.launcher` processes, then start a fresh process from the current source.
- On macOS, from the repo root run `cd src-tauri && ../ui/node_modules/.bin/tauri dev` with an isolated `TRANSLATOR_APP_DATA_DIR` set.
- After launch you must confirm the new process's PID, start time, launch path, and sidecar health check, to make sure it isn't the old `/Applications/Translator.app` install or a stale in-memory process.
- This step belongs only to the local test-delivery flow. Unless the user explicitly asks, don't commit, push, or upload to the cloud just because of recording or performing this local testing rule.

Legacy data compatibility rules (in effect since V9.2.1):
- Every schema bump must be able to read old data: additive changes are auto-filled and stamped with the version; breaking changes require an explicit migration + automatic backup before migrating.
- "Refuse to write and offer no way out" is never allowed under any circumstances. If it can't be read, back up the old file, create a usable new one, and tell the user in the UI where the backup is — never stop at an error and freeze.
- Before release, run an upgrade check against the previous version's real data directory.
- Scope: `settings.json`, `keys.json`, `tm.db`, task history, and any persisted data later written into `APP_DATA_DIR`.
- This rule supersedes the pre-V9.2.1 convention of "not distributed, so no legacy compatibility at all."

CI download caching (maple, 2026-11-28):
- Anything a workflow downloads again on every run is cached: pip / npm (setup-python / setup-node `cache:`), cargo
  (`Swatinem/rust-cache`), the Playwright browser (`actions/cache`, key = OS + Playwright version), test assets and datasets.
- Key = OS + lockfile hash (assets: version number or URL hash), with `restore-keys` as a fallback. Fixed large assets go
  in our own Release or `actions/cache`, not fetched from the internet each run.
- When you add a commonly used asset or tool download to a workflow, add its cache in the same PR.
- Not cached on purpose: the one-click install checks (`oda-install`, `component-install`), whose job is to test the real
  download; and formal release builds (tag), which always compile from scratch.

Where new code goes (maple, 2026-10-31):
- Some files are large: `core/pdf_image_translation.py`, `core/word_task_runner.py`, `settings.py`, `core/task_runner.py`, `core/word_document.py`.
  There is no separate "split the big files" task. Splitting is worth it only for two things: a thread reading a huge file misses related code, and parallel threads collide on the same file.
- Split by independent parts, never by line count. A part is independent when changing it never touches the others: each PDF translation mode (in-place, to-Word, image), and in `settings.py` the old-data migration rules.
  A step-by-step main flow (most of `WordTaskRunner._run`) stays in one place; cutting it into many files only makes it harder to follow.
- When your change lands inside an independent part of a large file, first move that part into its own module with no behaviour change (tests green). Then make your change there. Keep the move and the change in separate commits.
- A new independent part (a new mode, a new format, a new group of settings) gets its own module from the start. The large file only gets the call into it.
- Known independent parts to move out when you touch them (maple, 2026-11-02):
  - `core/pdf_image_translation.py`: done 2026-11-02 — in-place pages (`pdf_inplace_pages.py`), page generation / review attempts
    (`pdf_image_generation.py`) and single-page rerun / restore (`pdf_page_actions.py`) are mixins next to it; to-Word was already
    `pdf_word_segments.py`. Inside those mixins, module-level names of `pdf_image_translation` are read as `_pit.<name>`
    so test patches on the host module still apply; keep that pattern when adding code there.
  - `ui/src/views/workspace.ts`: done 2026-11-02 — the PDF route section, the resume / revision / start-blocked modals and the output-location section now live in `workspace-*.ts` next to it. New dialogs and sections of the workspace start in their own `workspace-*.ts` file.
  - `settings.py`: done 2026-11-02 — the old-data migration rules are in `settings_migrations.py`.
  - `core/word_task_runner.py`: done 2026-11-02 — the recovery / gap-fill pool is in `core/word_recovery_pool.py`. The main `_run` flow stays.
- Excel and Word twins: done 2026-11-02 for the parts that were word-for-word the same. `core/text_runner_shared.py`
  (`TextRunnerSharedMixin`) holds the document profile request, the source-language preflight, the ignored-coverage log and
  the process-record finish; both runners use it. It reads helpers as `self._runner_module().<name>` so patches on
  `core.task_runner.*` / `core.word_task_runner.*` still apply. What is left per runner is format-specific on purpose: the
  coverage-review report entries (cell vs paragraph wording; the judgement itself is already shared in `core/coverage_review.py`),
  Excel's post-preflight steps, text collection and file writing. When a fix touches one of those, check whether the other
  runner needs the same fix.
  The batch-translate function (`engines/base_engine.py` BatchTranslateMixin) and the concurrency-limit backoff
  (`core/api_scheduler.py` decide_concurrency_limit_hit) are already shared.

Translation steps live in the unified core (2026-12-04):
- Every format (Excel, Word, PDF in-place, CAD, PPT, text, subtitles, installed extensions) runs the middle of a
  translation (memory, context, prompt, sending to the model, checks, repairs, whole-document passes, storing to memory)
  through `core/translation_core/`. The executors and format adapters only extract text, make format-only decisions and
  write back. See "统一翻译核心" in `docs/ARCHITECTURE.md`.
- **A new translation step (a check, a repair, a whole-document pass, a memory rule) is registered in
  `core/translation_core/registry.py`, with its code in `core/translation_core/rules_*.py`. Never add it to an executor**
  (`core/task_runner.py`, `core/word_task_runner.py`, `core/cad_translation.py`, `core/pdf_vector/`, `core/adapter_runner.py`).
- Conditions in the registry use labels, constraints, output mode, target language and internal switches, not file types;
  a step that truly applies to one format only goes in `FORMAT_EXCEPTIONS` with the reason.
- A step that may change translations sits behind a switch in `core/internal_switches.py` (off by default) and goes on
  the pending list in `docs/VERIFICATION_BATCHES.md`.

Performance changes (maple, 2026-12-02):
- A speed-up may be merged without a measured improvement when all four hold: there is a clear reason it is faster
  (written in the PR: what work is skipped, what lookup or complexity changes), all tests pass, there is no confirmed
  slowdown, and the code is not harder to maintain (extra cache invalidation points, branches and switches count as cost).
- Translation quality is unchanged as the red line: a speed-up that does not touch translations proves it with
  byte-identical output under the fake model; a change that may affect translations ships behind a switch that is off
  by default and is proven not worse by the next batch (see "Per-PR checks and batched verification").
- Measuring happens once per batch, not in each PR (maple, 2026-12-03): the PR states the reason it is faster and shows
  byte-identical output; the batch measures before vs after. The measuring rules below apply to that batch run.
- Measuring: run each scenario at least 5 times before and after (at least 3 when one run takes over a minute), on the same
  machine, alternating; report the median, fastest and slowest, and the change in percent, not one absolute number.
  When the data is too small to show a difference, scale the synthetic data up (10x, 100x) and check how time grows
  when the data doubles.
- A median slower than the slowest "before" run is only a suspected slowdown: measure another round; it is confirmed
  only when both rounds are slower. A confirmed slowdown found by a batch is traced to its change, which is switched
  off or reverted.
- Be careful with large or risky changes (several modules, data or storage format, caches that need invalidation) whose
  gain is only theoretical and does not show even on scaled-up data: do not merge, or merge behind a switch that is off
  by default, and record the numbers.
- The "stop after two attempts without a measured improvement" rule only decides whether to keep digging; finished changes
  that meet the four conditions above are still merged.
- Details in section 0.6 of `docs/TRANSLATION_UPGRADE_DESIGN_2026-12-02.md`.

Per-PR checks and batched verification (maple, 2026-12-03):
Expensive checks are no longer repeated for every PR. Each PR runs the cheap, fast checks and merges; the expensive ones
run once per batch of 3–5 merged changes as "before this batch vs after". Procedure, the pending-switch list and the batch
log are in `docs/VERIFICATION_BATCHES.md`.
- Every PR: PR checks green, at least one dynamic test tied to the change (hard rule 2), a code review, and for changes
  that should not touch translations, byte-identical output under the fake model. Then merge (merge rules unchanged:
  product decisions still go to maple first).
- A change that may alter translations merges behind an internal switch that is **off by default**, and the same PR adds
  the switch to the pending list in `docs/VERIFICATION_BATCHES.md`. Main's default translations are always measured ones.
  Author threads still run tuning experiments themselves on the dev half (`small=1` or their own queue group), but no
  longer run the final holdout judgement; the batch does.
- Batches: once 3–5 switches are pending, or 24 hours after the first one, the batch thread (one fixed thread, named by
  the coordinator, because the quality bench has one main queue slot) runs `e0` for `batch-<n>-off` and `batch-<n>-on` at
  the same time and compares on the holdout half. Not worse → one PR turns the whole batch on. Worse → rerun once at the
  same time (the relay model is sometimes unstable for hours); if still worse, run one group per switch with only that
  switch off to find the cause, keep that one off and hand it back, turn the rest on.
- At most one change per batch that cannot sit behind a switch; the batch compares it by `app_ref` (main before vs after),
  and a confirmed regression reverts its PR.
- Speed numbers, the unsigned test package (`build-distributions.yml`) and the startup bench run once per batch. maple's
  Mac handover list stays batched at five items, as below.
- Verified on their own, never inside a batch (an error hits every format or user data, cannot be switched off, and
  would be hard to tell apart in a batch):
  - storage formats and old-data migration (`settings.json`, `keys.json`, `tm.db`, task history, `settings_migrations.py`);
  - release, updater, signing, packaging and dependency lockfiles (an unsigned test build on the runners);
  - the global request and scheduling layer: concurrency and rate limits, the batch-translate function, transport and
    streaming, the unified core's main flow (its own quality-bench run, with a same-time control);
  - the prompt-cache optimisation (quality bench plus ledger comparison of hit rate and tokens);
  - changes to the quality bench itself (re-run the baseline on main before the next batch).
- Not batched before a release: the full quality bench (E7, three passes against the previous release), all platform
  builds, an empty handover list and an empty pending-switch list.
- Real-machine timing (maple's experience): on mains power, lid open and screen unlocked, nothing else compiling;
  discard and rerun an obviously abnormal pass (e.g. a first load far slower than usual); alternate before and after,
  several passes, report the median.

Silent excepts (maple, 2026-11-02):
- A caught error must leave at least one log line (`logger.debug` is enough). `except …: pass` and `except …: continue`
  with nothing else are not allowed in new code. When ignoring is truly right, say why on that line: `# noqa: S110 <reason>`.
- PR checks run `scripts/check_silent_excepts.py`: across the changed business-code files, the count may not go up.
  Old ones in files you touch are worth fixing on the way, but not required.

Type errors (maple, 2026-11-02):
- PR checks run `scripts/check_type_errors.py` (pyright): across the changed business-code files, the error count may not go up.
  The project has about 700 old ones; fix them in files you touch when it is cheap. A real false positive gets
  `# pyright: ignore[<rule>]` on that line. Run it locally with `python scripts/check_type_errors.py origin/main`.

When reusing this rule set in a new project, prefer copying the root `AGENTS.md` and the entire `agent/` directory, then adapt `quality_gate.ps1` and the dynamic test scripts to the new project's actual structure.

GitHub sync rules:
- This project's remote repository: `https://github.com/KlaraGraff/XL_Translator`
- Default branch: `main`
- Don't create new GitHub repositories; unless the user explicitly asks, don't create unrelated branches either.
- If the current directory isn't a Git repository, remind the user to confirm the working directory first; don't initialize one somewhere else on your own.
- After finishing changes and passing self-tests, run in order: `git status`, `git add ...`, `git commit -m "<message>"`, `git push origin main`.
- Before pushing, confirm `git remote -v` points to `https://github.com/KlaraGraff/XL_Translator.git`.
