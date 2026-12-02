---
name: write-tests
description: Write Flutter unit and widget tests for changed files that lack coverage. Use when asked to add tests or when /pr-review flags missing tests.
---

# Write tests

1. List changed Dart files: `git diff --name-only origin/main...HEAD -- lib/`.
2. For each, find the mirrored file under `test/`. Missing or stale → write tests.
3. Test behaviour, not implementation:
   - domain/data: unit tests with fakes, cover success, failure, and edge cases
   - presentation: widget tests for states (loading, error, data, empty)
4. No real network, clock or storage. Inject fakes.
5. Run `flutter test <file>` until green. Never weaken an assertion to pass.
