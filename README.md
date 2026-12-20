# Agent Skills

A collection of modular, reusable skills for [Google Antigravity](https://antigravity.google) agents and [Claude](https://claude.ai) (Claude Code and the Claude app).

## Available Skills

Click a skill to expand it. Each skill also has its own folder (and, where present, its own README).

| # | Skill | What it does |
|---|---|---|
| 1 | [`batch-update-conclusion`](#batch-update-conclusion) | Release and batch-update wrap-up: checks, version bump, changelog, device install, git tag, deploy. |
| 2 | [`Test-Ninja`](#test-ninja) | Stack-adaptive, multi-layer testing: analyse a codebase, install suites, run or expand them. |
| 3 | [`error-catcher`](#error-catcher) | Runtime error logging with release and device context, for any stack. |
| 4 | [`icon-picker`](#icon-picker) | Audit React app icons, compare IconMCP replacements side by side, apply them. |
| 5 | [`medical-death-audit`](#medical-death-audit) | Medical-college death audit of OCR'd case sheets, aligned to Indian/TN reporting, with batch statistics. |

<a id="batch-update-conclusion"></a>
<details>
<summary><b>1. <code>batch-update-conclusion</code></b> — Release and batch-update wrap-up: checks, version bump, changelog, device install, git tag, deploy.</summary>

**Path:** [`batch-update-conclusion/SKILL.md`](./batch-update-conclusion/SKILL.md)

An interactive release and batch-update finalization workflow (automatically triggered by the code phrase **`"wrap it up"`**, or when asking to finalize a release/version bump).

**Capabilities:**
- **Task Selection & Parallel Execution:** Prompts via multi-select checklist and runs independent steps concurrently using subagents (e.g., Version Bump + Changelogs alongside Graphify Update, and Device Install alongside Firebase Deploy).
- **Pre-Release Checks & Build:** Auto-detects `pnpm`, `yarn`, or `npm` from lockfiles and runs `lint`, `test`, and `build` scripts before releasing.
- **Version Bump:** Updates `"version"` in `package.json` and increments `versionCode` + updates `versionName` in `android/app/build.gradle`.
- **Changelogs & Documentation:** Updates `CHANGELOG.md` (Keep a Changelog format) and prompts for any in-app changelog or documentation updates.
- **Capacitor Sync:** Ensures a fresh web build and runs `npx cap sync android` when Capacitor is configured.
- **Install on Connected External Devices:** Checks `adb devices -l` (auto-targets 1 device or lets you pick when multiple are connected), builds the Debug APK (`assembleDebug`), installs via `adb install -r`, and auto-launches the app.
- **Graphify Update:** Incrementally updates `graphify-out/` via `graphify update .` when present in the workspace.
- **Git Release:** Checks `git status`, verifies the target tag doesn't already exist, commits (`chore: release vX.Y.Z`), tags (`vX.Y.Z`), and pushes the active branch and tag to `origin`.
- **Firebase Deployment:** Ensures fresh build assets and runs your specified `firebase deploy` command.

</details>

<a id="test-ninja"></a>
<details>
<summary><b>2. <code>Test-Ninja</code></b> — Stack-adaptive, multi-layer testing: analyse a codebase, install suites, run or expand them.</summary>

**Path:** [`Test-Ninja/SKILL.md`](./Test-Ninja/SKILL.md)

A modular, stack-adaptive, multi-layer testing protocol that adapts to any codebase and keeps the user in control at every stage.

**Capabilities:**
- **Phase A (First Run — Analyze & Install):**
  - Inspects project manifests, already-installed test suites, architecture surfaces (core logic, web UI, API/CLI, mobile/Capacitor/native), and coverage gaps.
  - Recommends tailored test suites and lets the user pick which ones to register or scaffold.
  - Loads only the matching reference modules (`static-and-unit.md`, `playwright-e2e.md`, `api-and-cli.md`, `mobile-native.md`) and persists configuration in `.test-ninja.json`.
- **Phase B (Subsequent Runs — Custom Run & Expand):**
  - Reads `.test-ninja.json` and lets the user run specific suites, specs/tags, or all suites, or install new tests as the codebase evolves.

</details>

<a id="error-catcher"></a>
<details>
<summary><b>3. <code>error-catcher</code></b> — Runtime error logging with release and device context, for any stack.</summary>

**Path:** [`error-catcher/SKILL.md`](./error-catcher/SKILL.md)

A modular, stack-adaptive runtime error logging protocol that automatically captures, persists, and surfaces errors with release and device context in any language or framework.

**Capabilities:**
- **Stack Detection & Modular Adapters:** Detects the target project's stack and loads the matching adapter from `references/` (`web-react-capacitor.md`, `node-typescript.md`, `python.md`, `mobile-flutter-native.md`).
- **Release Tracking:** Correlates errors with exact deployments (`v<version>+<git_short_sha>`, build time, and environment) and prevents merging duplicates across different releases.
- **Device & Host Diagnostics:** Attaches lightweight, zero-secret environment info (OS, browser/runtime, screen/viewport, locale, timezone, online status, and native build).
- **Comprehensive Capture & Bounded Storage:** Captures uncaught crashes, unhandled rejections, resource/chunk load failures, error-level logs, and silent subsystem failures into bounded local storage (100-entry rolling cap, consecutive duplicate grouping, token/query redaction).
- **Viewer & Export:** Surfaces logs in Settings/Admin/CLI with release filtering, expandable stack traces, single/all copy, `.txt`/`.json` export, and clear actions.

</details>

<a id="icon-picker"></a>
<details>
<summary><b>4. <code>icon-picker</code></b> — Audit React app icons, compare IconMCP replacements side by side, apply them.</summary>

**Path:** [`icon-picker/SKILL.md`](./icon-picker/SKILL.md)

An end-to-end IconMCP (`https://iconmcp.com/mcp`) workflow for auditing existing app icons with UI location context, comparing pragmatic replacements side by side, and applying surgical or full-app updates in React.

**Capabilities:**
- **Scoped or Full-App Audits:** Target a single icon (`--icon`), a specific page/card/component (`--scope`), or the entire codebase—scanning multi-line icon imports, custom icon modules, and inline `<svg>` UI icons.
- **UI Page & Position Context:** Extracts each icon's page/section, nearby button/tab/aria-label, and line number so you always know where it lives in the UI.
- **Pragmatic Rate-Limited Search:** Prioritizes base kebab-case names, filters novelty hits, and throttles/caches requests to respect IconMCP's 60 req/min limit.
- **Interactive Comparison Demo:** Generates a standalone HTML selector (`icon-demo.html`) with **Filter by Page**, `16px / 20px / 24px` size preview, **Suggested** tags (without pre-selection), `localStorage` persistence, live **+ More choices** search, and JSON Copy/Download/Import.
- **Surgical React Implementation:** Generates or merges `IconMcp.jsx` (`16x16` viewBox with `strokeWidth` scaling) and updates either all imports or only the scoped file(s), followed by ESLint and build verification.

</details>

<a id="medical-death-audit"></a>
<details>
<summary><b>5. <code>medical-death-audit</code></b> — Medical-college death audit of OCR'd case sheets, aligned to Indian/TN reporting, with batch statistics.</summary>

**Path:** [`medical-death-audit/SKILL.md`](./medical-death-audit/SKILL.md) · **Details:** [`medical-death-audit/README.md`](./medical-death-audit/README.md)

A medical-college-grade death audit workflow. It turns photographed, OCR'd hospital case sheets into structured audit reports aligned with Indian and Tamil Nadu reporting practice, and produces batch statistics for the Death Audit Committee.

**Capabilities:**
- **Case Audit:** Intake and OCR check, timeline reconstruction, Tier 1 screening, domain review A–Q, and a psychiatry/MHCA 2017 lens.
- **Indian Grading:** Three Delays model (1, 2, 3a, 3b), Indian avoidability classification and avoidable-factor groups, alongside SJR, Hogan 1–6 and NCEPOD A–F.
- **MCCD & Medicolegal Audit:** Certified vs corrected cause-of-death chain with ICD-10 and external cause codes; RBD Act 2023 transmission; BNSS 2023 Sections 194/196 checks.
- **Structured Reports:** Fixed Parts A–J case report, root cause analysis (fishbone, 5 Whys), an action plan that becomes the Action Taken Report, and a monthly committee summary.
- **Batch Statistics:** A 63-column dataset and `analyze_deaths.py` (pandas/matplotlib) producing about 15 tables and 12 figures: sociodemographics, admission and death timing including TN Government holidays, causes of death, process delays, avoidability and death rates.
- **Quality & Rigour:** Dataset validator, shared standards library, pre-release self-check with confidence ratings, and inter-rater agreement (kappa) between AI draft and reviewers.
- **Fair Comparisons:** Monthly p-charts, funnel plots by unit, and risk-adjusted observed/expected mortality; specialty modules for maternal, neonatal/child, surgical, trauma, ICU and inpatient-suicide deaths with NEWS2/RTS/ISS/TRISS/P-POSSUM calculators.
- **Committee Cycle:** Print-ready Word/PDF reports, de-identified meeting slides, treating-unit right of reply, an Action Taken Report register with working-day due dates, and a governance pack (terms of reference, SOP, learning bulletin).
- **Confidentiality:** De-identification script for OCR input, de-identified outputs only; never invents G.O. or circular numbers.

</details>

---

## Repository Structure

<details>
<summary>Show folder tree</summary>

```text
skills/
├── batch-update-conclusion/
│   └── SKILL.md
├── error-catcher/
│   ├── SKILL.md
│   └── references/
│       ├── mobile-flutter-native.md
│       ├── node-typescript.md
│       ├── python.md
│       └── web-react-capacitor.md
├── icon-picker/
│   ├── SKILL.md
│   ├── README.md
│   └── scripts/
│       ├── apply_selections.mjs
│       ├── build_demo.mjs
│       └── inventory_and_fetch.mjs
├── medical-death-audit/
│   ├── SKILL.md
│   ├── README.md
│   ├── assets/
│   │   ├── case-report-template.md
│   │   ├── dataset-template.csv
│   │   ├── monthly-summary-template.md
│   │   ├── reliability-scores-template.csv
│   │   ├── spc-admissions-template.csv
│   │   ├── spc-monthly-template.csv
│   │   ├── spc-units-template.csv
│   │   ├── tn-holidays-template.txt
│   │   ├── unit-response-form.md
│   │   └── governance/
│   │       ├── committee-terms-of-reference.md
│   │       ├── death-audit-sop.md
│   │       └── learning-bulletin-template.md
│   ├── references/
│   │   ├── data-dictionary.md
│   │   ├── framework.md
│   │   ├── ocr-and-case-sheet.md
│   │   ├── self-check.md
│   │   ├── specialty-modules.md
│   │   └── standards.md
│   └── scripts/
│       ├── action_register.py
│       ├── analyze_deaths.py
│       ├── build_report.py
│       ├── deidentify.py
│       ├── make_slides.py
│       ├── mortality_spc.py
│       ├── reliability.py
│       ├── scores.py
│       └── validate_dataset.py
├── Test-Ninja/
│   ├── SKILL.md
│   └── references/
│       ├── api-and-cli.md
│       ├── mobile-native.md
│       ├── playwright-e2e.md
│       └── static-and-unit.md
└── README.md
```

</details>

---

## Installation

Copy any skill folder into your global Antigravity skills directory or a project's `.agents/skills/` directory:

```bash
# Global (Windows PowerShell)
Copy-Item -Recurse .\batch-update-conclusion "$env:USERPROFILE\.gemini\config\skills\batch-update-conclusion"

# Global (macOS / Linux)
cp -r ./batch-update-conclusion ~/.gemini/config/skills/batch-update-conclusion
```

Or clone the full repository and copy the desired skill folders into `~/.gemini/config/skills/`.

### Claude

```bash
# Claude Code (Windows PowerShell)
Copy-Item -Recurse .\medical-death-audit "$env:USERPROFILE\.claude\skills\medical-death-audit"

# Claude Code (macOS / Linux)
cp -r ./medical-death-audit ~/.claude/skills/medical-death-audit
```

For the Claude app or claude.ai, zip the skill folder and upload it where you manage your skills.
