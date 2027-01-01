# Desktop Automation Agent: Plan

Status: planning, no code yet. Created 2026-12-31.

## 1. Goal

A Mac desktop app that works like Grammarly Desktop: it starts at login, stays quietly in the menu bar while I work, and opens a polished window when I want to see more. It learns which tasks I repeat and suggests automations or better ways to work, each with an estimate of time saved.

**The project succeeds when:**

- It finds at least three improvements I would actually use.
- At least one automation runs and saves measurable time.

**Main risk:** recording activity is fairly easy; producing suggestions worth acting on is not. The phases test suggestion quality before any polish.

### Scope

| In | Out for now |
|---|---|
| My Mac, one user | Windows, other users, teams |
| Full screen activity, after I give permission | Audio and camera recording, continuous video |
| Desktop app with a suggestions window | Suggestions that appear over other apps while I work |
| One automation type: file organization | Fully autonomous actions |
| Menu bar icon, start at login, weekly notification | Public installer, accounts, App Store release |

## 2. How it works

| Stage | What it does | Approach |
|---|---|---|
| Observe | Records actions, on-screen text, screenshots, websites and files | Python background process |
| Store | Keeps an encrypted local timeline | SQLite with SQLCipher |
| Detect | Splits activity into tasks and finds repeated ones | Python: sessions, sequence mining, clustering |
| Interpret | Names each workflow and proposes a fix | Qwen3.5 9B running on this Mac; Purdue model optional |
| Recommend | Ranks and displays suggestions | Desktop window built with HTML/CSS |
| Automate | Drafts an automation for approval | Shortcuts, AppleScript or Python |

Ordinary code finds the patterns; the AI only interprets them. Every suggestion must link to the recorded evidence behind it.

### How the parts connect

| Part | Responsibility |
|---|---|
| **Main app (Python)** | Menu bar icon, every screen, settings, analysis schedule, approved automations; starts and watches the recorder |
| **Recorder (Python)** | Captures activity, filters out secrets, saves to the encrypted database; no screens, no outside connections |
| **Analysis helper (Python)** | Finds patterns, calculates savings, prompts the local model, checks its answers |
| **Ollama** | Runs the local models; installed separately |

**Main libraries:** PyObjC for macOS features (Accessibility, screenshots, Vision, menu bar), pywebview for the window, SQLCipher for storage. Pin exact versions in a virtual environment.

**Keep the recorder replaceable.** It connects to the rest only through the database format and simple start, pause and stop commands. If Python proves too heavy, only the recorder is rewritten in Swift.

**Weekly analysis**

1. The app waits until the Mac is idle and plugged in, or I click "Analyze now".
2. It starts the helper and passes it the needed events directly, in memory.
3. The helper returns workflows and suggestions as JSON, then exits.
4. The app validates and saves the results, then sends one notification.

**Rules**

- Only the main app and the recorder open the database. The helper never gets the database key and writes no activity to disk or logs.
- Only the main app can contact Purdue. If the helper wants that model, it returns the request to the app, which shows it to me for approval.
- If the recorder crashes, the app restarts it and marks the gap in the timeline. After three crashes in an hour, it stops and tells me.
- The window loads only files that ship with the app: no web server and nothing from the internet. Recorded text, such as a page title, is always shown as plain text, so it can't run as code inside the app.
- If the helper crashes or takes over 30 minutes, the app stops it, keeps the previous results, and shows a retry button. Recording continues.
- If Ollama is missing or fails, suggestions still appear with plain names built from their steps, and the app explains how to fix it.

### Data kept

| Table | Contents | Kept for |
|---|---|---|
| `events` | Raw activity (section 6.5) | 30 days |
| `captures` | Encrypted screenshots and the text read from them | Images 7 days, text 30 days |
| `sessions` | Events grouped into single task runs | 30 days |
| `workflows` | Generalized steps, run count, dates, durations | Until deleted |
| `suggestions` | Name, fix, savings range, confidence, model and date, status | Until deleted |
| `feedback` | Accepted, dismissed, snoozed, and why | Until deleted |
| `automations` | Approved rules, on/off state | Until deleted |
| `automation_runs` | What each run did, undo information, time saved | 90 days |
| `send_log` | Anything sent outside this Mac | Until deleted |

