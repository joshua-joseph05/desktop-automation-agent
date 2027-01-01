# Desktop Automation Agent

A Python desktop app for macOS that learns which tasks I repeat and suggests automations. Read [PLAN.md](PLAN.md) before implementing anything; it holds the design, privacy rules and build order.

## How to implement each feature

Follow these steps for every feature from PLAN.md, one feature at a time.

### 1. Explain the options and stop

Before writing any code:

- Say in plain words what the feature does and where it fits in the plan.
- Explain the realistic ways to implement it, usually 2-3. Don't invent weak options to fill the list; if there is only one sensible way, say so and why.
- For each, explain how it works and its tradeoffs, covering what matters for this feature: simplicity, speed and memory, privacy, reliability, new libraries, and how hard it is to change later.
- Recommend one and say why.
- Ask me to choose, then wait. Do not write or edit code until I have chosen.

If PLAN.md already settles part of the approach, say so and give options only for what is still open. If a better option would change the plan, point that out.

### 2. Implement my choice

- Build only the approach I chose, and only that feature.
- Keep it small enough to review in one sitting. Split a large feature into pieces and review each one before starting the next.
- If the approach turns out not to work, or a new significant choice comes up, stop and go back to step 1 instead of switching on your own.

### 3. Show me the code and explain it

After writing and testing it:

- Show me the code you wrote in the chat, in sections, with a link to each file.
- Explain each section in plain language: what it does, why it is written that way, and how it connects to the rest. Define unfamiliar terms.
- Point out anything that records activity, saves to disk, uses the internet, changes my files or adds a library.
- Say what you tested, what the results were, and what is untested or uncertain.
- Wait for my questions or approval before merging or starting the next feature.

## Git and GitHub

- Keep all work in this project's GitHub repo. Never commit directly to `main`.
- Create a new branch from an up-to-date `main` for each feature or separate part. Split a large feature into one branch per reviewable piece.
- Name branches by type: `feature/app-tracking`, `fix/idle-time`, `docs/phase-2-spec`, `test/recorder-load`.
- Make small commits, each covering one change, with a message that says what changed and why. Run the tests first.
- Push the branch and open a pull request into `main` that says what changed, how it was tested and what to review closely.
- Merge only after I approve. Then delete the branch and update local `main`.
- Never force-push, rewrite pushed commits or make the repo public unless I ask.
- Before every commit, check that it contains no recorded activity, screenshots, test results, passwords or keys.

## Small changes

Typos, small bug fixes and changes I describe exactly can skip step 1. Still use a branch, and show and explain them.
