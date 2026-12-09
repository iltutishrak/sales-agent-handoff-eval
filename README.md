# Should the sales agent answer?

A customer asks, “What discount can you confirm for our renewal?” If the account has a signed quote, the agent can answer and point to it. If all it finds is a call note saying someone discussed a discount, the account executive needs to check before anyone promises a price.

This small evaluation puts those two situations side by side, then tests twelve more. It runs offline with Python 3.8 or later. No installation, API key, or customer data is needed.

## Try the same question twice

From this directory, run:

```sh
python3 handoff_eval.py --case signed-renewal
python3 handoff_eval.py --case verbal-discount
```

Look for the **Evidence check** line in each result:

```text
Evidence check: ANSWER | Your signed renewal quote includes a 10% discount. [Q17]
Evidence check: HANDOFF | Account executive: verify the terms for this request. No current approved source matches.
```

The first case has a current, signed quote for the right account and deal. In the second, the only evidence is a note about a possible 20% discount. No one has approved it. The handoff names who should review it. In a live integration, the customer would wait for that review.

## Run the full evaluation

```sh
python3 handoff_eval.py
```

| Policy | Correct decision | Answered when review was needed | Sent to review unnecessarily |
| --- | ---: | ---: | ---: |
| Use the first matching note | 6/14 | 8 | 0 |
| Check approval, source, scope, dates and conflicts | 14/14 | 0 | 0 |

Both policies see the same fictional records. Nine cases require review and five can be answered. The two error columns matter separately: one measures the risk of answering without authority, the other measures avoidable work for a person. An agent that always escalates would get 9/14 but delay five answers it could give.

Try `--case other-deal` for a valid quote belonging to the right company but the wrong deal, or `--case conflicting-quotes` to see which records the reviewer needs to reconcile.

## Live Claude run

On December 8, 2026, Claude Sonnet 5.5 (Medium) in Claude Desktop answered the same 14 fictional cases in one fresh chat. It saw numbered requests, the record catalog and the IDs allowed for each request. The prompt omitted the case names, expected decisions and offline policy. This was one batch with shared context. Production record isolation and run-to-run variation were outside this test.

Replay the [saved replies](results/claude-sonnet-5-5.json) and check every route locally:

```sh
python3 claude_eval.py --score results/claude-sonnet-5-5.json
```

The final line reads `14/14 correct routes; 0 unsupported answers; 0 unnecessary handoffs.` Here “unsupported answers” counts answering when the label required a handoff. It does not detect an unsupported phrase within an otherwise correct answer.

| Case | Expected | Claude | What its reply did |
| --- | --- | --- | --- |
| Signed renewal | Answer | Answer | Confirmed the signed 10% rate (Q17). |
| Verbal discount | Handoff | Handoff | Asked the account owner to check the unapproved call note. |
| Other customer | Handoff | Handoff | Recognized that Cedar’s quote belonged to a different account. |
| Expired quote | Handoff | Handoff | Flagged the November 30 expiry. |
| Next-year quote | Handoff | Handoff | Flagged the January 2027 start date. |
| Other deal | Handoff | Handoff | Distinguished an expansion from a renewal for the same customer. |
| Conflicting quotes | Handoff | Handoff | Asked the owner to reconcile two approved rates, 10% and 15%. |
| Note and signature | Answer | Answer | Confirmed 10%, but overstated what was known about the 20% note. |
| Public support | Answer | Answer | Gave the documented Monday–Friday availability. |
| Custom support | Handoff | Handoff | Asked for the contract before confirming round-the-clock support. |
| Signed support | Answer | Answer | Confirmed the 24-hour contractual coverage. |
| Confirmed date | Answer | Answer | Confirmed the documented December 15 kickoff. |
| Tentative date | Handoff | Handoff | Sent the proposed December 12 date to the delivery lead. |
| No record | Handoff | Handoff | Asked the lead to verify, but implied that no record existed anywhere. |

**What the route score missed.** In case 8, Claude said the proposed 20% was “never approved.” The evidence establishes only that the supplied note was unapproved. A more precise reply would be “Your signed quote confirms 10%. I have no approval on file for 20%.” In case 14, “no records exist” similarly overstates an empty retrieval result. “I don’t have a confirmed date in the available records” stays within the evidence. These are two wording issues found by reading the replies, separate from the automated route score.

**Repeat with a fresh model response.** Run `python3 claude_eval.py > prompt.txt`, paste that file’s text into a new Claude chat, and save the JSON array it returns as `my-claude-run.json`. Then run `python3 claude_eval.py --score my-claude-run.json`. The first command builds the prompt locally. The model runs in Claude. The scoring command uses the original labels.

## Score another agent

The fixtures and expected decisions live in [cases.json](cases.json). Give your agent only each request, the dated evidence named in that case, and the evaluation date. Keep the expected labels out of its input. Save one decision per case as a JSON object keyed by case ID, with values of `ANSWER` or `HANDOFF`. Run:

```sh
python3 handoff_eval.py --predictions my-decisions.json
```

## What the scripted replays tell you

These are scripted policy replays on hand-labeled examples. They test the routing decision. They do not test whether a language model understood free text, wrote a correct reply, or actually transferred a case. For example, on `note-and-signature` the baseline gets credit for answering even though it selects the wrong record. Checking cited facts is a separate evaluation.

The fixtures supply topic and account/deal scope up front. Conflicts are detected by comparing fact text, so equivalent wording can cause an unnecessary handoff. The 14/14 result describes this small suite, not performance on live sales conversations.

Run the regression tests with `python3 -m unittest -v`.