- Long-term tables hold generalized steps ("rename PDF"), not window titles or file names. The exceptions are rules I approve, undo records and the send log.
- After 30 days, a suggestion keeps its counts and times as evidence, and says that the detailed timeline has expired.
- "Delete everything" stops automations and removes every table, temporary files, settings and keys. It does not touch my own files, and it warns that past automation runs can no longer be undone.

### LLM choice

**Used for:** naming workflows, suggesting fixes from a set list of automation types, and later drafting automations. Detection and savings math stay in ordinary code.

| | Default: local | Optional upgrade: Purdue |
|---|---|---|
| Model | Qwen3.5 9B, 4-bit (about a 6.6 GB download) | `gpt-oss:120b` |
| Runs on | This Mac (M1 Pro, 16 GB), using a local runner such as Ollama | Purdue GenAI Studio, hosted by RCAC |
| Cost | Free | Free during the service's pilot |
| Data | Stays on this Mac | Redacted summaries leave this Mac |
| Best for | Weekly report | Harder suggestions and automation scripts |

**Both models**

- Return JSON matching a fixed schema, validated before use. Record the model and date with each result.
- The service address and model name are settings, so either can be swapped.

**Local model**

- Run the weekly batch while the Mac is idle and plugged in, then unload the model to free memory.
- The model service must be reachable only from this Mac.
- Backup if it feels slow: Qwen3.5 4B. Target at least 15 tokens per second.
- Keep context to 4K-8K tokens and send one workflow per request.
- Qwen3.5 is untested on this Mac. Llama 3.1 8B ran at about 24 tokens per second here on 2026-12-31. Measure speed and quality at the start of Phase 3.

**When the model thinks**

Code decides, through a setting on each request; the system prompt does not.

| Request | Thinking |
|---|---|
| Name and describe a workflow | Off |
| Pick a fix from the list | Off |
| Are these two groups the same task? | Off at first |
| Unusual workflow, or drafting a script | On |

Retry once with thinking on if the answer is invalid, is "unsure" or "none", or contradicts the workflow's facts. If that also fails, show the plain version.

**Purdue model**

- Off by default. The app must work fully without it.
- Turn it on only after RCAC answers the questions in section 11.
- Each send needs my approval, and there is no automatic switch to Purdue if the local model fails.
- Keep the API key in the macOS Keychain, never in this folder or in code.
- The documented limit is 20 requests per minute.

**Phase 3 comparison:** give both models the same 10-15 workflows and rate the suggestions without knowing which model wrote them. If I would act on about as many from the local model, skip the upgrade. Until RCAC answers, use made-up workflows for this test.

