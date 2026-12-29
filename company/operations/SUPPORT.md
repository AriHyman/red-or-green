# Replies and notices to copy

For the founder and the backup person. 2026-12-29. Answer once a day after settling, within two working days. Never ask for a password. Never tell anyone what to pick.

## Replies

| They write | Reply |
|---|---|
| I forgot my password | "I can set a new one. To check it's you, which code did I send you?" Then run `game player NAME --reset` and send it privately |
| My balance looks wrong | "Thanks for telling me. On [day] the market moved [x]%. Your call was [call] with [y]% of your balance, and it added [z]. That gives $[total]. If that doesn't match what you see, please send a screenshot." |
| I was right and still lost | "That can happen. Your call chooses a group of funds or options. They can move differently from the market, and the whole market can fall too. The note on each choice says what it buys." |
| I missed yesterday | "Nothing is lost. With no call your pretend money simply matched the market." |
| My pick was refused | "Picks for the next market day close at 3:45 pm New York time, or 12:45 on short days. The server's clock decides, for everyone." |
| Results are late | "Prices came late today. Your pick is saved. Results will appear when the prices are checked." |
| Can I win or cash out? | "No. The money is pretend. There are no prizes and nothing to buy." |
| What should I pick? Should I do this with real money? | "I can't advise you on either. The game is not investment advice, and doing well here doesn't mean you'd do well with real money." |
| Is it easier to beat the market here? | "Yes, partly because it's a game. Your money starts in the market and changing your call is free. A real account would pay costs. Players still fall behind when their calls are wrong." |
| Who are the bots? | "Players marked 'bot' are simulated. They fill the board and don't count in our numbers." |
| May my friend join? | "The test uses personal codes. Is your friend 18 or older and outside Washington State? If so, please ask them to write to me." Tag as `guest` |
| Please delete my data | "You can delete your account in the game: that removes your name, password and picks. Backups are removed within [35] days. I'll also take you off my contact list." Then do it |
| I want to stop | "Of course. Thank you for testing. If you feel like it, what made you stop? No need to answer." |
| I'm 17, or in Washington | "Thank you for being honest. I have to close your account. I'm sorry." Run `game player NAME --suspend`. Tell the attorney |
| Betting has stopped being fun, or I lost real money | "I'm sorry to hear that. Please take a break from the game. In the US you can call or text 1-800-GAMBLER at any time, free and private. I can close your account if you like." Write it down and use the stop rule |

## Notices inside the game
Type `game notice "'...'"`. No apostrophes, at most 300 characters. Remove it with `game notice` when it is over.

| When | Text |
|---|---|
| Late | `Results for [day] are late because prices have not arrived. Your saved picks are safe. Next update by [time] New York time.` |
| Paused | `New picks are paused while we check a problem. Your pretend balance is safe. Next update by [time] New York time.` |
| Fixed | `The problem from [day] is fixed. Results are up to date. Sorry for the trouble.` |
| Surprise closure | `The US market is closed on [date]. Your pick moves to the next market day.` |
| Season ending | `This season ends after [date]. Everyone goes back to $10,000 for the next one. The money is pretend.` |

`game correct` and `game void` post their own notice. A new notice replaces the old one.

## When the site itself is down
Send this to testers who agreed to messages:

> Red or Green has been down since [time] New York time. We are working on it. Picks saved before then are kept. If you couldn't save a pick, your pretend money matches the market that day. Next update by [time].

Say what you know and when you will write next. Do not guess the cause. **If names or passwords may have leaked, do not use this message.** Take the site down, follow SECURITY.md and call the attorney.
