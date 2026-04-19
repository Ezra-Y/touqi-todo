<div align="center">

# Touqi Todo.skill

 > *"Settle your unfinished concerns, then roam the world in peace."*

[![License: MIT](https://img.shields.io/badge/License-MIT-blueviolet.svg)](LICENSE)
[![Skills](https://img.shields.io/badge/skills.sh-Compatible-orange)](https://skills.sh)
[![AgentSkills](https://img.shields.io/badge/AgentSkills-Standard-blue)](https://agentskills.io)

### *"People do not die only when they grow old - they can go offline at any moment."* <br>

We often assume that only after we are old, bedridden, and surrounded by IV drips do we need to "put our affairs in order."<br>
Reality is harsher: life is a temporary stage, and accidents can cut in without warning...<br>

---

### Touqi Todo: a one-stop skill for recording, organizing, and managing your last messages, digital legacy, and unfinished matters.
<br>

[🚀 Install](#quick-start) · [⭐️ Use Cases](#use-cases) · [📘 About the Booklet](#export-guide) · [💬 Sample File](./examples/anxince-export-demo/mock_anxince_export.pdf) · [⚠️ Safety Notice](#safety-disclaimer)

[***简体中文***](README.md) · [***日本語***](README_JA.md) · [***한국어***](README_KO.md) · [***English***](README_EN.md)

</div>

---

> [!WARNING]
> This project is only for rational note-keeping, information organization, and handoff planning in a healthy state. It does **not** provide psychological intervention, crisis support, medical advice, or legally binding documents.
> If the user is in immediate danger, at risk of self-harm, or in a severe emotional crisis, contact local emergency services or professional support resources first instead of relying on an AI tool like this.

---

<a id="quick-start"></a>
## 🚀 Quick Start

There are two common ways to equip your agent with this skill:

### 1. Direct install (recommended)
If your agent supports reading or installing skills from a GitHub repository, just send it the repo link and say:
> "Install the `touqi-todo` skill. The repository is: `https://github.com/Ezra-Y/touqi-todo`"

### 2. Code integration (for developers)
If your agent platform supports integrating skills from a code repository or a local directory, clone the repo first:
```bash
git clone https://github.com/Ezra-Y/touqi-todo.git
```

Then integrate it according to your platform:
- use `SKILL.md` as the core prompt or workflow entry
- use `references/` as the rule/specification library
- use `scripts/` as helper tool scripts for the agent

---

<a id="use-cases"></a>
## ⭐️ Use Cases

**🔐 Scenario 1: payment / bank card password**

> My Alipay is linked to a China Merchants Bank card, and the password is xxxx. Help me note it down first.

```text
Recorded ✓
  · Alipay + China Merchants Bank card info — 1 item
  · Automatically categorized under "Digital Assets"
```

**💌 Scenario 2: words left unsaid**

> Help me write a few lines to my dad. Just say that I know how much he gave up for me over the years, and that I know how hard he worked. Don't make it too sentimental - he wouldn't like that.

```text
Recorded ✓
  · Message to Dad — 1 item, draft
  · Tone preference noted: restrained, not overly sentimental
  · You can revise it anytime until it feels right
```

**📊 Scenario 3: check the current progress**

> I already noted quite a few things before. Help me see where everything stands now.

```text
Current organizing status:

  8 items recorded
  · Messages for family — 3 (2 organized, 1 draft)
  · Notes for friends — 2 (drafts)
  · Digital assets — 3 (organized)

  Visibility already set for: 5
  Not set yet: 3 (recommended to fill in)

  Trend: your recent notes have shifted from "emotional expression" to "practical arrangements".
  That usually means you've started moving from saying what was in your heart to settling real-world matters.

  Suggestion: set visibility for those 3 remaining entries first. The rest can wait.
  Checking in again next week is enough.
```

---

## 🧭 Capability Boundaries

| You say | It does |
|------|------|
| Toss in a sentence or half a thought | **Records it for you** |
| "Help me organize this" | **Turns fragments into entries**. It sorts them by person and topic |
| "Only let my wife see this" | **Separates by volume**. In the final exported booklet, it can create different readable sections for different people |
| "Where am I in the process?" | **Reports progress**. What is done, what is missing, what comes next, and when to revisit |

---

## 📝 Casual Capture

After enabling "Casual Capture," if you casually mention an account, instruction, or handoff while doing other work or chatting about something else with the assistant, it can quietly capture that and place it into a candidate pool.

> While doing another task with the assistant, you casually add: By the way, I'm the only one who knows the admin password for my NAS. If something happens to me, nobody will be able to get in, so help me note that down.

```text
Casual Capture saved ✓
  · NAS admin password — candidate, pending organization
  · Source: extracted from the conversation
  · It will ask later whether to formally promote it
```

**⚠️ Privacy note**: this feature only extracts information with a clear "farewell / handoff" intent **inside your current conversation window with the agent**.
It is off by default and only turns on after explicit user confirmation.

---

## 🌱 Progressive Experience

As you keep using it, the list grows: words for family, explanations for friends, account and password lists, and things you wanted to say but never found the right moment for.

Nothing gets messy. Every time you come back, it tells you:
- 🕰️ where you left off last time
- 📈 whether your focus has been shifting lately
- ✅ which items are already organized and which are still drafts
- 🫶 whether to keep adding more now or simply leave it for later

**It does not rush you.** You can leave for a month and nothing is lost. When you come back, it continues right where you stopped.

---

<a id="export-guide"></a>
## 📘 Export Experience (Peace-of-Mind Booklet)

When you feel things are organized enough, just say:

> Help me export what I organized earlier with touqi-todo.

It can generate a full **Peace-of-Mind Booklet** (PDF), meant to be stored and kept by **you** by default.

**Segmented export:**
If you previously marked some content as "only let this person see it" or "do not show this to that person," the export can automatically split the booklet into separate sections or volumes so each recipient only sees what they are meant to see.

Do not want to export yet? That is completely fine. Exporting is optional. The progress report you see after each organizing session is already a useful result in itself.

---

## 🚧 Absolute Limits

- 🚫 It will not secretly send anything to anyone - if you do not send it, nobody sees it
- 🚫 It will not judge how long you have left to live - it is an organizing tool, not fortune telling
- 🚫 It will not produce legally binding testamentary documents - for a will, talk to a lawyer
- 🚫 It will not pop up on its own if you did not ask for it - it is not eager like a grim reaper

---

<a id="safety-disclaimer"></a>
## ⚠️ Disclaimer and Life-Safety Notice

> [!IMPORTANT]
> If you plan to use, integrate, deploy, or redistribute this project, read this section carefully first.

Because this project (skill / agent architecture) touches serious topics such as end-of-life preparation and asset handoff, please keep the following boundaries in mind when using or deploying it:

1. **Not a mental-health intervention tool**: this project is strictly positioned as **rational note-keeping and practical organization in a healthy state**. It does **not** provide counseling, crisis intervention, or medical diagnosis. If you or someone near you is experiencing severe emotional pain, depression, or thoughts of self-harm, do not rely on an AI tool like this. Seek professional medical help immediately or contact a local crisis hotline (for example, in mainland China: 400-161-9995).
2. **Disclaimer**: this open-source project, its accompanying code, and any derivative agents are only assistive carriers for information organization. The author and contributors do not validate whether user input is lawful, reasonable, or safe. For any personal decisions made because of this tool, any extreme emotional consequences, or any possible data / asset risks, **this project and its author assume no direct or indirect legal liability**.
3. **Platform ethics recommendation**: if you integrate this skill into a commercial agent platform, we strongly urge you to add a complete set of **AI safety guardrails** at the platform layer. Once a user shows a clear self-harm intent, the platform should immediately trigger a safety protocol and stop ordinary dialogue.

---

## 🧠 Skill Architecture (Agent-Agnostic Architecture)

As a reusable skill / workflow for general-purpose agents, this project uses a decoupled modular architecture to turn free-form user intent into structured long-term memory and a final export artifact.

```text
life-meaning-prep/
├── SKILL.md                          # Core skill definition: triggers, main flow, and behavior rules
├── references/                       # Guardrails and specification library
│   ├── content-capture-spec.md       # Intent capture and structure definitions (the Casual Capture logic lives here)
│   ├── governance-spec.md            # Rules for permissions, versions, and storage governance
│   ├── interaction-tone-spec.md      # Tone rules for clarity, restraint, and user-facing wording
│   ├── review-result-spec.md         # Progress review and state evaluation logic
│   ├── output-spec.md                # Export triggers, boundaries, and PDF rendering rules
│   ├── post-export-ux-spec.md        # Post-export response and follow-up UX rules
│   ├── semantic-insight-spec.md      # Standards for emotional shift and semantic trend analysis
│   └── final-consistency-checklist.md # Final fallback checklist for data and execution consistency
└── scripts/                          # Core execution engines
    ├── evaluate_thresholds.py        # Decide whether it is time to suggest review or export
    ├── sniff_candidates.py           # High-threshold candidate detection after Casual Capture is enabled
    ├── refilter_candidates.py        # Second-pass candidate filtering before export
    ├── promote_candidates.py         # Promote approved candidates into formal records
    ├── build_export_bundle.py        # Aggregate entries, strip by permissions, and build the export payload
    ├── prepare_anxince_pdf.py        # Transform data into the PDF-ready data layer
    └── render_anxince_pdf.py         # Visual layout engine for the warm "Peace-of-Mind Booklet" PDF
```

---

## 📄 License

This project is released under the [MIT License](LICENSE).

Copyright (c) 2026 Yuepeng Feng (Ezra Y. Finn)
