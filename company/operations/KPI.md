# The numbers that run the pilot

2026-12-29, **written before any outside person has played.** Every target is a guess until a test ends. Count real people only: no bots, no AI characters, no founder or test accounts. Always show the counts.

**Two rounds.** The usability round (15 to 30 adults) finds bugs and confusing screens. **It cannot prove that people return.** The main test (100 or more adults) is the only one that decides anything about retention.

## 1. Company numbers

| # | Number | Formula | Target (guess) | Decision it drives |
|---|---|---|---|---|
| 1 | Settled on time | Market days settled correctly by 17:15 (14:15 on early closes) / market days | 19 of 20 | Below: fix operations before inviting anyone |
| 2 | Wrong settlements | Days that needed a correction, per round | 0 | One: stop invites until the cause is fixed. Two: stop the round. Three days that cannot be scored: refund paid leagues |
| 3 | First pick rate | People who saved a first pick / everyone who made an account | 70% | Below: fix the first screen, not the marketing |
| 4 | **Active on day 14** | People who picked for their own market day 13 or 14 / **everyone who made an account in the group**, including people who never picked or deleted their account | 30% of 100 or more | Below: stop or change the game. No spending |
| 5 | Next-season return | People who picked in the first five days of the season after the one they joined in / everyone who joined in that season | 25% | Reached: consider wider release. Below: do not |
| 6 | Paid leagues | Different customers whose **first invoice is paid** / buyer talks held | 3 of 20 | Reached: offer one partner pilot. None after 20: change the price or the buyer |
| 7 | League renewal | Customers who **paid for a second round** at full price / customers whose first round ended 30 or more days ago | 2 of the first 3 | None of 3: stop selling leagues |
| 8 | Partner pilot | Partners who signed **and** paid the setup fee and first month | 1 | Only offered after three leagues have paid and finished |
| 9 | Monthly profit | Cash received - refunds - card fees - all bills | Follows the workbook | Fewer than 3 paid leagues by the end of month 6: make the cuts in the workbook |
| 10 | Founder time | Minutes a week on running and support | Under 90 | Above for 2 weeks: automate the largest task or close signups |

Number 5 now matches what the report counts. It is stricter than before: people who dropped out stay in the bottom of the fraction.

**What "picked" means.** The person opened the game and saved a choice for that day. A day the player skipped is stored by the game as `made = -1`: the money just stays in the market. **It is not a visit and never counts**, not for day 14, not for a first pick, not for next season. A saved "No call" is a visit, as it was in the old game. We also want to see it apart, because it is the easiest thing to save.

**Main test also needs, unchanged:** 1.2 pool changes per player a week, and 5 players whose challenge somebody else played. Moving is now free, so 1.2 is easier to reach than when it was set. Passing it says people use the choices. It says nothing about fee income.

## 2. Who counts, and how they are tagged
Tag each person **before** sending a code. The tag never changes afterward.

| Group name (`--cohort`) | Who | Counts in |
|---|---|---|
| `team` | Founder, backup person, test accounts | Nothing |
| `usability` | First round | Usability only. Never moved to the main test |
| `main-new` | Did not know the founder | Main test |
| `main-knows` | Knows the founder | Main test, at most 1 in 5 |
| `guest` | Family who played the share page, or anyone who asked for a code after a tester's link | Reported apart. Not in the main test |

**"Knows the founder"** means a friend, relative, roommate, coworker, teammate, or anyone who has had a personal conversation with the founder before the pilot. Hearing the founder speak at a club meeting is not knowing. If in doubt, tag `main-knows`.

**Limit: at most 20% of main-test accounts know the founder.** Friends come back to be kind. The limit alone is not enough: if 20 of 100 are friends and all stay, only 10 of 80 others (13%) are needed to reach 30%. **So `main-new` must also reach 30% by itself.** The 20% is a judgement, fixed now.

**How each person was found.** Keep one private list outside this project folder: code, name, contact, group, where found (club, class, poster, other), state, date sent, agreed to messages yes or no. Delete it when the Privacy Notice says. No club or class may supply more than half of `main-new`.

## 3. Challenge links

| Word | Exact meaning |
|---|---|
| Sent | A signed-in tester finished a Blitz and pressed the challenge button. Each game counts once. We cannot see whether the link was really passed on |
| Opened | At least one **other** person started a game from that link. Looking at the page without starting is not recorded |
| Finished | At least one other person played that game to the last day |

One link counts once, however many people play it. **The gate of 5 players counts senders whose link was finished**, which is stricter than the report counts today. The report also cannot tell a stranger from the sender when nobody is signed in. Until that is fixed, say "played, possibly by the sender".

## 4. Pass, unclear, fail
Fixed now. Read the main result **once**, on the day in PILOT.md. Do not stop early because it looks good.

| | Pass | Unclear | Fail |
|---|---|---|---|
| Active on day 14, 100 or more people | 30% or more of everyone **and** of `main-new`, plus the two gates above | Under 30%, or one of those checks missed, but the likely range still includes 30% | The whole likely range is under 30%: 20 of 100 or fewer |
| What to do | Go to the next step | **Not a pass.** No raise, no paid growth. Change one thing and test 100 new people, once | Stop or rebuild the game |
| Paid leagues, 20 talks | 3 or more paid | 1 or 2 paid | None |
| League renewal, first 3 | 2 or 3 | 1 | None |
| Partner pilot | Paid, and still paying after 3 months | Paid, not yet 3 months | No payment after 5 serious talks |
| Under 100 people in the main test | Never | Always: "no retention result" | Never |

**Small numbers mislead.** Likely true ranges (95%):

| Result | Likely true rate |
|---|---|
| 8 of 30 | 14% to 44% |
| 20 of 100 | 13% to 29% |
| 30 of 100 | 22% to 40% |
| 40 of 100 | 31% to 50% |
| 24 of 80 | 21% to 41% |
| 3 of 20 | 5% to 36% |
| 2 of 3 | 21% to 94% |

So 30 of 100 passes our gate, but only 40 of 100 supports the sentence "more than 30% stay". Two of three renewals is a reason to continue, not proof.

**Comparing the two pick screens.** Winner is decided by active on day 14. With about 50 people in each half, only a very large gap can be seen. If the ranges overlap, say "no difference found" and keep the simpler screen.

## 5. Where each number comes from
Checked on 2026-12-29 by reading `app/report.py` and running it on a temporary game.

| Number | Produced today? |
|---|---|
| 1, 2 | Partly. The report lists each late day and each correction as a "Failure" line. Count them by hand |
| 3, 4, 5 | Yes, one group at a time: `game report --cohort main-new` |
| Main test over two groups | **No.** Run both reports and add the counts. Pool changes a week cannot be added: use the `main-new` figure |
| The report's GATE line | Do not use it for a split group. It says "Usability round" for any group under 100 |
| People who know the founder | Yes, from accounts in the two groups |
| Links sent | Yes: "Challenge links copied" |
| Links opened, finished | **No.** The report counts started games, including unfinished ones and possibly the sender's own |
| Saved "No call" apart from real calls | Partly: overall in "Where the days went", not for day 14 |
| Players ahead of the market at season end | **No.** The report still compares with $10,000 |
| 6, 7, 8 | [sales_log.xlsx](sales_log.xlsx). Write a second round as type `League renewal`, or it is counted as a new customer |
| 9, 10 | Bank account and your notebook |

The missing ones are written as requests in `office/SHARED.md`.
