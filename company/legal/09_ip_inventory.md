# IP inventory and risks

DRAFT for attorney review. For the founder and their attorney. 2026-12-28, updated 2026-12-29. Research, not legal advice.

## What there is
| Asset | Type | Owner today | Protection to use | State |
|---|---|---|---|---|
| Game server, page, tools, tests | Copyright, trade secret | Founder, subject to the risks below | Assign to company, keep the repository private and back it up, register copyright in the human-made parts | [PUBLIC OR PRIVATE] |
| Rules of the calls (Green, Red, Big move) and the "market is home" structure | Trade secret at most | Founder | Weak. The game explains them to players, so the public parts are not secret | Decide what to reveal |
| Name "Red or Green" and icon | Trademark | Nobody checked | Search, then file | Not filed |
| Play and retention data | Database, contract | Company, later | Privacy notice allows use and transfer | Starts with the beta |
| Domains, social names | Contract | Nobody | Buy after the name search | Not bought |

A patent is probably not worth the money. The idea is a game rule plus known finance, and US courts often reject such claims as abstract. Ask the attorney once, since public launch starts a one-year US clock.

## Risks an investor or buyer will find

**1. A university or employer could have a claim. Your attorney handles this first.** Many universities and employers have a written policy on who owns work made by students or staff, above all when their data, equipment, funding or paid time was used.
- **Do:** read the policy of [YOUR UNIVERSITY OR EMPLOYER] and write down what was used, if anything.
- **Do:** let the attorney edit the email in file 11, then ask for a written answer.
- **Do:** never put licensed university data, or files built from it, in the game, the data room or a sale.

**2. Much of the code was written with AI.** The US Copyright Office says human authorship is required and [prompts alone are not enough](https://blogs.loc.gov/copyright/2025/02/inside-the-copyright-offices-report-copyright-and-artificial-intelligence-part-2-copyrightability/). AI-written parts may have no copyright.
- **Do:** keep records of human choices: rules, designs, selection and edits. The game's commit history and SPEC file help.
- **Do:** disclose AI-made parts when registering and when selling.
- The value then rests more on the brand, players, data and speed than on the code.

**3. The price feed is for private testing only.** Yahoo data came through [yfinance](https://raw.githubusercontent.com/ranaroussi/yfinance/main/README.md), which says it is for personal use. A hosted beta with friends is already a grey area. **Do:** get a license that allows display and derived values, in writing.

**4. Index names.** S&P 500 and VIX belong to others. The app page says "the market" instead. Keep it that way in the deck images and store listing.

**5. The name may be hard to protect or already used.** "Red or Green" describes the game, and descriptive names are harder to register. A web search on 2026-12-28 found similar guessing apps, such as [Bulliq](https://apps.apple.com/ee/app/id6761404712) and [Up or Down? Stock Game](https://apps.apple.com/app/id6819063520), but none with this exact name. **The trademark register has not been searched.** Do that before spending money on the brand. Likely classes: 9 (apps), 41 (games). Listed cost: [$350 a class](https://www.uspto.gov/trademarks/fees-payment-information/summary-2025-trademark-fee-changes).

## Open source in the app
Read from the installed packages on 2026-12-28.

| Package | License |
|---|---|
| FastAPI 0.142.2, Pydantic 2.13.0 | MIT |
| Uvicorn 0.54.0, Starlette 1.7.0 | BSD 3-clause |
| NumPy 2.4.4 | BSD 3-clause and other permissive licenses |
| pandas 3.0.1, SciPy 1.17.1 | BSD |
| yfinance 1.2.2, Requests 2.33.1, tzdata 2026.1 | Apache 2.0 |

These direct packages all allow commercial use if notices are kept. Packages they pull in were not checked one by one. The web page itself uses no outside code or fonts.

**Still to check:** the phone app folder `mobile/` was added on 2026-12-29. It brings in Capacitor and many smaller packages whose licenses have not been read. Do that before a store build.