Purdue docs: [models](https://docs.rcac.purdue.edu/services/genai/models/), [API](https://docs.rcac.purdue.edu/services/genai/api/). Checked 2026-12-31; RCAC last verified its model list on 2026-08-31, so recheck before using it.

## 3. Permission and privacy rules

**Ask first, then full access.** Nothing is recorded until I agree on a clear setup screen and grant the macOS permissions. After that, the app may use everything those permissions allow, with no apps, sites or content types excluded by default.

1. The setup screen says plainly what will be recorded, including typed text, messages and screenshots.
2. **One exception: secrets.** Never store password fields, or text that looks like a password, access key or card number. They don't help find automations.
3. All activity stays on this Mac, encrypted. Raw activity is deleted after 30 days and screenshots after 7. AI processing is local by default.
4. I stay in control: visible recording status, pause, an optional blocklist (empty by default), and "delete everything". I can withdraw permission at any time.
5. Full access covers recording, not sharing. Before anything is sent to an AI service outside this Mac, show exactly what will be sent and ask for approval. Log every send.
6. Never send screenshots, or restricted data such as FERPA or HIPAA data, to GenAI Studio.
7. Never run an automation without a preview and approval.
8. Use made-up activity for any public demo.

## 4. Estimating improvement

**Weekly savings = times per week x (current active time - time still needed after automation) - weekly upkeep**

- Exclude idle time.
- Show a range, based on how much the task's duration varies.
- Show setup effort and break-even: setup time / weekly savings.
- Give a confidence level based on number of sightings and how similar they were.
- After an automation is installed, compare the estimate with the measured result.

Suggestions may also be better habits: a shortcut, a template, a built-in feature, or batching work.

## 5. Phases

| Phase | Deliverable | Move on when |
|---|---|---|
| 0. Define | 5-10 real repetitive tasks in `TASKS.md`; mockup of the main screens | About five normal workdays are logged and I like the mockup |
| 1. Observe | Recorder test first, then menu bar app, recorder and daily timeline | All acceptance tests in section 6.9 pass |
| 2. Detect | Ranked list of repeated workflows | At least 60% of observable tasks in TASKS.md are found, using 2-3 weeks of activity |
| 3. Recommend | Suggestions window with estimates | I would act on at least 3 of the top 10 |
| 4. Automate | File organization with preview, undo and logs | One automation saves measurable time without mistakes for two weeks |
| 5. Polish (optional) | Feedback learning, onboarding, public installer, in-context suggestions | Decide after Phase 4 |

If Phase 2 or 3 misses its target, improve the data or detection before moving on.

"Observable" means the task leaves a trace in the recorded events. Mark the others in TASKS.md; many of them would be a reason to add a browser extension.

`TASKS.md` describes my daily routine, so it stays on my Mac and is never committed.

**Keep the test honest:** do not use TASKS.md to tune the detector. Record separate days for tuning.

## 6. Phase 1 spec: Observe

### 6.1 Purpose

Record what I do in enough detail to reconstruct the actual steps of each task. Phase 1 does no pattern detection and makes no AI or network calls.

### 6.2 What is recorded

| Event | Fields | Source |
|---|---|---|
| App or window changed | App, full window title | NSWorkspace, Accessibility API |
| Action taken | Menu item, button, tab, checkbox, row or link, with its label | Accessibility API, mouse clicks |
| Dialog opened or closed | Title, choice made | Accessibility API |
| Text entered | Final text of a field when I leave it | Accessibility API |
| Keyboard shortcut | The shortcut, such as Cmd+C | Keyboard events |
| Copy and paste | Time, apps, copied text | Pasteboard, keyboard events |
| Website changed | Full address and page title | Apple Events to supported browsers |
| On-screen text | Visible text in the active window | Accessibility API; otherwise text read from a screenshot |
| Screenshot | Active window | ScreenCaptureKit |
| File created, renamed, moved or deleted | Full path | FSEvents |
| Idle, sleep, wake, lock, unlock | Time | System notifications |
| Recorder started, stopped or paused | Time, reason | The app itself |

- React to actions instead of constantly scanning the screen.
- Take a screenshot when the window or its content changes meaningfully, at most one every 10 seconds, and skip near-duplicates.
- Read text from screenshots on this Mac with Apple's Vision framework, not the LLM, to keep it fast.
- Idle starts after 2 minutes without input, backdated to the last input.
- Ignore temporary files, and code dependency or build folders. Store a burst of more than 50 file events in 10 seconds as one summary event. This is to reduce noise, not to restrict access.

**Known gaps**

- Apps differ in how much they expose to Accessibility. Use screenshots where they expose little.
- Some apps and protected video block screenshots.
- File events do not say which app made the change.

### 6.3 What is not recorded

- Secrets (section 3, rule 2)
- Anything while paused or before permission is given
- Anything I add to the blocklist
- Audio, camera and continuous video

### 6.4 Filtering secrets

- Skip password fields entirely, and stop recording text and screenshots while one is in use.
- Before saving, replace text that looks like a password, access key or card number with `[secret]`.
- Blur matching text in screenshots before saving them.
- Respect apps that mark copied text as private, as password managers commonly do.

This will not catch everything, such as a password written in a note. Encryption, short retention and the blocklist are the backstops.

Email addresses and ordinary numbers are stored locally, but replaced with `[email]` and `[number]` in anything sent outside this Mac.

### 6.5 Storage

- Location: `~/Library/Application Support/DesktopAutomationAgent/`, not this project folder, so activity data is never committed or synced with the code
- Encrypted with SQLCipher; the key is kept in the macOS Keychain
- Events older than 30 days and screenshots older than 7 days are deleted daily
- Screenshots are encrypted files next to the database, limited to 5 GB; the oldest are deleted first

**`events` table**

| Column | Meaning |
|---|---|
| `id` | Unique ID |
| `started_at`, `ended_at` | UTC times; `ended_at` is empty for instant events |
| `type` | Event type from 6.2 |
| `app_id`, `app_name` | Active app, if known |
| `title` | Window or page title |
| `url` | Website address |
| `element_type`, `element_label` | What was clicked or used |
| `text` | Entered, copied or visible text, after filtering secrets |
| `capture_id` | Related screenshot, if any |
| `file_path` | File events only |
| `details` | Small JSON field for extras, such as burst counts |
| `schema_version` | Allows later changes |

Separate tables hold settings and the blocklist.

### 6.6 Permissions

**Setup flow**

1. The app explains what it records, where it is kept and how to stop.
2. I choose "Allow full access" or "Not now".
3. The app walks me through each macOS permission, since macOS does not allow one prompt to cover them all.
4. It shows what is working, then starts recording.

| macOS permission | Needed for | If denied |
|---|---|---|
| Accessibility | Actions, labels, on-screen text | Record app names only |
| Screen Recording | Screenshots | Use Accessibility text only |
| Input Monitoring | Keyboard shortcuts | Skip shortcuts |
| Automation, per browser | Website addresses | Use the window title |
| Full Disk Access (optional) | File activity in protected folders | Ask for individual folders |

**During development,** macOS may grant these permissions to Terminal or Python instead of this app, so other scripts run the same way could use them too. Use a separate Python environment for this project, and turn the permissions off when not testing. Packaging it as its own signed app should fix this; do that before the five-day trial.

macOS may ask again from time to time, especially for screen recording. If a permission is removed, the app says so and keeps working with the rest.

### 6.7 Interface

**Menu bar:** recording status; pause for 15 minutes, 1 hour or until resumed; open today's timeline; edit blocklist; delete today or everything; quit.

**Timeline window:** time blocks by app, window and site; idle and excluded time; totals per app; delete any time range.

**App behavior:** starts at login (can be turned off); closing the window leaves it running in the menu bar; the menu bar icon clearly differs between recording and paused.

Phase 1 uses a plain version of the window. The full design in section 8 comes in Phase 3.

### 6.8 Check before building

**First: the recorder test.** Is Python light enough to record all day?

1. Build a tiny recorder that tracks the active app and clicks, takes screenshots at the planned rate, and reads their text.
2. Discard the captured content immediately. Save only measurements: memory, processor use, number of captures, and how large the screenshots would have been.
3. Run it for one normal workday, including time on battery. Compare battery drain with a similar day without it.

| Result | Decision |
|---|---|
| Under 5% average CPU and 300 MB memory, with no noticeable slowdown | Use Python for everything |
| Slightly over | Take fewer screenshots or read less text, then test once more |
| Still over | Rewrite only the recorder in Swift; try the command line tools before installing Xcode |

**Then, in any order:**

1. How much do my five most-used apps expose through Accessibility: actions, labels and text?
2. Can each browser I use report the active tab's address? Firefox may not.
3. Are password fields reliably detected in my browsers and apps?
4. Can the menu bar icon and the window run together smoothly in one Python app?
5. Does SQLCipher install and work with Python on this Mac?
6. Can it be packaged as a normal Mac app that keeps its permissions after being rebuilt, without Xcode?

### 6.9 Acceptance tests

| Test | Pass |
|---|---|
| Reliability | Runs for 5 workdays; restarts after a reboot; no unexplained gaps over 5 minutes |
| Accuracy | In 10 random spot checks noted live, at least 9 match the timeline |
| Performance | Recorder under 5% average CPU and 300 MB memory, measured with the window closed; no noticeable slowdown |
| Permission | Nothing is recorded before I agree; withdrawing a permission stops that recording |
| Detail | For 5 test tasks, the log shows at least 80% of the steps in the right order |
| Blocklist | Using an app or site I blocked leaves no record of its content |
| Secrets | Planted test passwords, keys and card numbers do not appear in the database or screenshots |
| Pause | No activity is recorded while paused |
| Deletion | "Delete everything" removes the database, screenshots, temporary files and the key |
| Encryption | The database and screenshots cannot be opened without the key |
| Offline | The recorder makes no outside network connections |

### 6.10 Build order

1. Run the recorder test, then the other checks in 6.8, and update this spec.
2. Build encrypted storage, secret filtering and the blocklist, with tests.
3. Build the permission setup and the menu bar controls, including pause and delete.
4. Add app, window, idle and file events.
5. Add actions, dialogs, text, shortcuts, copy and paste, and websites.
6. Add screenshots and text reading.
7. Build the timeline window.
8. Package it as a Mac app.
9. Run the five-day trial.

## 7. Phase 2 outline: Detect

1. **Split** activity into sessions, using idle time and changes of context.
2. **Generalize** events: "CS lecture 07.pdf" becomes "PDF".
3. **Match** repeated sequences in code, allowing extra or missing steps. Keep every match traceable to its events.
4. **Group** similar names with the local embedding model `nomic-embed-text`, only if step 3 misses real tasks.
5. **Settle** unclear pairs with Qwen, only if step 4 is not enough.

An LLM never searches the raw log or counts anything. Choose similarity thresholds from real data, then write the detailed spec.

## 8. Phase 3 outline: Recommend

### 8.1 Fix types

All figures are starting guesses, to be replaced with measured results.

| Fix type | Example | Active time still needed | Setup |
|---|---|---|---|
| `folder_rule` | Rename and file new PDFs | 5-20% | 5 min |
| `script` | Combine weekly files | 10-30% | 30 min |
| `shortcut` | Open a set of apps together | 10-30% | 10 min |
| `template` | Repeated email or document | 30-60% | 10 min |
| `builtin_feature` | A feature the app already has | 30-70% | 5 min |
| `batching` | Check messages at set times | 60-90% | None |
| `none` | No worthwhile fix | Not shown | - |

### 8.2 Ranking

**Score = low end of weekly minutes saved x confidence** (high 1.0, medium 0.7, low 0.4). Ties go to the easier setup.

- Show a suggestion only after at least 3 runs and at least 2 minutes saved per week.
- Show at most 10. Dismissed suggestions stay hidden unless the workflow changes significantly.
- The model never supplies counts, times or savings.

### 8.3 App screens

| Screen | Shows |
|---|---|
| **Suggestions** (home) | Total potential time saved per week, then ranked cards |
| **Suggestion detail** | Before and after steps, evidence, how savings were calculated, setup, risks |
| **Automations** | Active automations, actual time saved, recent runs, undo, on/off |
| **Timeline** | Daily activity, with delete |
| **Settings** | Privacy, blocklist, models, schedule, send log, delete everything |

**Each suggestion card has:**

- A plain title, such as "File your lecture PDFs automatically"
- The time saved per week, as the most prominent number, shown as a range
- One sentence on what would change
- How often it was seen, confidence, and setup effort
- One main button ("Preview" or "See how"), plus Snooze and Not useful

**Design rules**

- Lead with the benefit; keep technical detail on the detail screen.
- Calm look that fits in on a Mac, using the system font, in light and dark mode. Use color sparingly and never as the only signal.
- Support keyboard use and VoiceOver.
- Label estimates as estimates, and show them separately from measured savings.
- Design the empty states too: still learning, no suggestions, paused, analysis failed.
- At most one notification per week by default.

The screens are fixed and built by me; each week's analysis fills them with new content. The model writes short text only, never interface code, so the app stays consistent and safe.

**Later, more like Grammarly:** a small floating card that appears during a repeated task. It needs real-time detection and could be distracting, so add it only after weekly suggestions prove useful.

## 9. Phase 4 outline: Automate

The first automation is file organization. The app runs approved rules itself, from a fixed set of actions: rename, move, create folder. The model can suggest a rule but cannot run code.

1. **Preview** the exact before and after for every matching file.
2. **Approve** the rule. Editing it requires approval again.
3. **Run** only inside folders I choose. Wait for downloads to finish. Never overwrite, delete, or change file contents; name conflicts are skipped and reported.
4. **Log** each action before doing it, so an interrupted run can be recovered.
5. **Undo** a single file or a whole run, unless the file has since changed or moved; then report it.
6. **Pause** the rule automatically after an error.
7. **Measure** the time actually saved against the estimate.

"Pause recording" and "pause automations" are separate controls.

Generated scripts come later. They need their own safety spec before any are run.

## 10. Risks

| Risk | Response |
|---|---|
| Some apps expose little detail | Read text from screenshots; add a browser extension if needed |
| Suggestions are obvious or noisy | Require a minimum frequency, a minimum saving and a specific fix |
| Tasks vary each time | Match similar sequences, not just identical ones |
| The activity log is stolen or exposed | Encrypt it, keep it on this Mac, delete it quickly, filter secrets; turn on FileVault |
| Python is too heavy for all-day recording | Test it first; rewrite only the recorder in Swift if needed |
| Packaging a Python app is fiddly | Try it early, in 6.8, not at the end |
| Recording slows the Mac or fills the disk | React to actions, skip duplicate screenshots, cap storage at 5 GB |
| It records other people's messages or details | Keep it local; use pause or the blocklist when needed |
| The local model's suggestions are weak | Improve the workflow summaries, then try the Purdue model |
| The local model slows the Mac down | Run only when idle and plugged in, unload afterward, or use a smaller model |
| GenAI Studio changes, adds fees or goes away | No effect on the core app; stay on the local model |
| An automation damages files | Preview, approval, undo log; never delete or overwrite |
| The app becomes annoying | One notification per week; no pop-ups over other apps |
| Sharing the app is harder than running it myself | Apple signing for distribution normally needs a paid developer account; decide in Phase 5 |

## 11. Decisions

**Made:** macOS only; desktop app that lives in the menu bar; personal use first; Python for the whole app, with HTML/CSS screens, unless the recorder test fails; full access after permission, including screenshots, with secrets filtered out; file organization as the first automation; Qwen3.5 9B on this Mac as the default LLM, with Purdue's `gpt-oss:120b` as an optional upgrade; no paid LLM.

**Open**

- Which browsers need support? (before Phase 1)
- Do I want anything on the blocklist? (optional)
- Does RCAC allow GenAI Studio for a personal project, and does it log or retain API prompts? (only before turning on the Purdue model; ask rcac-help@purdue.edu)

## 12. Next steps

1. Fill in `TASKS.md` over about five normal workdays.
2. Mock up the Suggestions and detail screens with made-up data, and revise until I like them.
3. Decide which browsers need support.
4. Start Phase 1 with the recorder test in 6.8. It can run while I fill in TASKS.md.
5. Write a detailed spec for each later phase just before building it.
