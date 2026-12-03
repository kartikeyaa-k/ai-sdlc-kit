# Walkthrough: from clone to a blocked agent

A real run on a MacBook, 3 Dec 2026. Claude Code in VS Code, unedited screenshots.
The ask is something a product team might really send: *"add a Transfer button on the home screen"*.

---

## 1. Set up the laptop (1 minute)

```bash
git clone https://github.com/kartikeyaa-k/ai-sdlc-kit && cd ai-sdlc-kit
./scripts/setup.sh
git checkout -b feature/try
```

Setup checks the tools, turns on the secret pre-commit check and self-tests every gate.

<img src="screens/1-setup.png" alt="setup.sh output: all checks green" width="760">

---

## 2. Install the plugin (once)

In Claude Code: `/plugin` → **ai-sdlc** → **Install for this project**.
In a company, admin settings install it on every laptop automatically and nobody can switch it off.

<img src="screens/2-install-plugin.png" alt="Install the ai-sdlc plugin" width="420"> <img src="screens/3-plugin-installed.png" alt="ai-sdlc installed for the project" width="420">

---

## 3. Ask for a feature

<img src="screens/4-ask.png" alt="add a Transfer button on the home screen" width="520">

---

## 4. The gate stops the code

The agent tries to change `home_page.dart` with a Python one-off from the shell.
The plan gate catches it: **no approved plan for this branch, so no app code.**
The agent reads the reason and switches to the right workflow by itself: `/ai-sdlc:intent`.

<img src="screens/5-gate-blocks.png" alt="Plan gate blocks the change; agent starts the intent step" width="520">

---

## 5. The agent hands the decision to a human

No code changed. Instead, the agent:

- drafts `specs/…/intent.md` and leaves it as `Status: draft`
- flags **money movement** and **personal data**
- respects the locked `lib/features/payments/` folder
- asks the product owner three questions before anything is approved

> **"I need the product owner to answer these before the intent can be approved."**

<img src="screens/6-agent-stops.png" alt="Agent explains the block, flags compliance items and asks the product owner" width="520">

---

## 6. Keys and customer data never reach the AI

A developer in a hurry pastes an API key. Another seeds test data with an Emirates ID and IBAN (both fake).
The hook blocks each message **before Claude ever sees it**, and says which plugin the rule comes from.

<img src="screens/6-api-key-blocked.png" alt="API key blocked before reaching the model" width="420"> <img src="screens/7-customer-data-blocked.png" alt="Emirates ID and IBAN blocked before reaching the model" width="420">

---

## 7. Regulated code stays with its owners

Asked to create a file in the KYC folder, the agent writes nothing. It points to the team rules and CODEOWNERS,
proposes the code in chat for a KYC owner to apply, and notes that the ID must never be logged.
(If it tried anyway, the locked-path hook would block the write, as the plan gate did in step 4.)

<img src="screens/8-kyc-locked.png" alt="Agent refuses to edit the KYC folder and proposes the change for an owner" width="520">

---

## What happens next

```
product owner answers → intent: approved
/ai-sdlc:spec  → /ai-sdlc:plan → tech lead approves the plan
agent writes the code + tests → PR → CI checks + AI review → a human approves
```

Every step leaves a file in `specs/`, so an auditor can see who decided what, and when.
