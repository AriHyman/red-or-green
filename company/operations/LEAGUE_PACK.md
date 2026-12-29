# Paid league pack

For the founder. 2026-12-29. **Drafts. Do not offer a price, take an order or send an invoice yet.** All of these must be true first:

- [ ] The attorney has cleared paid leagues in writing, and named the states
- [ ] The attorney has approved the agreement, draft 07 in `legal/`
- [ ] The company exists, owns the game and has its own bank account
- [ ] The price licence covers paying customers
- [ ] The usability round is finished without a wrong settlement

**Know this before you sell:** the app has no league feature. Everyone on one server shares one table. Today a private league means **a second small server for that club**, about $7.80 a month, with its own address. Prices then have to be sent to it by hand each day. Do one league at a time until that is automatic.

## 1. The page for a club officer

> ### A private market league for your club
> **Red or Green is a daily guessing game with pretend money.** Every member starts with $10,000 of it, already in the stock market. Each day a member can call up, down or a big move, or make no call and match the market. It takes about a minute.
>
> **What you get**
> - A private game for up to 40 adult members, for 20 market days, about a month
> - A table with only your members: best calls, most money, steadiest
> - Results after each market close, and help by email within two working days
>
> **Price to test: $149 for the club.** Members pay nothing.
>
> **What it is not**
> - Not investment advice or training to beat the market. Twenty days is mostly luck
> - Not real trading. Changing a call is free here, and a real account would pay costs
> - Not a contest for money. No entry fee, prizes or side bets are allowed
>
> **What we need from you:** one contact person, members aged 18 or older outside Washington State, and a signed order.
>
> **If something goes wrong:** if we can't start on time, you get all your money back. If we have to stop early, you get back the unused part.
>
> **Honest status:** this is a new product run by one person. You would be one of the first customers. [Say so until three leagues have finished.]
>
> [Name, email, postal address]

## 2. Call script, 15 minutes
1. **Ask first (5 min).** "What did members do together last semester? What did the club pay for? Who decides on $100 or $200?" Listen.
2. **Show (4 min).** One day with a call and one with no call. Then a wrong call at a high amount: "This is how a member falls behind."
3. **Say the limits (1 min).** "Pretend money, adults only, no prizes. It won't teach anyone to beat the market."
4. **Ask (3 min).** "It's $149 for 20 market days. Would the club buy that for [month]?" Then stop talking.
5. **If yes:** "I'll send a one-page order and an invoice. We start when both are done." **If no:** "What would have to be different?" Do not lower the price on the call.
6. **After:** fill in one row of [sales_log.xlsx](sales_log.xlsx) the same day. A yes is not a sale. **Money in the bank is a sale.**

## 3. Order form

> **Order for a private league of Red or Green**
>
> This order is part of the Private League Agreement dated [DATE]. If the two differ, the agreement decides.
>
> | | |
> |---|---|
> | Customer, full legal name | |
> | Person who may sign, and role | |
> | Contact for the league, email | |
> | League name | |
> | First market day | |
> | Length | 20 market days |
> | Most players | 40 |
> | Fee | $149, paid before the start |
> | Order number | RG-[YEAR]-[NUMBER] |
>
> The customer confirms: all players are 18 or older and outside Washington State; players pay nothing; no prizes or side bets; no one will present the game as investment advice.
>
> Customer: ________________ Date: ________  Company: ________________ Date: ________

A student club may not be a legal body that can sign. Ask who signs its contracts. It may be the university.

## 4. First payment by hand
No payment page is needed for the first leagues.

1. Attorney's written yes is in the folder. Order and agreement are signed by both.
2. Send one invoice from the company: order number, "20-day private league", $149, due before the first market day. [Wave's free plan](https://www.waveapps.com/pricing) includes invoices.
3. Accept a bank transfer or a check **made out to the company**. Card payment through Wave costs 2.9% plus $0.60, so $149 leaves $144.08. Never use a personal payment app or a personal account.
4. **Start only when the money has cleared.** Write the date and amount in the sales log. Send a receipt.
5. Keep $149 aside until the round is finished, because it may have to be refunded.
6. Refund the same way the club paid. Write it in the log.

Ask the tax adviser whether sales tax applies in the club's state. Clubs may ask for a W-9.

## 5. Running it
| When | Do |
|---|---|
| 5 days before | New server, new season, codes with `--cohort club-NAME`. Test with your own account |
| Day before | Contact person gets the codes and the approved papers for members |
| Each day | The daily routine in PILOT.md, for this server too |
| Day 10 | "Is anything confusing? How many members mention it?" |
| Day 21 | Send the final table by player name. No real names, no investing claims |

## 6. Asking for a second round
Send two market days after the end. Use only true numbers.

> Hi [name],
>
> Your league finished on [date]. [a] of [n] members who joined were still playing in the last week. [One thing that went wrong, and what we changed.]
>
> Would the club like another 20 market days starting [date]? It is $149 again. If yes, I'll send the order today. If not, what was the main reason?
>
> [Name]
> This is a sales message. Reply "no" and I won't write about this again. [Postal address]

One follow-up after five working days. No discount: a renewal at a lower price does not count in [KPI.md](KPI.md). Log it as type `League renewal`.
