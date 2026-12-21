# Agent Manager — Users' Guide

Welcome! This guide explains how to select an application type and, for Chat,
a chat setup, submit prompts to start work, use each execution mode, and configure
models, logging, and voice controls.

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

The planner creates a dependency-ordered plan.The inital prompt can be unstructured (but very specific). The planner will determine how many agents should be created, the order in which they should run, and which can be run in parallel.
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

After the initial cycles have finished the moderator asks the user if she wants to
finish (and so switch to chat-mode) or continue. To continue she specifies how many additional cycles to run. For example, answer **"Finish"** or **“Continue for 2 more cycles.”**. When cycling is finished the chat agent then starts with the completed transcript as context. You can ask questions about the collaboration at that point.

#### Collaboration Structure
It is useful to divide the starting prompt into clearly defined sections, as suggested below. 
 
**Shared Task**: 
  This section will result in a prompt shared by all agents. 
  State the task and any decision criteria explicitly. “Find the best system”
  is easier to answer usefully if you explain what “best” means and for whom.
  Instead of 'Shared Task', a section labeled **Problem** is suggested if you are trying to solve a specifc problem (say in mathematics, physics, or the like), where a concrete final solution is desired. 
  
  This section should also include `initial cycles`. That is the number of times the list of agents will be executed. After those have been completed, the user will be asked if she wants to execute more cycles and how many.

**Required Result**: optional. If used it will be shared with all agents. It can specify
  output criteria and constraints, such as required assumptions, format, proof rigor, or unit conventions. 

**Capstone Agent**: this section is optional. It describes what you want it to do: for example, judge which participant made the most persuasive case, or synthesize the group's recommendations. The Capstone is not a discussion participant. It runs after each completed *block* of cycles, before the moderator asks whether to finish and switch to chat or continue. Its output is shown separately and is *not* included in the collaboration transcript. If you continue for more cycles the Capstone runs again after those cycles; if you do not request one, no Capstone agent is created. 
 
**Participants**: The last section of your intital prompt should be a numbered list of agents. Specify each participant in the order you want them to execute. For each agent, give **name and specific role**. This will be the inital prompt for each agent. Keep each participant's role distinct. For example, ask a summarizer to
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

If you have a critic agent it must be the last in this list. THe purpose of the critic is to decide if the problem has been solved and cycles should stop. Your prompt for the critic should contain the criteria that determines if the problem has been solved. The critic returns `solved`, `unsolved`, or `blocked`. When `unsolved` is returned you should specify that output should also contain numbered defects and concrete revision instructions. This will help the other agents when a new cycle is started.  When `solved` is returned, you should have the critic explain the solution. `solved` stops the agent cycles, even if the `maximum cyles` has not been reached, nor the `initial cycles`. 

Example prompts are give below.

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
When the moderator asks yhou whether to finish or continue, a possible response is:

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
  completion_mode: critic_decides` 
  critic_agent_name: LaGrange
  maximum cycles:4 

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
   was found. Return status="solved" if a solution has been found and is acceptable; returhn "unsolved" with numbered defects and concrete revision instructions so that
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

### 2.7 Stopping a run

Click **stop run** to cancel active work or end the current session. After
confirmation, the app clears its agents, results, conversation context, and
displayed output. You can then select an application type and, for Chat, a chat setup,
enter a prompt, and click **submit prompt** to start a new workflow. During Collaboration, this also ends the current cycle sequence.

### 2.8 Test button

The **Test** button was used by the developer to test parts of the system. It is not useful for you, the user, unless you want to modify code and test pieces of the code you modified.

---

## 3. The Parms Tab

Use this tab to configure how the app behaves before (or between) prompts.

### 3.1 Model selection

The **Select Model** dropdown lists the available AI models. 
```
Pick whichever model you'd like new agents to use. You must have an account from the model supplier and have set an environment variable to your api_key (as specified by the supplier). The suppliers supported are OpenAI, Anthropic, and Google.

### 3.2 Logging options

Under **Logging**, two checkboxes control what gets written to the Log tab:

- **Log Agents** — logs detailed agent activity (prompts, tool calls, tool
  results, token usage, and final results).
