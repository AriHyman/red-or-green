# Red or Green: state law, app stores, consumer rules, market data

2026-12-28. I am not a lawyer and this is not legal advice.

**Labels.** [V] = read in the official source (mostly through a page-reading tool; check wording before quoting). [S] = secondary source or search summary only. [I] = my inference.

## Bottom line

A free, pretend-money version looks launchable if real money can never buy balance, resets or any edge. Prizes and S&P 500 values need a lawyer or licence first.

## 1. State gambling law

**Basic test.** Gambling needs a prize, chance and consideration (something staked). Remove one and it usually is not gambling; states differ.

**Washington is the hard case.**
- Its "thing of value" includes credit for "a privilege of playing at a game or scheme without charge" [V: [RCW 9.46.0285](https://app.leg.wa.gov/rcw/default.aspx?cite=9.46.0285)]. Gambling also covers "a future contingent event not under the person's control" [V: [RCW 9.46.0237](https://app.leg.wa.gov/rcw/default.aspx?cite=9.46.0237)]. A guess on tomorrow's market could fit [I].
- *Kater v. Churchill Downs* (9th Cir. 2018): chips sold for cash were a thing of value though never cashable, so players could sue to recover losses. The court did not decide whether free chips change the answer [V: [opinion](https://cdn.ca9.uscourts.gov/datastore/opinions/2018/03/28/16-35010.pdf)].
- The state regulator says chance games where players wager virtual currency to win more are "likely" illegal [V: [letter](https://wsgc.wa.gov/sites/default/files/2025-01/Re%20social%20casino.pdf)].
- A jury awarded about $25M against High 5 Games; a $12M to $30M settlement followed [S: [ClassAction.org](https://www.classaction.org/news/up-to-30m-high-5-games-settlement-ends-lawsuit-over-gambling-app-purchases)]. In July 2026 the Attorney General sought to shut 16 apps and recover over $225M [S: [KOMO](https://komonews.com/news/local/state-ag-seeks-to-end-social-casino-apps-despite-previous-gambling-guidance-washington-state-gambling-commission-playtika-bingo-blitz-big-fish-casino-currency)].

**Elsewhere.** *Mason v. Machine Zone* (4th Cir. 2017) rejected a similar Maryland claim: no real money was lost in play [S: [opinion](https://www.ca4.uscourts.gov/Opinions/152469.P.pdf), described in *Kater*].

**What paid features change [I].**

| Paid feature | Risk |
|---|---|
| Themes, badges, history, prize-free leagues | Low |
| Lessons or play statistics | Low to medium; see federal memo on advice |
| Higher leverage, extra picks, later lock | High: money buys a better bet |
| More balance, refills, paid resets | Do not do: closest to *Kater* |

**Design choice.** Same balance, stake, leverage and lock for everyone. Refill free on a schedule. No transfers between players. Rename the "entry fee" "round cost". Block Washington until a lawyer clears it.

**Prizes.**
- New York: chance promotions tied to consumer goods or services with prizes over $5,000 need filing 30 days ahead, a $100 fee, and a bond or trust account [V: [GBL 369-e](https://www.nysenate.gov/legislation/laws/GBS/369-E)].
- Florida: over $5,000, file 7 days ahead with $100 and a bond or trust account. Entry payment may not be required [V: [849.094](http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0800-0899/0849/Sections/0849.094.html)].
- Arizona: covered intellectual contests must register first [V: [13-3311](https://www.azleg.gov/ars/13/03311.htm)].
- Paid-entry skill contests: state tests differ, some very strict [S]. One-day market guesses look mostly like chance [I]. I found no reliable list of states to exclude; counsel must supply it.

**Safer prize design [I].** Free entry, equal odds for free players, prizes under $5,000, adults only, official rules.

**Sweepstakes casinos.** New York's 2025 ban targets dual-currency games that simulate casino play and allow cash prizes [V: [S5935A](https://www.nysenate.gov/legislation/bills/2025/S5935/amendment/A)]. California, Montana, Connecticut and New Jersey acted in 2025; Indiana, Maine, Tennessee, Louisiana and Oklahoma in 2026 [S: [InfoLawGroup](https://www.infolawgroup.com/insights/2026/7/27/sweepstakes-casino-laws-in-2026-new-bans-proposed-legislation-and-regulatory-trends)]. One currency with no prize appears outside the dual-currency model [I].

**Prediction markets.** On August 28, 2026 the Ninth Circuit let Nevada apply gambling law to Kalshi sports contracts; the Third Circuit had gone the other way in April [S: [PYMNTS](https://www.pymnts.com/legal/2026/ninth-circuit-hands-states-victory-in-prediction-market-jurisdiction-fight)]. Real-money plans cannot assume federal law overrides states [I].

## 2. App stores

**Apple** [V: [guidelines, updated October 16, 2026](https://developer.apple.com/app-store/review/guidelines/)]
- Digital features use in-app purchase; US apps may also link out (3.1.1).
- Contests need developer sponsorship and in-app rules saying Apple is not involved (5.3.1, 5.3.2).
- Purchases may not fund real-money gaming (5.3.3).
- Trading apps must come from licensed institutions (3.2.1); binary options apps are banned (3.2.2). Say "simulation, no real trades" everywhere [I].
- Offer in-app account deletion (5.1.1).

**Apple age rating.** "Simulated Gambling" is betting without real money: 13+ if infrequent, 18+ if frequent. Frequent contests are 13+ [V: [definitions](https://developer.apple.com/help/app-store-connect/reference/app-information/age-ratings-values-and-definitions/)]. Daily staking could be frequent. Plan for 18+ [I].

**Google Play**
- No wagering with real money, including items bought with money, for a real-world prize [V: [policy](https://support.google.com/googleplay/android-developer/answer/9877032?hl=en)].
- Every app files a financial features declaration. It does not mention simulated trading, so ask [V: [declaration](https://support.google.com/googleplay/android-developer/answer/13849271?hl=en)].
- A questionnaire sets ratings: possibly Teen in the US and 18 in Europe [S].

**Commission, US**

| | Subscriptions | One-time purchases |
|---|---|---|
| Apple standard | 30% year one, then 15% | 30% |
| Apple Small Business (up to $1M prior-year proceeds, must enroll) | 15% | 15% |
| Google, since June 30, 2026 | 10% + 5% if using Play billing | Unclear: 10% to 25%, + 5% |

Apple [subscriptions](https://developer.apple.com/app-store/subscriptions/) and [small business](https://developer.apple.com/app-store/small-business-program/) [V]; the 30% one-time rate is general knowledge. Google's [June 2026 post](https://android-developers.googleblog.com/2026/06/play-expanded-billing.html) says 10% on the first $1M, but its [fee page](https://support.google.com/googleplay/android-developer/answer/112622?hl=en) seems to show 20% to 25% for one-time purchases [V]. Confirm this.

**External links.**
- Apple: 0% on US links for now. Apple proposed 5% to 15% in August; Supreme Court argument is set for January 11, 2027 [S: [9to5Mac](https://9to5mac.com/2026/12/14/in-scotus-reply-apple-argues-epic-injunction-never-barred-its-27-commission/), [Triple Frontiers](https://www.triplefrontiers.com/technology/apple-app-store-epic-contempt-ruling/)].
- Google: developers in its US link and alternative billing programs must report and pay service fees from October 1, 2026 [V: [notice](https://support.google.com/googleplay/android-developer/answer/15582165?hl=en)].
- **Budget 15% for subscriptions on both stores.**

## 3. Consumer protection

**Subscriptions.** The federal click-to-cancel rule was struck down in July 2025. The FTC restarted rulemaking in March 2026 and still enforces ROSCA [S: [Gibson Dunn](https://gibsondunn.com/ftc-restarts-negative-option-rulemaking-after-eighth-circuit-vacatur-enforcement-under-rosca-continues/)].
- New York: clear terms, affirmative consent, a keepable receipt, cancellation as easy as signup, and notice 5 business to 30 days before price changes [V: [GBL 527-a](https://www.nysenate.gov/legislation/laws/GBS/527-A)].
- California: express consent and records, yearly reminders, 7 to 30 days' notice of fee changes, online cancellation [S: [Fenwick](https://www.fenwick.com/insights/publications/california-tightens-requirements-for-automatically-renewing-subscriptions)].
- **Design:** one national flow meeting both, with price beside the button and a cancel link in settings.

**Privacy.**
- California's main law starts at $28,488,750 revenue from January 1, 2027 [V: [CPPA](https://www.cppa.ca.gov/regulations/cpi_adjustment.html)], or personal information of 100,000 consumers bought, sold or shared, or half of revenue from selling or sharing it [S].
- Texas mostly exempts small businesses, but they need consent to sell sensitive data [V for consent: [541.107](https://texas.public.law/statutes/tex._bus._and_com._code_section_541.107); rest S].
- California also requires a posted privacy policy, reportedly at any size [S].
- **Design:** collect email, age band and picks only. No ad trackers or data sales.

**Minors.** The child privacy rule covers child-directed services or known under-13 users; the amended rule's main deadline was April 22, 2026 [S: [Federal Register](https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule)].

App-store age laws: I found no small-developer exemption. Texas's is in force during appeal. Alabama starts January 1, 2027. Utah's deadline is reported as May 6, 2027 and Louisiana's July 1, 2027 [S: [Wiley](https://www.wiley.law/alert-Key-Developments-With-State-App-Store-Accountability-Acts-as-Texas-Act-Takes-Effect)]. California starts January 1, 2027 and requires requesting an age signal [S: [BakerHostetler](https://www.bakerlaw.com/insights/an-app-developers-guide-to-app-store-age-assurance-laws/)]. **Design:** 18+, neutral age screen, use store age signals.

**Terms [I].** Pretend money, no cash value, no transfers; not advice; data errors and settlement corrections; subscriptions and refunds; account closure; disputes.

**Responsible play [I].** Breaks, self-exclusion, a problem-gambling help link, no "win it back" prompts.

## 4. Market data and names

- **S&P 500 values:** FRED's notice says reproduction needs S&P's prior written permission [V: [FRED](https://fred.stlouisfed.org/series/SP500)]. S&P licenses display in apps [S: [S&P](https://www.spglobal.com/spdji/en/about-us/data-index-licensing)].
- **The name:** it is a trademark. Factual mentions may be defensible; keep it out of the app name, pools and ads [I]. Apple bars unlicensed third-party marks (5.2.1) [V].
- **Yahoo:** its API terms bar earning income from the APIs without permission, though they do not mention finance data [V: [terms](https://legal.yahoo.com/us/en/yahoo/terms/product-atos/apiforydn/index.html)].
- **ETF prices:** exchanges control even delayed data.
  - Nasdaq-listed: end-of-day use is currently not fee liable; delayed displays need a clear label [V: [UTP policy, October 2026](https://utpplan.com/DOC/Datapolicies.pdf)].
  - NYSE and NYSE Arca funds, including SPY: redistributors sign an agreement, even for delayed data. Delayed display has no per-user fee [V, but dated 2016: [CTA policy](https://ctaplan.com/publicdocs/ctaplan/Policy_Delayed_Market_Data.pdf)].
- **Licensed sources:** Twelve Data's Venture plan, from $149 a month, includes "external display"; redistribution needs a separate agreement [V: [pricing](https://twelvedata.com/pricing-business)]. Tiingo's $30 and $50 plans are internal use only; redistribution is priced separately [V: [pricing](https://www.tiingo.com/about/pricing)].
- **Design:** settle on one licensed ETF's official close, with source and time labels. Get written confirmation that the plan covers public display, calculated results and history.

## The three lists

**Safe to launch in the app stores** [I], if all are true
- Free play, one pretend currency, no cash-out, transfers or prizes
- Paid extras that never touch balance, odds, stake, leverage or timing
- 18+ rating, honest questionnaires, "simulation" labels
- Licensed end-of-day data, no S&P branding
- Compliant subscription flow, privacy policy, account deletion

**Needs a lawyer first**
- Offering it in Washington
- Any prize, sweepstakes, paid league or referral reward with value
- Paid signals or strategy picks
- S&P 500 name or values
- Allowing under-18s; age-signal duties due January 1, 2027
- Final terms; any real-money version

**Do not do**
- Sell balance, refills, resets, leverage or a later lock
- Combine paid currency with prizes, or use two currencies
- Allow balance transfers or cash-out
- Use Yahoo or scraped data publicly
- Advertise real profits or call it risk-free
