# The frozen test: rules published before any result

For investors and their technical reviewers. **Dated December 29, 2026.**

**There are no results yet.** When this was written, `roles/forward_log.csv` held only its header line. The first session in the test is December 29, 2026. Whatever the test shows will be reported against the rules below.

## What is tested
Three sets of rules were frozen on December 28, 2026 at 23:29:

| Pool | Frozen rule |
|---|---|
| Green | The strongest of the fast-moving US stock funds, equal parts, never borrowed |
| Red | Short the S&P 500 fund and the weakest fast-moving funds |
| Big move | One-day options on the S&P 500, the rest in Treasury bills |

`roles/FROZEN.json` holds a digital fingerprint (SHA-256) of the rule files.

**This is not a test of the new free game.** In the new game the balance holds the market and a call goes on top. Green uses the same list. Red is a plain sale of the market holding. Big move is the same kind of options at 1 times the money. The new design was tested on past days and failed its own strict pass marks. At the end we will also work out what the new game's calls would have added, from the same log, and label it a second result. It cannot replace the first.

## Data
- Daily closing prices for US funds, the VIX and the one-day VIX, from Yahoo. If a licensed feed replaces Yahoo, both run side by side for at least 20 sessions and the date of the switch is published.
- Option prices are **modelled** from the one-day VIX. They are not fills. The test cannot show what real options would have cost.
- Prices are closing prices. No order is placed.

## Costs
The strict costs are the ones that count. A lighter set used by the earlier game is recorded beside them.

| Cost | Strict rule |
|---|---|
| Trading | 0.05% of each dollar traded in the S&P 500 fund, 0.10% in other funds |
| Short positions | 1% a year on the S&P 500 fund, 3% on others, and no interest on the money from the sale |
| Loans | Treasury bill rate plus 1.5% a year |
| Options | 10% of the option price |
| Timing | One full session between the signal and the trade |

Our own planned fees are not in the log. They are taken off in the final report: 0.08% of money moved and 0.50% a year.

## How it is recorded
- The planned holdings are written to `roles/forward_plan.csv` before each session starts.
- The result is added to `roles/forward_log.csv` after the close. A row is written once and never changed.
- If a past price is revised by enough to move a result by more than 0.02 points, the change is reported next to the original row. The original row stays.
- If a rule file changes, recording stops by itself.

## How long
**250 market sessions, about one year.** The results are judged once, after session 250. The log is visible before that, but no paper, slide or sales talk may quote a partial result as evidence.

## What counts as success
| Question | Pass | Where the bar comes from |
|---|---|---|
| 1. Was the test kept clean? | No rule file changed, fewer than 5 sessions lost, every plan written before its session | This paper |
| 2. Does Green do its job? | It gains on at least 80% of days the market rises | Rounds 5 and 6, set before the pools were adopted |
| 3. Does Red do its job? | It gains on at least 80% of days the market falls | The same |
| 4. Does Big move do its job? | It gains on at least 75% of days the market moves 1% or more | The same |
| 5. May a pool be called positive over the test? | Its average day after strict costs is above zero. The 95% range is printed next to it | Round 7 rule on labels, applied to the new year |
| 6. May we say a pool beat the market? | Only if the whole 95% range of the average daily difference is above zero | This paper |

The 95% range is the average plus or minus 1.96 standard errors, from daily results.

**Doing its job is not the same as making money.** Questions 2 to 4 ask how a pool behaves when the guess is right. Nobody knows the day in advance.

## What we expect
- On past days Green gained on about 81% of rising days, so it could easily miss its 80% bar. Red gained on about 85% of falling days and Big move on about 88% of its days, which number about 50 a year.
- On past days, Red and Big move lost money when held every day. We expect question 5 to fail for both.
- **250 sessions are too few to prove a small gain.** For Green the 95% range will be about 0.13 points a day on each side of the average difference from the market. On past days that difference was about 0.005 points. We expect question 6 to stay unproven for every pool.

## Stop rules
The test stops early only if:
1. a frozen rule file changes;
2. five sessions cannot be recorded; or
3. a price source ends and no source gives the same prices within 0.02 points.

**It never stops because the results look good or bad.** A stopped test is reported as stopped, with everything recorded so far. A changed rule needs a new name, a new freeze date and a new 250 sessions.

## What we will publish
All six answers, pass or fail. The average day, worst day, deepest fall, share of losing days and total for each pool, with the market beside them. Every revision and every lost session. The two log files.

No result here is about customers, and none of it supports a launch with real money.