- **Log Logic** — logs internal application/logic-layer activity.

Both are off by default. Turn them on if you want to inspect what's
happening under the hood, or when troubleshooting. A compact failure summary,
including any token usage reported before the failure, is logged even when
**Log Agents** is off. A provider may not report token usage for a rejected
request.

### 3.3 Speech options

Under **Speech**, speech input and output are separated:

- **Speech Input (Chat mode only)** — input is captured only after Chat mode
  is active and its first prompt has been submitted using the text box and
  **submit prompt** button. After a planning or collaboration handoff, enter
  that first Chat prompt the same way. The microphone does not capture audio
  outside an eligible Chat turn.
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
- **Speak Chat responses** — reads Chat-mode replies aloud.
- **Speak collaboration contributions** — when enabled together with Speech
  Output, reads each collaboration contribution and capstone result aloud.
  Collaboration speech is off by default.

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

### 3.4 Model and web usage limits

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

This tab displays a scrollable, read-only technical log — agent prompts,
tool calls and results, token usage, and final outputs — controlled by the
**Log Agents** / **Log Logic** checkboxes on the Parms tab. It's primarily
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

## 7. Tips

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

## 8. Adding Skills

Add a Markdown file anywhere under `src/skills` to make a skill available to
agents. The filename without `.md` is the skill keyword passed to the
`get_skill` tool. Skill keywords must be unique, including across subfolders.

Each file must begin with YAML front matter containing a short `usage`
description, followed by a closing `---` line. Put the full skill instructions
in the Markdown body after that line:

```md
---
usage: >-
  Use this skill for drawing requests. Create an SVG and save its XML in a file.
---

# Drawing

Create the drawing as SVG and place the XML in a file.
```

The `usage` description appears in the `get_skill` tool's description so an
agent can decide when to request the skill. When called with the filename
keyword (for example, `drawing` for `drawing.md`), `get_skill` returns the
Markdown body. New files are loaded when the application initializes; restart
the app after adding or editing a skill.
   

# Appendix
## Output from Collaboration to Prove Lagrange's Thereom

=================================== 
Note: to render the text, use one of these websites:
- https://omypdf.com/
- https://stackedit.io/
- https://upmath.me/
=================================== 

Starting collaboration...

Round 1 — Solver:
### Definitions and Hypotheses

Let $(G, \cdot)$ be a finite group, writing juxtaposition $ab$ for $a \cdot b$. By the standard group axioms:
- **Closure:** For all $a, b \in G$, $ab \in G$.
- **Associativity:** For all $a, b, c \in G$, $(ab)c = a(bc)$.
- **Identity:** There exists $e \in G$ such that $eg = ge = g$ for all $g \in G$.
- **Inverses:** For each $g \in G$, there exists $g^{-1} \in G$ such that $gg^{-1} = g^{-1}g = e$.

Let $H \subseteq G$ be a subgroup of $G$. That is:
- $e \in H$ (in particular, $H \neq \emptyset$);
- **Closure:** For all $h_1, h_2 \in H$, $h_1h_2 \in H$;
- **Inverses:** For all $h \in H$, $h^{-1} \in H$.

*(Remark: If one uses the equivalent one-step definition—$H$ is a nonempty subset of $G$ closed under $xy^{-1}$—the three conditions above follow immediately: picking $h \in H$ gives $e = hh^{-1} \in H$; then for any $h \in H$, $h^{-1} = eh^{-1} \in H$; and for any $h_1, h_2 \in H$, $h_1h_2 = h_1(h_2^{-1})^{-1} \in H$, since $h_2h_2^{-1} = h_2^{-1}h_2 = e$ implies $(h_2^{-1})^{-1} = h_2$ by uniqueness of inverses.)*

For any finite set $S$, $|S| \in \mathbb{Z}_{\ge 0}$ denotes its cardinality. Since $G$ is finite and $e \in H \subseteq G$, both $G$ and $H$ are finite and nonempty ($|G| \ge 1$ and $|H| \ge 1$). For integers $a, b \in \mathbb{Z}$, we say $a$ **divides** $b$ (written $a \mid b$) if there exists $k \in \mathbb{Z}$ such that $b = ka$.

