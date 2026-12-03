# Spec: Hide balance on the home screen

Intent: ./intent.md
Status: approved

## Behaviour
### Balance is visible by default
- Given the home screen opens
- When nothing has been tapped
- Then the balance shows as `AED 12345.50`

### Hide the balance
- Given the balance is visible
- When the user taps the eye button
- Then the balance shows as `AED ••••` and the button reads "Show balance"

### Show it again
- Given the balance is hidden
- When the user taps the eye button
- Then the full balance shows again

## Edge cases & failures
- Tapping repeatedly only toggles; no other state changes.
- Screen readers announce "Show balance" / "Hide balance", never the hidden amount.

## Contracts
- No API changes. UI state only.

## Data & privacy
- The hidden amount is not rendered anywhere in the widget tree (not just covered).
- Nothing is logged.

## Open questions
- None.
