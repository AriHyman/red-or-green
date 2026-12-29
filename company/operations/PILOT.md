# Run the pilot: the one page to follow

For the founder. 2026-12-29. **No outside person has been invited yet.** Pretend money only. All times are New York time.
Who does it: **F** founder, **A** attorney, **C** Claude, **T** tester.
Other files: numbers in [KPI.md](KPI.md), messages in [RECRUITING.md](RECRUITING.md), replies in [SUPPORT.md](SUPPORT.md), leagues in [LEAGUE_PACK.md](LEAGUE_PACK.md), money in [BUDGET.md](BUDGET.md), leaks and attacks in SECURITY.md.

## 1. Gates, in order
Nobody outside gets an invite until all four are ticked. **An email or a signed page counts. A phone call does not.** Friends are outsiders too.

| # | Gate | Who | Finished when |
|---|---|---|---|
| 1 | Terms, Privacy Notice and Beta Notice approved | A | Attorney says yes in writing, for the usability round **and** the main test. Brackets are filled in |
| 2 | Ownership answer | A, then F | The attorney, or any university or employer involved, has answered in writing |
| 3 | Right to show and store prices | F asks, A checks | Signed licence, or the attorney's written yes to another source |
| 4 | Five clean settlements in a row | C sets up, F runs | Five market days on the hosted game, founder and test accounts only. On time, no correction, every balance matches |

Do not stop working on gate 4 while 1 to 3 wait. A late day or a correction starts the five again.

**Also needed before the first invite**
- [ ] C: `deploy/server.env` contains `RG_GAME=home` (added 2026-12-29). Check it before every new season, because the rule is fixed when the season starts
- [ ] A, F: [UNIVERSITY, if any] has said whether a test with people, some of them students, needs its research review
- [ ] A: may a friend who opens a challenge link play without an invite code? Today anyone with the web address can play Blitz without ticking the 18+ box
- [ ] F: the checklist in `deploy/README.md` is done, including one restored backup
- [ ] F: a backup person has agreed (section 7)

## 2. Commands
Open Git Bash. Paste these two lines each time, with your server address:

```
cd /c/dev/red-or-green
game() { ssh redgreen@SERVER "/srv/redgreen/deploy/run.sh app/manage.py $*"; }
```

| You type | What happens |
|---|---|
| `game status` | Which day settles next, which day is open |
| `game reconcile` | Works out every balance again |
| `game report --cohort main-new` | Numbers for one group |
| `game invite 10 --cohort usability` | Prints ten one-use codes |
| `game pause` and `game resume` | Stops and allows new picks |
| `game notice "'Your text.'"` | Shows a message. Keep both kinds of quote marks, use no apostrophes, at most 300 characters |
| `game notice` | Removes the message |

**Start a fresh season for each round**, so nobody inherits test results. Do it before 15:45 on a market day. Your own accounts must be made again.

```
ssh root@SERVER "sudo -u redgreen /srv/redgreen/deploy/run.sh app/manage.py backup /srv/redgreen/state/backups/live-DATE-before.db"
ssh root@SERVER "systemctl stop redgreen && mv /srv/redgreen/state/live.db /srv/redgreen/state/backups/live-DATE-old.db"
ssh root@SERVER "sudo -u redgreen /srv/redgreen/deploy/run.sh app/manage.py init --mode live && systemctl start redgreen"
game status
```

Replace DATE with today, such as 20270201. Files named like this are removed after 35 days, as the privacy notice says, so save the reports first. The first command refuses to overwrite. The `game` commands were tried on a temporary game on Windows. **The server commands have not been run on a real server.** Try them during gate 4.

## 3. Daily routine, 10 minutes, on market days
**Keep the computer on, awake and online from 16:20 to 17:15, with `python play.py live` open.** On a 13:00 close, subtract three hours.

| Time | Do | Good answer |
|---|---|---|
| 09:00, 2 min | `game status`. Open the site on your phone | Open day is one above the next day to settle |
| 17:15, 1 min | `cat app/state/ALARM.txt` | "No such file" |
| 17:16, 1 min | `game status` | Open day is **one** above the next day to settle. **Two above means today is not settled** |
| 17:17, 1 min | `game reconcile` | "every balance matches a full recalculation" |
| 17:18, 2 min | Compare the market's move in the game with a second site | Within 0.05 points |
| 17:20, 3 min | Answer messages from [SUPPORT.md](SUPPORT.md). Write one line in your notebook: day, settled time, problems | |

No ALARM file is not enough. If the computer was asleep, there is no alarm. Check the day number.
The outside monitor on `/health` warns only when the site is down or more than two days are late.

**Friday, 20 more minutes:** send the survey, hold interviews, look at bills, count your minutes.

## 4. Usability round: 15 to 30 adults
It finds bugs and confusing screens. **It cannot show that people return.**
A pick made today is for the **next** market day. So the first result arrives on day 2, and a 20-day season is finished on day 21.