**Goal:** Prove that there exists an integer $k \ge 1$ such that $|G| = k|H|$, and hence $|H| \mid |G|$.

**Assumptions explicitly excluded:** We do not assume Lagrange's theorem, the orbit–stabilizer theorem, the index formula $[G:H] = |G|/|H|$, quotient-group cardinality formulas, or the assertion that cosets partition $G$ into equal-sized sets. Only the group and subgroup axioms above and the following elementary set-theoretic facts are used:
1. If $f : A \to B$ is a bijection and $A$ is finite, then $B$ is finite and $|B| = |A|$.
2. If $G$ is finite, its power set $\mathcal{P}(G)$ is finite (hence every subset of $\mathcal{P}(G)$ is finite).
3. If $C_1, \dots, C_k$ ($k \ge 1$) are finite, pairwise disjoint sets, then $\bigcup_{i=1}^k C_i$ is finite and $\left|\bigcup_{i=1}^k C_i\right| = \sum_{i=1}^k |C_i|$ (which follows by induction on $k$ from $|A \cup B| = |A| + |B|$ for disjoint finite sets $A, B$, with base case $k = 1$ immediate).

---

### Proof Strategy

Three standard approaches prove the result:
1. **Left cosets via an equivalence relation:** Define $a \sim b \iff b^{-1}a \in H$, prove $\sim$ is an equivalence relation, identify its equivalence classes as the left cosets $aH = \{ah : h \in H\}$, and show each $aH$ is in bijection with $H$.
2. **Direct left-coset partition:** Define $gH = \{gh : h \in H\}$ directly, prove that the distinct left cosets cover $G$ and are pairwise disjoint, and prove $|gH| = |H|$ via the bijection $h \mapsto gh$.
3. **Group actions:** Let $H$ act on $G$ by right multiplication $h \cdot g = gh^{-1}$ (or left multiplication $h \cdot g = hg$); the orbits are cosets and all stabilizers are trivial.

Approach 2 is the most direct and self-contained: it uses no auxiliary theorem on equivalence relations or group actions and avoids needing inverses inside the bijection. (Right cosets $Hg = \{hg : h \in H\}$ work symmetrically.) Note that $G$ is **not** assumed to be abelian, so care is taken to distinguish left and right multiplication throughout.

---

### Proof

For each $g \in G$, define the **left coset** of $H$ determined by $g$ to be the subset
$$gH = \{gh : h \in H\} \subseteq G$$
(the inclusion $gH \subseteq G$ holds by closure of $G$, since $H \subseteq G$). Define
$$\mathcal{L} = \{gH : g \in G\} \subseteq \mathcal{P}(G)$$
to be the **set** of all distinct left cosets of $H$ in $G$. Because $\mathcal{L}$ is a set of subsets of $G$, equal cosets $g_1H = g_2H$ correspond to a single element of $\mathcal{L}$.

**Claim 1 (Covering and nonemptiness).** *For every $g \in G$, $g \in gH$ (so $gH \neq \emptyset$). Moreover,*
$$G = \bigcup_{C \in \mathcal{L}} C.$$

*Proof.* Let $g \in G$. Because $H$ is a subgroup, $e \in H$, so by the identity axiom $g = ge \in \{gh : h \in H\} = gH$. Hence $gH \neq \emptyset$. Since every $C \in \mathcal{L}$ is a subset of $G$, we have $\bigcup_{C \in \mathcal{L}} C \subseteq G$. Conversely, for every $g \in G$, we have $g \in gH$ and $gH \in \mathcal{L}$, so $g \in \bigcup_{C \in \mathcal{L}} C$. Thus $G = \bigcup_{C \in \mathcal{L}} C$. $\square$

**Claim 2 (Equality criterion for left cosets).** *For all $a, b \in G$, the following statements are equivalent:*
1. $aH = bH$;
2. $a \in bH$;
3. $b^{-1}a \in H$.

