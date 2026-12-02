# AI data policy (one page)

What the AI is allowed to see, where it is processed, and how that is enforced.

## Approved use

| Question | Rule | Enforced by |
|---|---|---|
| Which AI provider and models? | Only the company's Claude account and the models enabled by the admin. No personal accounts or other tools on company code. | Company SSO login; org policy pushed from the admin console (`org/managed-settings.json`) |
| Is our code stored or used for training? | Only under an enterprise agreement with zero data retention and no training on our data. | Contract (procurement / legal) |
| Where is it processed? | In the regions allowed by the data-residency assessment for the regulator. | Contract + provider configuration |
| Which repos may use AI? | Repos are opted in by the platform team. Repos holding production data or key material are excluded. | Plugin enabled per repo; org policy |

## Never sent to an AI model

| Data | Enforced by |
|---|---|
| Credentials: API keys, tokens, private keys, keystores, `.env` | Read access denied in settings; prompt and write hooks block them; pre-commit and CI scans |
| Customer data: Emirates ID, IBAN, card numbers | Prompt and write hooks block them; pre-commit and CI scans. Use synthetic test data. |
| Production data dumps or logs with personal data | Policy: never copied to developer machines; debug with masked data |

## If something slips through

1. Stop. Don't paste it again "to fix it".
2. Rotate the credential, or report the personal-data exposure to the security and privacy team the same day.
3. Add the pattern to `plugins/ai-sdlc/scripts/secrets_scan.py` so the hooks and CI catch it next time.

## Audit

- Every AI-assisted commit carries the `AI-Assisted: yes` trailer.
- Approvals, reviews and checks are recorded on the PR.
- The AI quality report shows AI vs human outcomes by risk level, on demand.
