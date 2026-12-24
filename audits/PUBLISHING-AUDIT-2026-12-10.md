# SPX publishing audit — 10 December 2026

**Scope:** everything published under the SPX name between 23 November and
9 December 2026: the daily Morning Paper, the second daily "0DTE" email, the
one-off audit and welcome emails, the public repository and the dashboard.
**Method:** read the sent mail, the ledger files, the repository history and
the workflow runs. Nothing here relies on memory or on a prior summary.
**Not checked:** the news claims inside the second publisher's emails, the
10-page PDF audit of 3 December (its email summary was read, not the PDF),
and any real brokerage activity, which is private and out of scope.

Educational project. Nothing here is investment advice.

## Bottom line

Two different systems publish an SPX call from the same mailbox on the same
morning, with different strikes and different track records. That is the
main defect. The Morning Paper is the cleaner of the two, but it still leads
with a synthetic dollar figure that the owner's own 3 December audit said
should not be relied on. The repository's safety checks have not run since
August.

## Findings

Severity: **High** = fix before the next send. **Medium** = fix this month.
**Low** = tidy up.

### A. Second publisher (the "SPX 0DTE" email)

| # | Severity | Finding | Evidence |
|---|---|---|---|
| A1 | High | It still prints step-by-step order entry for two named brokerages, a "Trade Plan" heading and an entry time in the subject line. The May audit memo (F-01) said to remove all three. | Sends of 24, 25, 27 Nov and 3 Dec |
| A2 | High | It contradicts the Morning Paper on the same morning. 3 Dec: BEARISH -1.05 with a 7415/7460 bear call, against the Paper's LEAN BEARISH -0.35 with 7440/7485. 25 Nov: 7195/7270 against 7195/7265. 27 Nov: 7130/7070 against 7180/7120. 24 Nov: a 7280/7345 bear call against a stand-down. | Subjects and bodies of both sends on each date |
| A3 | High | On 3 Dec SPX traded up to 7,421.78, above its 7415 short strike and its own stated stop. The Paper's 7440 strike was not touched. No result for the 7415 trade was recorded anywhere. | CNBC range in the ledger note for 3 Dec |
| A4 | Medium | It prints its own track record ("12 / 1 / 4, +21.0 points, 92%") on a different basis from the Paper's: wins booked at half the target credit, a different date window. Two records for one newsletter cannot both be right. | 3 Dec body |
| A5 | Medium | It reports that it could not reach its folder, so "the report, ledger row and dashboard weren't saved", and that it rebuilt yesterday's call from the sent email. It has no durable record of its own. | "System notes" in the 3 Dec body |
| A6 | Medium | Its bucket weights change every day on the strength of one prior day's outcome. Its own text says this is "not a statistical correlation". | "Composite & calibration" table, 3 Dec |
| A7 | Low | No send was found for 4, 7, 8 or 9 Dec. It has either been stopped or is failing silently; the mail does not say which. | Sent-mail search |

### B. Morning Paper

| # | Severity | Finding | Evidence |
|---|---|---|---|
| B1 | High | The headline is "+$28,000 to date". The 3 Dec audit concluded the headline "should not be relied on as published" and put a careful paper trader nearer $11,000 to $13,000 per lot. The Paper has not changed its headline since. | `dashboard/data/performance.json`; 3 Dec audit email |
| B2 | High | 27 of the 38 setups in the record have no stated credit; the record assumes 20% of the width for each. The headline is therefore mostly an assumption. | `ledger/published-setups.csv` |
| B3 | Medium | The check for the second publisher runs at 9:02 ET, before that publisher sends at about 9:25 ET. The 1, 2 and 3 Dec sends were missed and the run reports said nothing had been sent. | Send times in the mail headers |
| B4 | Medium | Bucket scores are judgement. There is no written rule that turns a futures move or a VIX change into a score, so two runs on the same data can differ. Two recent setups (3 and 7 Dec) cleared the -0.30 line by 0.05 or less. | Content files for 3 and 7 Dec |
| B5 | Medium | The News bucket (15% of the composite) has had no dated source on most days and is scored at or near zero. | Published bucket tables, 1 to 9 Dec |
| B6 | Medium | Recipients are added by the owner, not by opt-in, and the footer has no postal address. Every edition does carry an unsubscribe link and no removal request is outstanding. The May memo (F-02) asked for opt-in and a postal address. | Email footer; list history |
| B7 | Low | The verdict column uses nine different values for what should be four or five. | `ledger/accountability-v2.csv` |
| B8 | Low | Only 2 trades have ever been verified with a real fill (+$120). 32 of 71 ledger rows are marked partial. | `performance.json` summary |
| B9 | Low | The quote feed dropped three symbols on 9 Dec. The edition said so and marked the buckets as partly sourced, which is the right handling. | 9 Dec edition |

### C. Repository and dashboard

| # | Severity | Finding | Evidence |
|---|---|---|---|
| C1 | High | The default branch was last updated on 10 September. Every ledger entry since then sits on a feature branch that has never been merged. | `git log origin/main` |
| C2 | High | The integrity check and the dashboard sync only run on the default branch. The six most recent workflow runs, 19 to 21 August, all failed, and none has run since. The append-only rule for the ledger is not being enforced by anything. | Workflow run history |
| C3 | Medium | The public dashboard address named in the May memo returns "404 File not found", and this repository has no Pages site. Readers have no public place to check the record. | Fetched 10 Dec |
| C4 | Low | Two ledger files, `morning-signals.csv` and `paper-pnl.csv`, stop at 28 May. They look current but are dead. | Last rows of both files |

## How to repair, in order

1. **One publisher.** Switch the second publisher off, or reduce it to a
   private note to the owner with no recipients. Until then it must drop the
   order-entry steps, the brokerage names, the entry time and its own track
   record (A1, A2, A4).
2. **Change the Paper's headline.** Show three numbers side by side, as the
   3 Dec audit proposed: synthetic, rule-based, and verified. Lead with the
   verified one. State how many credits are assumed (B1, B2).
3. **Merge the branch and restart the checks.** Open a pull request from the
   feature branch to the default branch, fix whatever made the August runs
   fail, and make the integrity check a required status (C1, C2).
4. **Write the scoring rule down.** One table per bucket: input range to
   score. Then the composite is arithmetic, and anyone can recompute it (B4).
5. **Record real prices.** Take the spread quote at 9:45 ET each trade day
   and store it. The paper-account runner in `trading/` does this once it is
   connected (B2, B8).
6. **Move the second-publisher check** to after 9:30 ET, or run it the next
   morning against the prior day (B3).
7. **Decide the News bucket.** Either give it a dated source every day or
   remove it and re-weight (B5).
8. **List hygiene.** Add a postal address to the footer and keep a private
   record of who was added, when, and on whose request (B6).
9. **Tidy.** Normalise the verdict values going forward (old rows stay as
   they are; the ledger is append-only), archive the two dead ledger files,
   and either publish the dashboard or remove the dead link (B7, C3, C4).

Items 1, 2, 7 and 8 are the owner's decisions. Nothing in this audit changed
any published file, ledger row or schedule.