*Proof.*
- $(1) \implies (2)$: Suppose $aH = bH$. By Claim 1, $a \in aH$, so $a \in bH$.
- $(2) \implies (3)$: Suppose $a \in bH$. Then there exists $h \in H$ such that $a = bh$. Multiplying both sides on the left by $b^{-1}$ and applying associativity, the inverse axiom, and the identity axiom gives
  $$b^{-1}a = b^{-1}(bh) = (b^{-1}b)h = eh = h \in H.$$
- $(3) \implies (1)$: Suppose $b^{-1}a \in H$, and set $h_0 = b^{-1}a \in H$. Then
  $$bh_0 = b(b^{-1}a) = (bb^{-1})a = ea = a.$$
  Since $H$ is closed under inverses, $h_0^{-1} \in H$, and
  $$ah_0^{-1} = (bh_0)h_0^{-1} = b(h_0h_0^{-1}) = be = b.$$
  We now show both inclusions:
  - To prove $aH \subseteq bH$, let $x \in aH$. Then $x = ah$ for some $h \in H$. Hence $x = (bh_0)h = b(h_0h)$. By closure of $H$, $h_0h \in H$, so $x \in bH$.
  - To prove $bH \subseteq aH$, let $y \in bH$. Then $y = bh$ for some $h \in H$. Hence $y = (ah_0^{-1})h = a(h_0^{-1}h)$. By closure of $H$, $h_0^{-1}h \in H$, so $y \in aH$.

  Combining both inclusions yields $aH = bH$. $\square$

**Claim 3 (Pairwise disjointness).** *For all $a, b \in G$, either $aH \cap bH = \emptyset$ or $aH = bH$. Consequently, any two distinct elements $C_1, C_2 \in \mathcal{L}$ satisfy $C_1 \cap C_2 = \emptyset$.*

*Proof.* Suppose $aH \cap bH \neq \emptyset$, and choose $x \in aH \cap bH$. Then $x \in aH$ and $x \in bH$. Applying Claim 2 ($(2) \implies (1)$) to each membership gives $xH = aH$ and $xH = bH$. By symmetry and transitivity of set equality, $aH = bH$. Thus if $C_1, C_2 \in \mathcal{L}$ satisfy $C_1 \neq C_2$, we must have $C_1 \cap C_2 = \emptyset$. $\square$

**Claim 4 (Equal cardinality of left cosets).** *For every $g \in G$, the set $gH$ is finite and $|gH| = |H|$.*

*Proof.* Fix $g \in G$, and define a function $L_g : H \to gH$ by
$$L_g(h) = gh \quad \text{for all } h \in H.$$
- *Well-defined:* For every $h \in H$, $gh \in gH$ by definition of $gH$.
- *Injective:* Suppose $h_1, h_2 \in H$ satisfy $L_g(h_1) = L_g(h_2)$, i.e., $gh_1 = gh_2$. Since $g^{-1} \in G$ and $h_1, h_2 \in H \subseteq G$, left-multiplying by $g^{-1}$ and using associativity, the inverse axiom, and the identity axiom yields
  $$h_1 = eh_1 = (g^{-1}g)h_1 = g^{-1}(gh_1) = g^{-1}(gh_2) = (g^{-1}g)h_2 = eh_2 = h_2.$$
- *Surjective:* Let $x \in gH$. By definition of $gH$, there exists $h \in H$ such that $x = gh = L_g(h)$.

Therefore $L_g : H \to gH$ is a bijection. Since $H$ is finite, $gH$ is finite and $|gH| = |H|$. $\square$

**Claim 5 (Counting and divisibility).** *The set $\mathcal{L}$ is finite and nonempty, and $|G| = |\mathcal{L}| \cdot |H|$. Therefore $|H|$ divides $|G|$.*

*Proof.* Since $G$ is a group, $e \in G$, so $eH \in \mathcal{L}$; hence $\mathcal{L} \neq \emptyset$. Because $G$ is finite, its power set $\mathcal{P}(G)$ is finite, and since $\mathcal{L} \subseteq \mathcal{P}(G)$, the set $\mathcal{L}$ is finite.

