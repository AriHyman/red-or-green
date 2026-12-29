# Red or Green: how the pools and the model work

For investors and their technical reviewers. 2026-12-29.

## Summary
Players guess the next US market day with pretend money. Since December 29, 2026 the whole balance always holds the market and a call is added on top. **The calls are game pieces, not investment products.** We do not claim that they beat the market.

This paper has two parts: the new game, then the frozen pools the earlier game used. The frozen pools are still the subject of a clean forward test (rules in 07_test_protocol).

## The new game: the market is home
| Choice | What it does to the balance |
|---|---|
| No call | Holds the market, so the player matches it |
| Green | Adds the three strongest of the fast-moving US stock funds, paid with a loan |
| Red | Sells the market holding for the day. Past 100% of the balance it is a short sale |
| Big move | Adds one-day options that gain on a jump or a drop |

Moving between calls is free in the game. Borrowing above 1x costs 0.04% a day.

**We tested this design and it failed.** The pass marks were written before the run (`roles/REGISTERED.txt`, round 10). It missed them, above all for players who are right half the time. We use it in the free game as a product choice, because the free game has no moving costs. It is not a proven strategy.

Share of simulated players who finished ahead of the market, 2005 to 2026, half the balance behind each call:

| Player | Old game, 20 days / 1 year | New game, costs as tested | New game, our two fees removed | New game, no moving costs |
|---|---|---|---|---|
| Picks at random | 35% / 20% | 38% / 24% | 42% / 35% | 44% / 41% |
| Right on 50% of days | 36% / 17% | 36% / 15% | 44% / 30% | 50% / 48% |
| Right on 55% of days | 45% / 44% | 48% / 48% | 55% / 68% | 62% / 82% |

- "Costs as tested" means 0.08% on each move, dealing costs, and 0.50% a year.
- **The last column is the free game. It does not apply to real money**, because a real account would pay dealing costs.
- A player who is right half the time finishes level with the market at best.
- The 55% row is an example. Nobody has shown they can be right that often.
- We ran the last column a second time from the same code and got 45% / 40%, 49% / 47% and 61% / 83%. Read these figures as good to about two points.

With the tested costs, a typical random player turned $1,000 into $1,079 in a year and 28% ended lower than they began. Making no calls gave $1,147 and 17%. The worst day for a Green call with half the balance was March 16, 2020: a loss of 17.9%, of which 10.9% was the market itself.

## The frozen pools, after strict costs
The earlier game put the balance in one of these pools. The new game uses the same Green list, a plain market sale for Red, and smaller options for Big move.

Strict costs are wider trading spreads, borrowing, no interest on short sales, a full day between signal and trade, and a yearly fee of 0.50%.

| Pool | Wins when | What it holds | Average right day | Average wrong day | Worst day | A year, if held every day |
|---|---|---|---|---|---|---|
| Green | Market rises | The three strongest of the fast-moving US stock funds | +1.0% | -1.1% | -14.0% (Mar 16, 2020) | +8.8% |
| Red | Market falls | 1.5x short position in the market and its weakest funds | +1.5% | -1.4% | -18.4% (Mar 24, 2020) | -27.0% |
| Big move | Big move either way | One-day options, 2.5x notional | +1.4% | -0.6% | -10.0% | -38.7% |
| Market | Market rises | The whole US market | +0.7% | -0.8% | -10.9% | +10.6% |

Big move was called Volatile in earlier versions and in the research files. Green, Red and Market cover 2005 to 2026. Big move covers April 25, 2023 onward. The game itself charges lighter costs, so the app shows smaller yearly losses for Red (22%) and Big move (31%).

**What this means.** Red and Big move are only for single days, and the app labels them that way. Green fell 73% at its deepest and lost money over 24% of one-year holds. It earned less than the market over the full period.

## Which years are a clean test?
**None of the past years.** Every past year was seen while the rules were being chosen, so the table flatters the pools.
- **Would we have picked the same rules at the time?** For Red, yes: choosing again each year from past data only always gives the same rule. For Green, no: it would mostly have picked a plain 1.5x market position. The current Green rule benefits from hindsight.
- **The clean test began on December 29, 2026.** The rules are frozen with a digital fingerprint. The holdings are written down before each session, and recording stops if a rule file changes. The log is still empty. We judge it once, after 250 sessions, by rules published before any result: see 07_test_protocol.

## What a typical player of the earlier game ended with
$1,000 played for a year at 1x, all of it in the pools, in tests on past days after costs.

| Player | Typical result | Ended lower |
|---|---|---|
| Picks at random | $874 | 70% |
| Right on 53% of days | $968 | 54% |
| Right on 55% of days | $1,077 | 40% |
| Holds the market | $1,147 | 16% |

**The 53% and 55% rows are examples, not claims.** They show what skill would be worth. We have no evidence that players can call the market that often, and holding the market did better even at 55%. The company's case rests on clubs and partners paying for a daily game, not on returns.

## What a player pays in pretend money
- New game: moving is free. Borrowing above 1x costs 0.04% a day, up to 3x. A call can never cost more than the money behind it.
- Seasons that began under the earlier rule keep it: 0.05% of money moved into a pool, and the same borrowing charge.

## How we avoid cheating by accident
- **Picks lock at 15:45 New York time on the session before the previous close.** Pools earn close to close, so a later lock would let players see part of the move.
- The odds shown use only data available before the lock.
- A player with no call simply holds the market. Skipped days are never counted as activity.
- We scrambled all prices after three test dates. No earlier return or odds changed.
- Three pools were rebuilt separately from the written rules and matched.

## What a skeptic should know
1. **Big move uses modelled option prices.** The real one-day volatility index in our data starts in April 2023. For earlier days the practice game scales a formula by 0.82, a number measured on later data. We leave those years out of the table above.
2. **Closing prices are assumed.** Real orders would fill at worse prices, above all in options and on crash days. **No fill test has been done.** The plan is in `operations/execution_test_plan.md`.
3. **Calm days pay less.** When a big move is under 10% likely, a right Green day paid about 0.5%.
4. **Long play at high leverage usually loses.** Randomly changing pools every day at 3x cut the balance in half within a year in 68% of runs, and in 5% at 1x.
6. **Prices are from Yahoo**, for private testing. A licensed feed must replace them before anyone outside is invited. The game needs 29 funds, the bill rate, VIX and the one-day VIX. The two volatility indexes need their own licence from Cboe, and nobody has quoted it.

## How sure are the odds?
Over 22 years, the shown chance of a green day was 0.4 points too high on average, and of a big move 0.7 points too high. Both are within random error. The most extreme big-move forecasts are too extreme: days shown at 60% or more averaged 75%, and it happened 69% of the time.

## Before any real money
None of this supports a real-money launch. That would need a licensed partner, written legal advice, a passed execution test (30 days of quotes, then 30 days of very small orders), a size limit for Big move based on those fills, and a 2x leverage cap. At 3x the worst Red day would have taken 55% of a stake.
