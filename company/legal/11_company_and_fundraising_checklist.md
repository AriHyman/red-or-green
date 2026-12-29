# Company and fundraising checklist

DRAFT for attorney review. For the founder. 2026-12-28, updated 2026-12-29. Research, not legal or tax advice. Your attorney makes the filings and drafts the final papers.

## Order matters
| # | Step | Paper | Who | Done |
|---|---|---|---|---|
| 1 | Hire the attorney. Send file 10 and the files it names, with the email in section 3 | Attorney brief (10) | Founder | [ ] |
| 2 | If you study or work somewhere with an ownership policy, ask who owns the work, using the attorney's version | Email in section 3 | Attorney, then founder | [ ] |
| 3 | Search the name in the trademark register and state records | Search report | Attorney | [ ] |
| 4 | Form a Delaware C corporation. Register it in the state where you work | Certificate, bylaws, board consent | Attorney | [ ] |
| 5 | Issue founder shares, with vesting | Stock Purchase Agreement | Attorney | [ ] |
| 6 | Assign the technology to the company the same day | Draft 04 | Founder signs | [ ] |
| 7 | File the 83(b) election if shares vest | IRS Form 15620 | Founder, tax adviser checks | [ ] |
| 8 | Tax number, bank account, bookkeeping | EIN letter | Founder | [ ] |
| 9 | Set aside option shares, often about 10% | Equity plan | Attorney | [ ] |
| 10 | Tester papers approved. **Needed before the first tester, so ask for this at step 1** | Drafts 01 to 03, 13 to 15, 17 and 18 | Attorney | [ ] |
| 11 | Investors sign, money arrives, filings go in | SAFE, Form D, state notices | Attorney | [ ] |

**The 83(b) date cannot be missed.** It must reach the IRS [within 30 days of the grant](https://www.mintz.com/insights-center/viewpoints/2906/2025-07-29-new-electronic-filing-option-section-83b-elections). It can now be [filed online](https://goodwinlaw.com/en/insights/publications/2025/07/alerts-practices-erisa-online-filing-of-section-83b-elections). Keep the receipt.

**Suggested founder vesting:** four years, one-year cliff, credit for work already done. Investors usually expect vesting even with one founder.

## 1. The investment: a SAFE
A SAFE gives an investor shares later, when a priced round happens. It is not a loan. Use Y Combinator's [standard post-money SAFE](https://www.ycombinator.com/documents) without changing the text. Fill in only the names, amount, date, state and cap.

| Term | Suggested position | Why |
|---|---|---|
| Round | $250,000 | Pays for the plan in the investor model |
| Form | Post-money SAFE, valuation cap, no discount | Most common. Carta counts [91% of SAFEs as post-money](https://carta.com/data/state-of-pre-seed-q3-2026/) |
| Cap | Open at $5 million | A judgement, not a market price. Carta's median was [$10 million for $250,000 to $500,000 raises](https://carta.com/data/state-of-pre-seed-q2-2025/), but this company has no users, one founder and open legal questions |
| Floor | $3 million | Below this, raise less instead |
| Smallest check | $5,000 from accredited people | Keeps paperwork small |
| Side promises | Avoid board seats and special rights | A SAFE this size rarely needs them |

**What it costs you:** $250,000 at a $5 million post-money cap sells 5.0% before the next round. At $4 million it is 6.25%, and at $3 million, 8.3%. Later rounds reduce your share again.

## 2. Fundraising rules to follow
- A SAFE is a security. Two common exemptions apply.
- [Rule 506(b)](https://www.sec.gov/smallbusiness/rule506b): **no public advertising of the raise.** Pitch people you know, or were introduced to, or who invite applications.
- [Rule 506(c)](https://www.sec.gov/smallbusiness/rule506c): you may advertise, but every investor must be accredited and you must take reasonable steps to check.
- **Choose before you post anything.** Do not put "we are raising" on LinkedIn, the game or a public demo day until the attorney has picked the route. Cold emails to investors can also raise this question, so ask about them too.
- Form D is due within 15 days after the first sale. States want their own notice.
- Never pay a finder a percentage unless they are a registered broker.
- Say nothing you cannot prove. No promised returns. Give everyone the same facts.

## 3. Email to a university or employer (draft)
**Do not send this until the attorney has edited it.** It gives facts that could affect who owns the work.

> Subject: Ownership question about a software project
>
> Hello,
>
> I am a [STUDENT OR EMPLOYEE] at [INSTITUTION]. I have built a pretend-money game about the stock market and plan to start a company. I would like a written answer on whether [INSTITUTION] claims any rights in it under [POLICY NAME].
>
> Facts:
> - [WHERE, WHEN AND ON WHOSE COMPUTER IT WAS MADE]
> - [LIST any funding, data, lab, staff help or computers of the institution that were used, or write "none"]
> - The game uses price data from [SOURCE].
> - Large parts of the code and text were written with an AI tool under my direction.
>
> I also plan to invite adults to test the free game and tell me what they think. Does that need review as research with people, and if so, whom do I ask?
>
> If you do not claim rights, could you confirm that in writing?
>
> [NAME, PROGRAM, CONTACT]

## 4. Data room
| Folder | Files | State |
|---|---|---|
| 1 Company | Certificate, bylaws, consents, share list, 83(b) receipt | Waiting for formation |
| 2 Ownership | Signed assignment, university letter, IP inventory (09) | Inventory ready |
| 3 Legal | Status list (00), terms, privacy, tester papers (13, 14), incident plan (15), attorney brief (10), partner letter (12) | Drafts only. No attorney has approved them |
| 3 Legal | Attorney's written answers | **Missing** |
| 4 Product | Methodology memo, strict test results, frozen rules and forward log, screenshots | Ready. Forward test began December 29, 2026 |
| 4 Product | Execution test | **Missing.** Plan written |
| 4 Product | Price-data licence | **Missing** |
| 5 Numbers | Investor model | Ready. Costs are estimates until quotes arrive |
| 5 Numbers | Paid invoices, from the sales log | **None yet** |
| 6 Traction | Test report from `manage.py report --html` | Waiting for the main test |
| 7 Deck | Deck and one-pager | Ready for attorney review. Advisers still to name |

Never add: player names, passwords, keys, licensed research data or the full source code before a signed deal.
