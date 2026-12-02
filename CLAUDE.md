# Team rules for Claude (Flutter mobile app)

Every developer's Claude reads this file. Change it via PR only (risk: medium).

## Stack
- Flutter, Dart 3, feature-first folders: `lib/features/<feature>/{data,domain,presentation}`
- State: one approach per feature, follow what the feature already uses
- Tests: `test/` mirrors `lib/`. Run `flutter test` before saying a task is done

## Always
- Small PRs: one concern, ideally under 400 changed lines
- Write or update tests for every behaviour change
- Run `flutter analyze` and fix every warning you introduced
- Add the trailer `AI-Assisted: yes` to commits you helped write
- When unsure about a business rule, ask. Never guess money, limits or compliance logic

## Never
- Edit `lib/core/security/**`, `lib/features/{payments,auth,kyc}/**`, CI or CODEOWNERS (a hook blocks this; propose the change instead)
- Put API keys, tokens, private keys or customer data (Emirates ID, IBAN, card numbers) in chat, code or commands (hooks block this; use a vault and synthetic test data)
- Log or print PII, tokens, account numbers or card data
- Add a dependency without saying why in the PR description
- Disable a lint, test or check to make CI pass

## Review
- Use `/pr-review` on your own branch before opening a PR
- Use `/write-tests` when coverage for a changed file is missing
