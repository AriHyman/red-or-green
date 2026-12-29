# Red or Green: what to copy, what to refuse, what to build first

2026-12-28. Labels: **[E]** evidence, **[S]** self-reported by the company or creator, **[O]** my opinion. We have no player data yet.

## Short answer

Copy the clear bet slip, the shared daily puzzle and an honest result screen. Refuse tricks that confuse or rush people.

Four problems on today's page, measured at 390 x 844:
1. The lock button starts 834px down, so it sits at the bottom edge.
2. The stake starts at 100% of the balance.
3. "Each dot is a player" describes simulated players. The FTC calls false activity claims a [dark pattern](https://www.ftc.gov/system/files/ftc_gov/pdf/P214800%20Dark%20Patterns%20Report%209.14.2022%20-%20FINAL.pdf). Say "Each dot is a simulated player".
4. "You keep everything you make" is wrong. Green and red pay trading costs, and leverage pays borrowing costs.

## 1. Software

- **First minute.** Duolingo moved sign-up a few steps later and saw [about 20% more daily users](https://review.firstround.com/the-tenets-of-a-b-testing-from-duolingos-master-growth-hacker) [S]. Keep our game free of accounts.
- **Streaks.** Letting one lesson keep a streak, instead of a full daily goal, raised [day-14 retention 3.3%](https://blog.duolingo.com/improving-the-streak) [S, A/B test]. Reward showing up, never bet size.
- **Leagues.** Duolingo's former product chief reports [17% more learning time](https://lennysnewsletter.com/p/how-duolingo-reignited-user-growth). A moves counter borrowed from another game did nothing [S].
- **Notifications.** Duolingo's rule was to "protect the channel": more messages needed strong justification [S].
- **Wordle.** Wardle wanted ["three minutes of your time a day"](https://www.gamedeveloper.com/marketing/josh-wardle-reflects-on-the-the-unconventional-road-to-wordle-s-success), one shared word and a website, not an app [S].
- **Robinhood.** It paid [$7.5 million](https://velaw.com/insights/game-over-robinhood-pays-7-5-million-to-resolve-gamification-securities-violations) to settle a Massachusetts case that cited confetti and scratch-off offers.
- **Release habits.** Linear recommends a [weekly or biweekly public changelog](https://linear.app/blog/startups-write-changelogs) [S]. Stripe engineers write [friction logs](https://newsletter.pragmaticengineer.com/p/stripe-part-2) as a new user (secondhand).
- **Experiments.** Duolingo's former growth lead suggests about [100,000 daily users](https://review.firstround.com/the-tenets-of-a-b-testing-from-duolingos-master-growth-hacker) before A/B testing [S]. Until then, watch five people play [O].

## 2. Games

- **Feedback.** In an experiment with [1,699 people](https://spiral.imperial.ac.uk/entities/publication/253c32f5-d124-4a23-88b5-9aaaf114608d), curiosity was the only predictor of playtime. Feedback tied to success helped. Louder effects hurt [E]. Build suspense, not fireworks.
- **Session length.** Puzzmo's co-creator throws out prototypes that are [fun for 10 hours but not for daily play](https://www.gamedeveloper.com/design/puzzmo-co-creator-zach-gage-on-building-newspaper-games-that-can-last-forever) [S].
- **Fair matching.** Riot aims for matches within about [1% of a 50% win chance](https://www.leagueoflegends.com/en-gb/news/dev/dev-matchmaking-real-talk/) [S]. We should compare people on the same days and leverage [O].
- **Seasons and tiny teams.** A small self-funded team describes turning a finished game into a [long-running one](https://gdcvault.com/play/1035690/Evolve-or-Die-How-LiveOps) [S]. Our 20-day round is already a season [O].

## 3. Betting products

**Worth copying**
- Prediction markets show a price that reads as a chance, and Kalshi shows [cost, fee and maximum payout](https://news.kalshi.com/p/how-to-trade-on-kalshi) before you confirm [S].
- Kalshi [publishes its calibration](https://kalshi.com/research/publications/calibration) (how often its percentages came true) [S].
- Quick stakes, a slip that stays in view, a clear settlement screen and private friends tables are common. I found no public experiment proving their effect [O].

**Must not copy**

| Trick | Evidence | Rule | Fair alternative |
|---|---|---|---|
| Loss dressed as a win | Players overestimated wins by [24% with sound, 15% without](https://pmc.ncbi.nlm.nih.gov/articles/PMC4225056) | UK [RTS 14F](https://www.gamblingcommission.gov.uk/standards/remote-gambling-and-software-technical-standards/rts-14-responsible-product-design) bans celebrating a return at or below the stake | Celebrate only a gain after costs |
| Near-miss tricks | Near-misses [raised the wish to play](https://pmc.ncbi.nlm.nih.gov/articles/PMC2658737) when players controlled the gamble | UK [RTS 7C](https://www.gamblingcommission.gov.uk/standards/remote-gambling-and-software-technical-standards/rts-7-generation-of-random-outcomes) bans faked ones | Show the true market move |
| Loss-chasing prompts | Players [sped up after losses](https://pmc.ncbi.nlm.nih.gov/articles/PMC9387854), though they raised stakes after wins | RTS 14A bans encouraging chasing or bigger stakes | Never suggest a stake after a result |
| Autoplay | [42% of its users](https://www.gamblingcommission.gov.uk/manual/online-games-design-and-reverse-withdrawals/summary-of-responses-prohibiting-auto-play-functionality-for-online-slots) said they lose track | [RTS 8A](https://www.gamblingcommission.gov.uk/standards/remote-gambling-and-software-technical-standards/rts-8-autoplay-functionality): commit to each game individually | One press per day |
| Turbo and crash-style speed | A roulette [speed limit cut spending](https://discovery.ucl.ac.uk/id/eprint/10141337/1/Newall%20et%20al.%20-%202022%20-%20A%20speed-of-play%20limit%20reduces%20gambling%20expenditure.pdf) | RTS 14E bans turbo; 14G sets 5 seconds a game | At least 5 seconds between locks |
| Fake urgency or crowds | FTC report above | FTC treats these as deceptive | Real lock time; labelled simulated players |
| Hidden odds | No study checked | RTS 7C and 7E: no misleading odds, clear results | Chance, typical win and loss, worst day |
| Points for activity | Worthless points caused [39% more trades](https://www.investmentexecutive.com/news/regulation/worthless-rewards-drive-trading-activity-osc-study/) | Concern raised by Ontario's regulator | No points for betting more or more often |
| Mid-bet cash-out | Problem gamblers [use it more](https://rd.springer.com/content/pdf/10.1007/s11469-018-9896-6.pdf) (a link, not a cause) | Not checked | Free change until the lock |

The UK rules cover licensed gambling, so they probably do not bind a pretend-money game. Legal should confirm.

## 4. Building it with 1 to 3 people

- **Web first [O].** Apple rejects apps that are little more than a [repackaged website](https://developer.apple.com/app-store/review/guidelines/). Go native only if players need what the web cannot do.
- **Saved progress.** Safari can erase browser storage after [7 days without a visit](https://webkit.org/tracking-prevention/). Home-screen web apps are exempt, so suggest that after round one.
- **Stack [O].** Keep one HTML file for practice. The live game adds a small server, a database and a daily settlement job. Test the money rules on page and server with the same cases.
- **Testing [O].** Money rules, one full round in a browser, and 390px screenshots in light, dark and reduced motion.
- **Tracking [O].** Count five events without names or IDs: opened, first lock, round finished, review opened, shared. Log errors with page version and message only. [GoatCounter](https://goatcounter.com/privacy) is one low-data option. First change the page's "Nothing is sent anywhere" line.
- **Release [O].** Test, five people, small group, everyone. Keep a one-step rollback.

## 5. The 12 best ideas, ranked

The ranking and "Number" (what should move) are opinion.

| # | Idea | Who showed it | Change to our screen | Effort | Number |
|---|---|---|---|---|---|
| 1 | Bet slip always in view | [Kalshi](https://news.kalshi.com/p/how-to-trade-on-kalshi) | Fixed bottom bar | S | First-lock rate |
| 2 | Honest result moment | [CHI 2024 study](https://spiral.imperial.ac.uk/entities/publication/253c32f5-d124-4a23-88b5-9aaaf114608d), RTS 14F | Three-step result card | M | Day 1 to day 5 completion |
| 3 | Round review | [Trial of 1,500](https://www.unsw.edu.au/newsroom/news/2021/08/gamblers-bet-more-when-in-the-dark--feedback-can-curb-their-onli): statements cut betting 5% to 7.5% | End card explains calls and costs | M | Second rounds |
| 4 | Same challenge for everyone, with spoiler-free sharing | [Wordle](https://www.gamedeveloper.com/marketing/josh-wardle-reflects-on-the-the-unconventional-road-to-wordle-s-success) | "Today's challenge" tab | M | Next-day return, shares |
| 5 | Guided first day | [Duolingo](https://review.firstround.com/the-tenets-of-a-b-testing-from-duolingos-master-growth-hacker) | One step at a time; leverage later | S | Time to first lock |
| 6 | Percentage track record | [Kalshi](https://kalshi.com/research/publications/calibration) | "When we said about 30%, it happened X%" | S | Trust answers in tests |
| 7 | Forgiving streak | [Duolingo](https://blog.duolingo.com/improving-the-streak) | Any pick counts; two missed days forgiven | S | Day-14 return |
| 8 | Friends table | Wordle; poker | Private code, same days, no money ranking | L | Friends per player |
| 9 | One opt-in reminder | [Duolingo](https://lennysnewsletter.com/p/how-duolingo-reignited-user-growth) | Offered after round one, sent before the lock | M | Return rate, opt-outs |
| 10 | Keep progress | [WebKit](https://webkit.org/tracking-prevention/) | Home-screen prompt after round one | S | Lost saves |
| 11 | Leagues of similar players | [Duolingo](https://lennysnewsletter.com/p/how-duolingo-reignited-user-growth), Riot | 20-day groups by experience, ranked on right calls | L | Rounds per player |
| 12 | "What changed" note | [Linear](https://linear.app/blog/startups-write-changelogs) | Dated line in the footer | S | Feedback received |

## 6. Build these five first

Shared rules: touch targets at least 44px, text at least 12px, meaning never by color alone. Under `prefers-reduced-motion`, show final states at once.

### A. Bet slip
**Layout:** below 900px, a full-width bar fixed to the bottom, `--card` background, 1px top line, 12px padding plus `env(safe-area-inset-bottom)`. Add matching bottom padding to `main` and `scroll-padding-bottom` to `html`. At 900px and up it sits inside the play section. Move `#risk` and `#lock` into it. Put four buttons above the stake slider: 10%, 25%, 50%, All.
**Wording:** line 1 "Green, $249.38 at 1x". Line 2 "Typical right +$2.54, typical wrong −$2.79". Line 3 "Worst day so far −$34.86". Button "Lock in green". For Not sure use "winning" and "losing".
**States:** no pick: "Pick a pool to see what you could win or lose", button disabled. Picked: enabled. Settling: disabled. Round over: hidden. New games start at 25% and 1x. Then keep the player's last choice.
**Motion:** only the existing 450ms chip drop.
**Screen reader:** slider changes announce once, 500ms after the last change. Quick stakes are buttons with `aria-pressed`.

### B. Result moment
**Layout:** a `#result` card replaces the picking controls and the slip.
**Timing from the press:** 0ms save the settled day, then show "Day 4". 300ms the market: "▼ The S&P 500 fell 1.20%". 900ms the pool: "Your pool, Red, made 1.80%". 1500ms your money: "You made $4.49 after costs", with the balance counting for 500ms. 2000ms enable "Next day".
**States:** right or wrong, each with gain, loss or no change; Not sure with the same three. "Right but lost" reads "Right call, but the pool lost money. You lost $1.10." The green pool lost money on 19% of green days.
**Tone:** only a gain after costs gets one 300ms balance pulse, from 1 to 1.04. Losses get the same time and size. No sound, confetti, "so close" or suggested next stake. Keep locks at least 5 seconds apart; if early, the button says "Ready in 2".
**Reduced motion:** all lines at once; the 5-second gap stays.
**Screen reader:** move focus to the card heading at 0ms. Announce one full sentence at 2000ms through `role="status"` ([WCAG 4.1.3](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)). Hide the counting number.

### C. Round review
**Data:** add `S.log`, one entry per day: pick, market move, stake, leverage, gain, trading cost, loan cost. Old saves use the current end card.
**Layout:** heading, then four rows, then buttons.
1. "Right calls: 12 of 19."
2. "Average right call +$3.10. Average wrong call −$4.05."
3. "Your three biggest days: +$14.20, −$11.80, −$9.40."
4. "Costs: $2.50 entry, $0.90 trading, $1.10 borrowing."

If leverage was used: "Same picks and stakes at 1x: $1,012.40", replayed through `settle()`. Never show what higher leverage would have made. If most calls were right but money fell, add "You were right more often than wrong, but still lost money."
**States:** no right or no wrong calls: replace that average with "none". All Not sure: hide rows 1 and 2.
**Buttons:** "Play another 20 days" and "Stop here", same size.
**Motion:** none. **Screen reader:** focus the heading; use a real description list.

### D. Today's challenge
**Layout:** two tabs at the top, "Today's challenge" and "Practice". The challenge is 20 hidden days, one try, starting at $1,000, with its own save.
**Rule:** hash the New York calendar date to choose the start day. Use the same seed for the simulated players, replacing `Math.random()`. No server needed. The data is in the page, so cheating is possible: no prizes or public ranking.
**States:** not started, in progress (resume), finished ("Next challenge tomorrow", no clock). If the date changes mid-round, finish the old one.
**Share text:** "Red or Green, 28 Dec. 12 of 19 right. Up 1.2%, S&P 500 up 0.8%." Then two rows of ten marks: ● right, ○ wrong, – Not sure. Never include picks, market direction or real dates.
**Share button:** `navigator.share`, then clipboard, then a selectable text box. Show "Copied" for 2 seconds.
**Screen reader:** standard tabs with arrow keys. Label the marks "12 right, 7 wrong, 1 not sure".

### E. Guided first day
**Layout:** before the first lock, show only balance, chance bars, tanks and slip. Hide the side sections and leverage.
**Wording:** step 1 "Will the market go up or down tomorrow? Tap a pool." Step 2 "Choose how much to put in. The rest stays in cash." Step 3 "Lock it in to see the day." After day 1, show the side sections. After day 3, show leverage with "Leverage makes wins and losses bigger. It does not make your call better."
**States:** a "Show everything" link skips the guide. Returning players never see it. Progress survives a reload.
**Motion:** new text fades in over 150ms (none under reduced motion).
**Screen reader:** announce each step politely; do not move focus.

**Order [O]:** A, B, E, C, D. Then watch five new players. Pass if all five can say what they could lose before their first lock.

## 7. Weak spots

- Company figures come from far larger products.
- I read most studies in summary, not in full. The Newall, Kalshi calibration, cash-out and Stripe sources were seen only in search results.
- I found no direct study of crash games, bet slip layout, empty states or a market-guessing game.