| Market day | Who | Do |
|---|---|---|
| 5 to 1 before | F | Make 30 codes with `--cohort usability`. Send invites. No code goes out before the signed consent sheet is back. Watch 5 people play the first screen, in person or on a call. Do not help them |
| 1, a Monday | F, T | Fresh season. Send codes in the morning. Testers join and save a first pick before 15:45 |
| 2 | F | Remind once, only people who agreed to be messaged and have not joined |
| 3 | F | First results are visible. Ask three testers to explain their result to you |
| 5 | F, T | Survey 1. C lists the three most common problems |
| 6 to 9 | C | Fix faults that block play or show something wrong. No new features |
| 10 | F, T | Survey 2. Five interviews, two with people who stopped |
| 15 | F, T | Survey 3 |
| 21 | F, T | Last season day is settled. Survey 4. Tell testers what happens next |
| 22 to 26 | C, F | Fix, run all tests, decide go or no-go |

**Go on to the main test when:** no wrong settlement in the last 10 days; 19 of 20 on time; at least 4 of 5 people you watched can say what "no call" does and that the money is pretend; no open fault that blocks play.

## 5. Main test: 100 or more adults
**Hand out about 200 codes to get 100 accounts.** That is a guess. Everyone who joins counts, also people who never play.

| When | Who | Do |
|---|---|---|
| Two weeks before | F | Recruit through at least three clubs or classes. Tag everyone as in KPI.md **before** sending a code |
| | F | `game invite 160 --cohort main-new --compare` and `game invite 20 --cohort main-knows --compare` |
| Day 1 | F | Fresh season. Send codes |
| Days 1 to 5 | F, T | Joining window. On day 5 stop handing out codes |
| Days 5, 10, 15 | F, T | Weekly survey. Look at faults, **not at retention** |
| Day 20, after settling | F | Run both reports once and save them: that is the result. First check that "Active on day 14: a of **n**" shows every account in n. If not, wait a day |
| Day 21 | F | Season is finished. Thank testers |
| Day 26, after settling | F | Next-season return can be read |

Change nothing in the game between day 1 and the result, except faults that block play or give wrong results. Write each change down. If fewer than 100 joined by day 5, keep the window open to day 10 and read the result on day 25. Still under 100: there is no retention result. Say so.

## 6. When something breaks
| What you see | Do now | Then |
|---|---|---|
| Not settled at 17:15 | Look at the `play.py` window. Run `python deploy/send_prices.py redgreen@SERVER` | Not settled at 20:00: post the "late" notice |
| Site is down | `ssh root@SERVER "systemctl restart redgreen; journalctl -u redgreen -n 50"` | Tell testers by message if it lasts an hour |
| BALANCES DO NOT MATCH | Picks are already paused. Touch nothing. Ask C to find the cause on a copy | Resume only after `game reconcile` is clean |
| "refused: past dates changed" | Do not force it | C compares the two price files |
| A wrong price was settled | `game pause`. Get the right price file onto the server | `game correct --day N`. It posts its own notice. Then `game reconcile`, `game resume` |
| The market closed by surprise | `game closed YYYYMMDD` before the next settlement | Post the notice |
| One day has no usable prices | `game void --day N` | Balances stay in the market that day |
| A tester forgot a password | Check it is really them, then `game player NAME --reset` | Send the new one privately |
| Player data may have leaked | `ssh root@SERVER "systemctl stop redgreen"`. Follow SECURITY.md | Call the attorney the same day |

## 7. When to stop
**Stop at once (`game pause`, notice, then call the attorney if it is about law or safety):**
- Someone under 18, or in Washington State, is playing. Suspend that account first
- Someone put real money at risk because of the game
- More than 1 in 5 testers think real money is involved, or that the game teaches them to beat the market
- The attorney, the university or the data company says stop
- A data leak, or two wrong settlements in one round

**Stop the round:** two market days in a row that nobody checked. **Stop the project's spending:** the main test misses its gate, or a bill goes over the cap in BUDGET.md.

**A pause never rescues a bad result.** People still count if picks were stopped for one of their days 13 and 14. If picks were stopped for both days for more than 1 in 10 people, the test has no result and is run again with new people.

**When you are away**
| How long | Plan |
|---|---|
| One evening | Leave the computer on with `play.py live` open. Do the check on your phone or late |
| 2 to 5 market days | The backup person does section 3 on a computer that is on. They can pause and post notices, and never correct a price |
| Longer, or exams | Do not start a round that overlaps. Pick 20 market days without exams or travel |

The backup person is one adult you trust, with their own server key. They can see player names, so ask the attorney whether they must sign something. Practise once during gate 4. **Claude cannot cover for you unless a session is open. It does not watch the server by itself.**
