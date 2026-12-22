# Agent Manager — Users' Guide
**V1.1 12/21/2026**

Welcome! This guide explains how to select an application type and, for Chat,
a chat setup, submit prompts to start work, use each execution mode, and configure
models, logging, and voice controls.

## Contents

1. [Overview](#1-overview)
2. [The Prompt Tab](#2-the-prompt-tab)
3. [The Parms Tab](#3-the-parms-tab)
4. [The Log Tab](#4-the-log-tab)
5. [The Help Tab](#5-the-help-tab)
6. [Typical Workflow (Summary)](#6-typical-workflow-summary)
7. [Tips & Tool Safety](#7-tips--tool-safety)
8. [Troubleshooting](#8-troubleshooting)
9. [Appendix 1 — User Files for Agent Control](#appendix-1)
10. [Appendix 2 — Notes on Collaboration Output](#appendix-2)

---

## 1. Overview

The app is organized into four tabs, shown along the top of the window:

| Tab       | Purpose                                                              |
|-----------|-----------------------------------------------------------------------|
| **Prompt** | Where you type a task, review the agent plan, and see results.       |
| **Parms**  | Choose the AI model, configure logging, and set up voice control.    |
| **Log**    | A running technical log of what the agents are doing behind the scenes. |
| **Help**   | Links to the manual, an instructional video, and version info.       |

A status bar along the bottom of the window always shows what the app is
currently doing (e.g. "Ready for prompt input.", "Running agents...").
While agents are working, a separate field on the right shows the active
agent name or names. This does not replace the status message; when several
agents run in parallel, the field lists the agents that are currently active.

During use, the app appends output records to files in the working directory:

- `plan.md` — generated Planning-mode plans
- `assistant_responses.md` — Planning capstone results and Chat replies
- `collaboration_transcript.txt` — completed Collaboration transcripts

---

## 2. The Prompt Tab

This is the main screen for choosing an application type, entering its startup
prompt, and viewing agent output. Application types are separate workflows:

### 2.1 Selecting an application type

| Application type | What it does |
|------------------|--------------|
| **Planning** | Creates a dependency-ordered plan of agents. You can review it before it runs. After it completes the system enters chat mode. |
| **Chat** | Configures one conversational agent and sends your prompt as its first message. |
| **Collaboration** | Runs an ordered set of participants for repeated cycles, sharing their transcript, and can use a structured critic to control retries, then enters chat with that transcript as context. |

When the app opens, **Chat** is selected by default, but no agent is started.
Selecting an application type does not start an agent or call the model.
Changing the application type resets and clears the current session, including
the prompt and displayed output.

### 2.2 Starting an application

1. Choose an **Application type**. In Chat mode, optionally choose a **Chat setup**.
2. Enter the startup prompt for that type in the large text box.
3. Click **submit prompt**.

Submitting the prompt starts the selected workflow. Planning and Collaboration use a startup
agent to interpret your request. Chat configures its conversational agent and
then sends your prompt as the first message.

### 2.3 Chat setup

The **Chat setup** dropdown tailors the startup instructions used to configure
the Chat assistant. It is enabled only when **Chat** is the selected application
type and no session is active. Options are read from Markdown files in the
`src/chatSetup` folder and may change as setup files are added. You can add your own files to this folder.  Current built-in
options include:

- **generic** — no special guidance (default)
- **chatWithAlexa** — converse with Amazon Alexa/Echo AI
- **psychologist** — supportive, psychology-oriented conversation guidance

Planning and Collaboration do not use Chat setup files. The selected setup is
used the next time you submit a Chat startup prompt; it does not change the
instructions for an ongoing chat.

### 2.4 Planning mode

The planner creates a dependency-ordered plan. The initial prompt can be unstructured (but very specific). The planner will determine how many agents should be created, the order in which they should run, and which can be run in parallel.
Once a plan is created, one of two things happens:

- **Auto accept plan is OFF (default):** The proposed plan is displayed in
  the output area, and the **run plan** button becomes active. Read over the
  plan, and click **run plan** when you're ready to let the agents actually
  do the work. If you do not like the plan, reform your prompt.
- **Auto accept plan is ON:** The plan runs immediately — there's nothing to
  review or click.

You can toggle **auto accept plan** with the checkbox at the top of the
screen at any time. Turning it on disables the "run plan" step for future
prompts; turning it off restores manual review.

When a plan runs, the status bar shows **Running agents...**, the **submit
prompt** and **run plan** buttons are disabled, and **stop run** becomes
active. When execution finishes, the capstone agent's final answer is shown
and the app enters chat with the run's results as context.

### 2.5 Chat mode

Chat can be selected directly, or entered automatically after a Planning run
or Collaboration finishes. When selected directly, the first submitted prompt
configures the chat agent and is also sent as its first message. After that,
submit each follow-up message in the same box:

1. Type a message in the prompt box.
2. Click **submit prompt**.

Your message and the assistant's reply are appended to the output. When Chat
follows Planning, the Capstone agent's results are supplied as context. When Chat follows
Collaboration, the collaboration transcript is supplied as context.

### 2.6 Collaboration mode

Collaboration allows an ordered list of agents to collaborate by contributing to a shared transcript. They execute one after another in a *cycle*. The number of cycles is specified by the user.

In a cycle each participant receives the shared instructions, a prompt specific to that agent, and the transcript of all earlier contributions. It then contributes its output to the transcript.

After the initial cycles have finished the moderator asks you if you want to
finish (and so switch to chat mode) or continue. To continue, specify how many additional cycles to run. For example, answer **"Finish"** or **"Continue for 2 more cycles."**. When cycling is finished the chat agent then starts with the completed transcript as context. You can ask questions about the collaboration at that point.

Long collaborations automatically summarize earlier rounds as the combined transcript and research evidence approach the context limit, keeping recent rounds verbatim.

#### Collaboration Structure
It is useful to divide the starting prompt into clearly defined sections, as suggested below. 
 
**Shared Task**: 
  This section will result in a prompt shared by all agents. 
  State the task and any decision criteria explicitly. “Find the best system”
  is easier to answer usefully if you explain what “best” means and for whom.
  Instead of 'Shared Task', a section labeled **Problem** is suggested if you are trying to solve a specific problem (say in mathematics, physics, or the like), where a concrete final solution is desired. 
  
  This section should also include `initial cycles`. That is the number of times the list of agents will be executed. After those have been completed, you will be asked if you want to execute more cycles and how many.

**Required Result**: optional. If used it will be shared with all agents. It can specify
  output criteria and constraints, such as required assumptions, format, proof rigor, or unit conventions. 

**Capstone Agent**: this section is optional. It describes what you want it to do: for example, judge which participant made the most persuasive case, or synthesize the group's recommendations. The Capstone is not a discussion participant. It runs after each completed *block* of cycles, before the moderator asks whether to finish and switch to chat or continue. Its output is shown separately and is *not* included in the collaboration transcript. If you continue for more cycles the Capstone runs again after those cycles; if you do not request one, no Capstone agent is created. 
 
**Participants**: The last section of your initial prompt should be a numbered list of agents. Specify each participant in the order you want them to execute. For each agent, give **name and specific role**. This will be the initial prompt for each agent. Keep each participant's role distinct. For example, ask a summarizer to
synthesize the current proposal rather than introduce another specialist
viewpoint.  

For each agent, ask that its output be concise. The full transcript is provided
on later turns, so very long contributions make the run more expensive and
can eventually approach the model's input limits. 

For historical figures, describe the exercise as a simulation, give each
person a historically grounded role, and ask agents to distinguish documented
views from interpretation. Avoid asking them to invent quotations. 

Do not assign solution steps or named theorems to agents before they have
explored the problem. Give roles and verification obligations instead.

If you have a critic agent it must be the last in this list. The purpose of the critic is to decide if the problem has been solved and cycles should stop. Your prompt for the critic should contain the criteria that determines if the problem has been solved. The critic returns `solved`, `unsolved`, or `blocked`. When `unsolved` is returned you should specify that output should also contain numbered defects and concrete revision instructions. This will help the other agents when a new cycle is started. When `solved` is returned, you should have the critic explain the solution. `solved` or `blocked` stops the agent cycles even if `maximum cycles` or `initial cycles` has not been reached. If `maximum cycles` is reached without the critic declaring `solved` or `blocked`, the collaboration stops, the optional Capstone agent still runs if configured, and the stop reason is shown in the status bar.

Example prompts are given below.

#### Example 1: Historical collaboration about slavery

```text
Create a historical collaboration about slavery in the United States.

SHARED TASK
Debate the question: “On what grounds should slavery be abolished, and what
responsibilities did political leaders and citizens have to end it?”

This is a fictional, retrospective discussion among people from different
periods—not a claim that they met. Represent each person's documented views
and historical context accurately. Do not invent quotations or present modern
interpretations as their own words. Make clear when a position changed over
time or when the historical record is uncertain. Treat slavery as a grave
injustice; do not defend it as morally acceptable. Each participant should
respond to earlier contributions and offer a distinct perspective.

CYCLE SETTINGS
Initial cycles: 2

PARTICIPANTS, IN THIS ORDER:   
1. Thomas Jefferson  
   Specific role: Discuss the ideals expressed in the Declaration of
   Independence alongside the contradiction of Jefferson enslaving people.
   Reflect the limits and tensions in his documented views; do not excuse the
   contradiction or invent private thoughts.

2. Abraham Lincoln  
   Specific role: Discuss the political and constitutional context of the
   Civil War, his evolving public position on slavery, and the limits and
   consequences of his policies. Avoid portraying his views as identical to
   later civil-rights positions.

3. Martin Luther King Jr.  
   Specific role: Offer a civil-rights and moral perspective on slavery's
   legacy, equality, and the responsibility to oppose injustice. Make clear
   that his life and work came much later than Jefferson's and Lincoln's.

```
When the moderator asks you whether to finish or continue, a possible response is:

```text
Continue for 2 more cycles.
```

The collaboration will run two more complete cycles, then the moderator will ask
again.

#### Example 2: Collaboratively evaluate political systems

```text
Create a collaboration to propose and evaluate a political system for a large,
diverse country.

SHARED TASK
Work toward a defensible proposal for a political system. Evaluate options
against these criteria: protection of individual rights, meaningful public
participation, accountability, peaceful transfer of power, political
stability, and representation of regional and minority interests. Explain
trade-offs; do not claim that one arrangement is universally best for every
country. Consider relevant choices such as parliamentary or presidential
government, proportional or district representation, federalism, and
constitutional safeguards.

Each specialist should contribute ideas in the first cycle, respond to the
other contributions in later cycles, and revise or qualify their position
when appropriate. The summarizer should end each cycle with a concise
“Current proposal” and a short list of unresolved questions. Update the
proposal after each later cycle rather than simply repeating the previous
summary.

CYCLE SETTINGS
Initial cycles: 2

PARTICIPANTS, IN THIS ORDER
1. Lawyer
   Specific role: Analyze constitutional design, enforceable rights, checks
   and balances, and how the proposal could be implemented and challenged
   lawfully.

2. Political scientist
   Specific role: Compare institutional designs and their likely effects on
   representation, governance, stability, and peaceful transfers of power.
   Identify assumptions and relevant real-world trade-offs.

3. Philosopher
   Specific role: Examine the proposal's values, legitimacy, liberty,
   equality, and obligations to minority groups. Point out conflicts between
   the stated criteria.

4. Summarizer
   Specific role: Do not introduce a separate specialist argument. At the end
   of each cycle, synthesize the strongest compatible ideas into a concise
   current proposal, note meaningful disagreements, and list unresolved
   questions. In later cycles, revise the proposal in light of the new
   contributions.
```

#### Example 3: Prove a theorem

```text
Solve the following problem using collaboration.

PROBLEM
For a finite group G and a subgroup H, prove that |H| divides |G|.

REQUIRED RESULT
A complete, rigorous proof that uses only stated assumptions and standard
definitions. Do not assume Lagrange's theorem or any equivalent result.

INITIAL CYCLES
1

CRITIC AGENT
  completion_mode: critic_decides
  critic_agent_name: LaGrange
  maximum cycles: 4

PARTICIPANTS, IN THIS ORDER
1. Problem Interpreter
   Restate the hypotheses and conclusion in precise mathematical language.
   Identify relevant definitions and separate assumptions from claims that
   remain to be proved.

2. Solution Explorer
   Independently explore valid approaches. Compare possible strategies and
   identify essential intermediate claims. Do not assume a particular named
   technique.

3. Proof Developer
   Develop a candidate proof from the strongest ideas in the transcript.
   State every assumption and inference; mark any unresolved gap.

4. Edge-Case Reviewer
   Look for missing cases, circular reasoning, hidden assumptions, and
   unjustified counting claims.

5. Proof Writer
   Produce one coherent proof. Define symbols, number major claims, preserve
   all necessary assumptions, and do not conceal unresolved issues.

6. Critic
   Your name is LaGrange. Independently verify the complete proof.
   Return status="solved" only when every step is complete and correct.
   Return status="unsolved" with numbered defects and concrete revision
   instructions when a defect is fixable. Return status="blocked" only when
   essential information is missing.

```

#### Example 4: Solve a numeric physics problem

```text 
Solve the following problem using collaboration.

PROBLEM
A 2 kg block starts from rest and slides 4 m down a frictionless 30-degree
incline. Find its speed at the bottom.

REQUIRED RESULT
State the assumptions and sign convention, derive the result, include unit
conversions and substitutions, report an exact or symbolic result if useful,
and give the numerical answer with appropriate units and precision.

INITIAL CYCLES
1

CRITIC AGENT
  completion_mode: critic_decides
  critic_agent_name: Newton
  maximum cycles:4 

PARTICIPANTS, IN THIS ORDER
1. Problem Interpreter
   Identify known quantities, unknown quantities, requested output, units,
   and any missing or ambiguous information. Do not invent data.

2. Model and Assumption Explorer
   Independently determine which physical models or principles may apply.
   Explain how assumptions such as a frictionless incline affect the choices.

3. Derivation Developer
   Develop a candidate derivation using the justified model. State equations,
   coordinate conventions, substitutions, and intermediate assumptions.

4. Calculation and Units Specialist
   Check algebra, numerical substitutions, unit conversions, significant
   figures, signs, and powers of ten.

5. Sanity and Edge-Case Reviewer
   Check dimensions and limiting or special cases implied by the problem.
   Point out any result that violates a physical constraint or boundary.

6. Solution Writer
   Present one coherent derivation and final answer. Separate assumptions,
   derivation, and conclusion.

7. Critic
   Your name is Newton.  Verify interpretation, model choice, derivation,
   units, calculation, limiting behavior, and whether the requested quantity
   was found. Return status="solved" if a solution has been found and is acceptable; return "unsolved" with numbered defects and concrete revision instructions so that
   the next cycle is more likely to find the solution; return "blocked" for genuinely missing data.
```

#### Example 5: Debate

```text 
Create a collaboration debate to decide which of these works is the great American
drama: Death of a Salesman, Angels in America, or Who's Afraid of Virginia
Woolf.

SHARED TASK
Each participant should make the strongest evidence-based case for their
assigned play. Debate what “great American drama” should mean, considering
criteria such as dramatic craft, originality, emotional power, cultural and
historical influence, critical reception, notable productions, and lasting
relevance. Address the other participants’ arguments directly, acknowledge
meaningful counterevidence, and avoid treating awards or popularity as the sole
measure of greatness.  

Each Agent must adhere to these instructions:
-------------------------
RESEARCH REQUIREMENT
Before making your opening case, and as needed in subsequent rounds, each
advocate must use internet search or browsing tools to research their assigned
play; do not rely on memory alone. Find and verify relevant critical reviews,
awards, production history, and box-office or audience-reception information
where reliable data exists. Support important factual claims with links and
dates, drawing on at least two independent credible sources where possible.
Prefer primary sources for awards and box-office figures, and established
publications for criticism.

Be precise about which production, revival, or adaptation each fact concerns; do
not imply that one production’s box office represents the play’s entire history.
If reliable box-office data is unavailable, say so and use other reception
evidence. If sources disagree, describe the disagreement rather than guessing.
Do not invent quotations, statistics, or citations. If you cannot access
internet research tools, state that clearly before your case and do not claim to
have researched or verified sources.

RESEARCH BUDGET
Research efficiently. For the opening case, use at most two focused searches
and fetch at most three source pages. Choose searches that cover several
criteria at once, and select pages that together support the key claims; prefer
a primary awards or production source and an independent established
publication. Do not search separately for every criterion. If a key fact
cannot be verified within this budget, say so rather than guessing. In later
cycles, reuse retained research and search only for evidence that is missing,
disputed, or needed for a new claim.

Successful research-tool results are retained within a size limit and supplied
to you in later rounds when retained, including useful findings that you did
not use in an earlier contribution. Do not output separate research notes or a
ledger. Cite the source URL for factual claims, and only make claims supported
by the retained source text.

Keep each public contribution concise (no more than 200 words) and substantive.
In the first cycle, establish your case and strongest evidence. In later cycles,
respond to the other advocates, refine your criteria or claims when warranted,
and make a final case. Do not force consensus: conclude by stating why your play
is the greatest, while fairly noting the closest rival.
--------------------------------------

CYCLE SETTINGS
Initial cycles: 2

CAPSTONE AGENT
Judge which advocate was most persuasive based on the quality and relevance of
their evidence, the strength of their reasoning, how fairly they addressed
counterarguments, and how well their case applied the shared criteria. Compare
the advocates rather than simply choosing the play you personally prefer.
Name the most persuasive advocate, explain the decisive reasons, and note any
important uncertainty or limitation in the debate. Use only evidence and
citations available in the collaboration transcript; do not introduce unsupported
facts. The Capstone is not a debate participant.


PARTICIPANTS, IN THIS ORDER
1. Death of a Salesman Advocate
   Specific role: Defend Death of a Salesman as the great American drama.
   Research and discuss its dramatic achievement, themes, influence, critical
   reception, awards, and significant productions or reception data where
   available.

2. Angels in America Advocate
   Specific role: Defend Angels in America as the great American drama. Research
   and discuss its dramatic achievement, themes, influence, critical reception,
   awards, and significant productions or reception data where available.

3. Who's Afraid of Virginia Woolf?  Advocate
   Specific role: Defend Who's Afraid of Virginia Woolf? as the great American
   drama. Research and discuss its dramatic achievement, themes, influence,
   critical reception, awards, and significant productions or reception data
   where available.

```

### 2.7 Stopping a run and ending speech

Click **stop run** (labeled **end run** in Chat mode) to cancel active work or end the current session. After
confirmation, the app clears its agents, results, conversation context, and
displayed output. You can then select an application type and, for Chat, a chat setup,
enter a prompt, and click **submit prompt** to start a new workflow. During Collaboration, this also ends the current cycle sequence.

Click **end speech** while audio is playing to stop the current spoken output (or cancel a running voice test) without ending the session.

### 2.8 Test button

The **Test** button plays a spoken sample for every available US English Edge-TTS voice in sequence (requires internet access). It is primarily for auditioning voices and testing speech output; click **end speech** to stop it early.

---

## 3. The Parms Tab

Use this tab to configure how the app behaves before (or between) prompts.
Settings are saved to `src/app_settings.json` automatically when you leave the
**Parms** tab.

### 3.1 Display settings

Under **Display**, set **Font size** (integer from 6 to 48). Font size changes
apply after restarting the app.

### 3.2 Model selection

Under **Language model**, enter the **Provider** (for example `google`, `openai`,
or `anthropic`) and **Model** name you want agents to use. You must have an
account with that supplier and set the corresponding API key environment
variable (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`).

### 3.3 Logging options

Under **Logging**, two checkboxes control what gets written to the Log tab:

- **Log Agents** — logs detailed agent activity (prompts, tool calls, tool
  results, token usage, and final results).
- **Log Logic** — logs internal application/logic-layer activity.

Both are off by default. Turn them on if you want to inspect what's
happening under the hood, or when troubleshooting. A compact failure summary,
including any token usage reported before the failure, is logged even when
**Log Agents** is off. A provider may not report token usage for a rejected
request.

### 3.4 Speech options

Under **Speech**, speech input and output are separated:

- **Speech Input (Chat mode only)** — input is captured only after Chat mode
  is active and its first prompt has been submitted using the text box and
  **submit prompt** button. After a planning or collaboration handoff, enter
  that first Chat prompt the same way. The microphone does not capture audio
  outside an eligible Chat turn. Enabling speech input loads the
  `faster-whisper` `small` model on CPU (downloaded on first use, which may
  take a moment).
- **Auto-submit after silence** — when checked, speak naturally without wake,
  execute, or cancel phrases. The app submits the recognized prompt after the
  configured silence delay, then listens again after responding.
- **Silence delay** — the quiet period after speech that ends an auto-submit
  turn (default: 5 seconds; configurable from 1 to 30 seconds). Longer delays
  can help when a speaker, including an external speech-enabled model, pauses
  between clauses.
- **Phrase controls (Chat mode only)** — when auto-submit is off, use the
  configured **Wake phrase** (default: `agent manager`), **Execute phrase**
  (default: `go ahead`), and **Cancel phrase** (default: `ignore input`).
  Phrase matching is not case-sensitive.
- **Speak Chat responses** — reads Chat-mode replies aloud using Edge-TTS
  (requires an internet connection).
- **Speak collaboration contributions** — when enabled together with Speech
  Output, reads each collaboration contribution, capstone result, and completion
  announcement aloud. Collaboration speech is off by default.

**Persistence:** `Auto-submit after silence`, `Silence delay`, and `Speak
collaboration contributions` are saved in `src/app_settings.json` when you leave
the **Parms** tab. `Speech Input`, `Speech Output`, and the wake/execute/cancel
phrases reset to their defaults each time the app starts.

**Typical voice flow:**
1. Start Chat mode or wait for a handoff, then type the first Chat prompt and
   click **submit prompt**.
2. Enable Speech Input on the **Parms** tab.
3. In auto-submit mode, speak and pause for the configured delay. Otherwise,
   say the wake phrase, your request, then the execute phrase (or cancel
   phrase to discard it).
4. When the app responds, it resumes listening for the next Chat turn.

An external speech-enabled model can use this feature if audio is routed
between the model and the app (for example through the system microphone and
speakers or a virtual audio device). This is audio-based interaction, not a
direct model/API connection; transcription and silence timing affect turn
boundaries.

### 3.5 Model and web usage limits

The app applies editable per-agent limits to model requests, tool calls, and
reported input/output tokens. It also limits extracted webpage text and the
number of agents running concurrently. Adjust these values in
`src/logic/llm_limits.py`.

`COUNT_INPUT_TOKENS_BEFORE_REQUEST` is enabled by default to check the
per-request input-token limit before sending the prompt. Turn it off in
`src/logic/llm_limits.py` if a custom provider does not support server-side
token counting; in that case, the per-request check happens after a response.
Aggregate limits still apply either way.

---

## 4. The Log Tab 

This tab displays a scrollable technical log — agent prompts,
tool calls and results, token usage, and final outputs — controlled by the
**Log Agents** / **Log Logic** checkboxes on the Parms tab. (The text area is
currently editable.) It's primarily
useful for troubleshooting or understanding exactly what the agents did.
Compact failed-run summaries are always shown, even when detailed agent
logging is disabled.

---

## 5. The Help Tab 

Three buttons open resources in your default web browser:

- **Show Manual** — opens the full written manual (Google Doc).
- **Show Video** — opens an instructional walkthrough video (YouTube).
- **Show Version** — opens the app's version/info page.

---

## 6. Typical Workflow (Summary) 

1. **(Optional)** Go to **Parms** and choose your model, logging, and speech
   preferences.
2. Go to **Prompt**, choose an **Application type** and (for Chat) a **Chat
   setup**, type your request, and click **submit prompt**. Choosing an option
   alone does not start an agent; the prompt submission does.
3. Follow the selected workflow:
   - **Planning:** review the generated plan and click **run plan** (unless
     **auto accept plan** is checked).
   - **Chat:** continue the conversation in the prompt box.
   - **Collaboration:** follow the transcript, then answer the moderator's
     continue-or-finish question.
4. Watch progress in the status bar; check the **Log** tab for details if
   needed.
5. After Planning or Collaboration completes, ask follow-up questions in chat or
   click **stop run** to end the session and start fresh next time.

---

## 7. Tips & Tool Safety

- If **submit prompt** or **run plan** appear disabled, it's usually because
  agents are already running, or because you're waiting on a step (e.g. a
  plan that hasn't been generated yet). Check the status bar for what's
  currently happening.
- Turning on **auto accept plan** is convenient for routine tasks where you
  trust the planner's breakdown, but you lose the chance to catch a plan
  that heads in the wrong direction before it runs.
- If you use voice control, choose wake/execute/cancel phrases that are
  unlikely to come up naturally in normal conversation, to avoid accidental
  triggers.
- Web search providers can fail temporarily. The app tries alternate
  providers; if they all fail, the agent receives the error and can try a
  more focused search instead of stopping the entire run.
- **Tool safety:** `run_python` always prompts for confirmation before executing
  a script. `write_file` replaces an existing file's contents by default (unless
  the agent passes `append=true`), so review plans before approving runs that
  modify files.

---

## 8. Troubleshooting

| Issue | What to check |
|-------|----------------|
| Invalid provider or model error | Confirm **Provider** (`google`, `openai`, or `anthropic`) and **Model** on the **Parms** tab match a model available to your API key, and leave the **Parms** tab so the change saves. |
| Missing or rejected API key | Verify `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY` is set in your environment (not in `src/app_settings.json`). |
| Speech output unavailable at startup | Edge-TTS requires an internet connection to fetch voices and synthesize speech. The app still runs normally without speech. |
| Settings warning on startup / reset needed | Check or delete `src/app_settings.json`; the app recreates it with valid defaults on the next launch. |
| Run stops with usage-limit error | Check or adjust per-agent limits in `src/logic/llm_limits.py`, and inspect the **Log** tab for token/tool counts. |
   
# Appendix 1
## User Files for Agent Control
### src/chatSetup  
Use this folder to store (md) files to setup the chat mode. You can specify how the chat agent is to behave (e.g. as a famous person), or any other details. Name the file appropriately as it appears in a drop-down menu on the Prompt Page. The content of one of these files will precede any initial prompt you give (in chat mode).
  
### src/prompts 
Put (md) files in this folder for saving and editing prompts you might wish to reuse. Often, for long prompts, it takes a few tries to get it right. A file in this folder gives you a place to edit a prompt under development, and/or to reuse a prompt. To use one, ask an agent that has the `read_file` tool to read `prompts/foo.md` (this relies on the agent's `read_file` tool rather than a special GUI command).

### src/skills
Put (md) files in this folder that contain useful instructions to potentially many agents. An example is `src/skills/drawing.md`, which tailors all drawing with specific parameters. Here is an example:  

```
---
usage: >-
  Use this skill for drawing requests. 
---

# Drawing

FOLLOW THESE INSTRUCTIONS:

You are creating a drawing using SVG.

1. Generate valid SVG XML.
2. Use a viewBox of "0 0 800 600".
3. Use a white background.
4. Save the SVG to "drawing.svg".

Do not simply describe the drawing.
You must create it.
```
 
A file in this folder MUST start with YAML front matter enclosed by `---` lines containing a string `usage` field (for example `usage: >-` for a folded multiline string, or `usage: "..."` for a single-line string). The `usage` text should briefly describe when the skill applies. All skill usage descriptions are included in the `get_skill` tool description for agents that have `get_skill` assigned; the full Markdown body after the front matter is only loaded when an agent actually calls `get_skill`. In this example, if a prompt asks to "draw a cat" and the agent has `get_skill`, it can fetch `src/skills/drawing.md` and follow those instructions.
   
# Appendix 2
## Output from Collaboration to Prove Lagrange's Theorem

When warranted, agents produce Markdown and LaTeX prose. To render such text
externally, you can use tools such as:

- https://omypdf.com/
- https://stackedit.io/
- https://upmath.me/

### Note on the `solveLagrange.md` sample run

In an earlier sample run of `src/prompts/solveLagrange.md`, the output ended with
the **Moderator** asking whether to finish or continue after Cycle 1 even though
the prompt intended `critic_decides` mode. Two formatting issues in the prompt
caused confusion:

1. Under `CRITIC AGENT`, `completion_mode: critic_decides` had a stray trailing
   backtick (fixed in Example 3 above).
2. The prompt did not clearly bind the final **Critic** participant to the
   structured `critic_decides` configuration.

When `critic_decides` is configured cleanly, the designated critic runs last in
each cycle and stops the collaboration automatically upon returning `solved` or
`blocked` (or when `maximum cycles` is reached, still running the optional
Capstone agent and reporting the stop reason in the status bar).