Set $k = |\mathcal{L}| \in \mathbb{Z}_{\ge 1}$, and enumerate the distinct elements of $\mathcal{L}$ without repetition as $C_1, C_2, \dots, C_k$. For each $i \in \{1, \dots, k\}$, since $C_i \in \mathcal{L}$, there exists $g_i \in G$ such that $C_i = g_iH$. Then:
- By Claim 1, $G = \bigcup_{i=1}^k C_i$.
- By Claim 3, $C_i \cap C_j = \emptyset$ for all $i \neq j$ in $\{1, \dots, k\}$.
- By Claim 4, each $C_i = g_iH$ is finite with $|C_i| = |H|$.

By finite additivity of cardinality over pairwise disjoint finite sets,
$$|G| = \left|\bigcup_{i=1}^k C_i\right| = \sum_{i=1}^k |C_i| = \sum_{i=1}^k |H| = k|H|.$$
Since $k \in \mathbb{Z}$ (with $k \ge 1$), $|H|$ divides $|G|$. $\square$

---

### Edge-Case and Rigor Verification

- **Empty $G$ or $H$:** Impossible, because the identity axiom requires $e \in G$ and the subgroup axiom requires $e \in H$, so $|G| \ge 1$ and $|H| \ge 1$.
- **Trivial group $G = \{e\}$:** Necessarily $H = \{e\}$, $\mathcal{L} = \{\{e\}\}$, $k = 1$, and $|G| = 1 = 1 \cdot 1$.
- **Trivial subgroup $H = \{e\}$:** For every $g \in G$, $gH = \{g\}$. By Claim 2, $g_1H = g_2H \iff g_2^{-1}g_1 = e \iff g_1 = g_2$. Thus $k = |G|$ and $|G| = |G| \cdot 1$.
- **Improper subgroup $H = G$:** For every $g \in G$, $e^{-1}g = g \in G = H$, so by Claim 2, $gG = eG = G$. Thus $\mathcal{L} = \{G\}$, $k = 1$, and $|G| = 1 \cdot |G|$.
- **Non-abelian groups:** Commutativity is never used. In Claim 2, $a = bh$ is solved by left-multiplying by $b^{-1}$, and $b = ah_0^{-1}$ is obtained by right-multiplying $a = bh_0$ by $h_0^{-1}$. In Claim 4, $gh_1 = gh_2$ is cancelled by left-multiplying by $g^{-1}$ (which lies in $G$; we do not assume $g^{-1} \in H$).
- **No overcounting of cosets:** Summing over the *set* $\mathcal{L}$ (rather than over all $g \in G$) ensures each distinct coset is counted exactly once.
- **No hidden division:** We establish $|G| = k|H|$ directly without dividing by $|H|$ or assuming the index formula.
- **No circularity:** Every claim relies strictly on the stated group/subgroup axioms and elementary finite-set cardinality properties.
- **Finiteness of $\mathcal{L}$ without choice:** Using $\mathcal{L} \subseteq \mathcal{P}(G)$ proves $\mathcal{L}$ is finite directly without choosing representatives from cosets (and enumerating the finite set $\mathcal{L}$ into $C_1, \dots, C_k$ gives $g_i$ for each $C_i$ by finite existential instantiation).

---

### Notes on `prompts/solveLagrange.md`

- The mathematical problem statement and required result are complete and unambiguous.
- Two minor metadata/formatting issues appear in the file:
  1. Under `#CRITIC AGENT`, the line ``completion_mode: critic_decides` `` contains a stray trailing backtick.
  2. The file lists six participant roles (`Problem Interpreter`, `Solution Explorer`, `Proof Developer`, `Edge-Case Reviewer`, `Proof Writer`, `Critic`) and cycle settings (`#INITIAL CYCLES: 1`, `maximum cycles: 4`), without pre-assigning which participant role this invocation occupies. The contribution above supplies the complete problem formulation, strategy, rigorous proof, and edge-case verification directly.

Moderator:
Cycle 1 has completed with a full proof of Lagrange's theorem, edge-case verification, and notes on the prompt file. Would you like to finish and switch to chat, or continue the collaboration (and if so, how many additional cycles would you like to run)?
