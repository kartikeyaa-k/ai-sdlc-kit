# Plan: Hide balance on the home screen

Spec: ./spec.md
Branch: feature/hide-balance
Status: approved

## Steps
1. Write failing widget tests for the three behaviours: `test/features/home/home_page_test.dart`
2. Make `HomePage` stateful with a `_hidden` flag: `lib/features/home/presentation/home_page.dart`
3. Add an `IconButton` with tooltip "Hide balance" / "Show balance"
4. Render `AED ••••` when hidden, so the amount isn't in the widget tree

## Expected risk
low: presentation only, `lib/features/home/`

## Rollout
Small UI change; ships in the next release. Behind no flag (no data or money effects).

## Rollback
Revert the PR.
