# What this app costs

> Indiana is used below as the example US state. Swap in your own state and its fees.

For the founder. Checked 2026-12-29, US dollars. The same list is in [costs.csv](costs.csv), which you can open in Excel.

**This is not tax or accounting advice, and I am not a licensed accountant.** Questions for a real one are at the end. Sales tax on your purchases, your own pay and paid ads are not included.

## Totals

| Stage | How long | Least | Realistic | Not known, so not in the totals |
|---|---|---|---|---|
| **A. Now, on your own computer** | Each month | **$0** | **$20** | Nothing |
| **B. Web pilot, 15 to 30 people** | 3 months | **$1,333** | **$4,173** | Cboe price for VIX. Lawyer's price for the data contract |
| **C. Public launch, web and both stores** | 3 months | **$594** | **$3,356** | Cboe. Whether the $2,400 stock add-on is needed |
| **D. First year of paid leagues** | 12 months | **$4,057** | **$12,946** | Cboe. League contract. Insurance quotes. Accountant |
| **All stages, one month of A** | 19 months | **$5,984** | **$20,495** | |

- **Least** means: the $149 price plan is enough, the lawyer only checks the terms at an average price and free help covers the other legal questions, you do your own paperwork, and you use your own phone and address. It includes the two insurance policies BUDGET.md asks for before the first paid league.
- **Realistic** adds the LLC and an agent, the low end of the legal plan in LAWYERS.md ($3,351), the stock add-on twice ($4,800 in all), full insurance, a trademark, a paid security test, a tax return and Claude.
- **The biggest unknown is Cboe**, which owns VIX and the one-day VIX. No price is published for a game like this. One [Cboe page](https://datashop.cboe.com/sip-fees) shows an estimate of $1,500 a month for outside distribution of its index feed. If that applied, it would add $4,500 to the pilot and $18,000 to the league year. Ask before you spend anything on data.
- **If the attorney accepts a free price source in writing**, the pilot's least cost falls from $1,333 to $886. A Cboe answer is still needed.
- **Three $149 leagues bring in $447.** That does not cover one year of stage D in either column.

Stage B has the data plan for three months. A yearly bill bought in stage B or C is counted again in stage D when it renews.

## Pay these first, in order

1. **$0: ask for prices.** Twelve Data, Tiingo and Cboe. Drafts are in [data_quotes.md](data_quotes.md).
2. **$0: free help.** The [Indiana SBDC](https://www.in.gov/isbdc/) gives no-cost business advice. The [GitHub student pack](https://education.github.com/pack) has a free first-year domain. Low-cost lawyers are in [LAWYERS.md](LAWYERS.md).
3. **$851 at the very least, $3,351 to $4,751 more likely: the attorney.** Terms, privacy notice, test notice, ownership. Nobody outside plays before this.
4. **$95: [Indiana LLC](https://iga.in.gov/ic/2026/Title_23/Article_0.5.pdf),** if the attorney says to form it before the pilot. Then the free [EIN](https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number).
5. **$11.81 a year: [domain](https://porkbun.com/tld/com). $7.80 a month: [server](https://www.digitalocean.com/pricing/droplets).** You can run the five clean test days on these with only your own accounts.
6. **$149 a month: [Twelve Data](https://twelvedata.com/pricing-business).** Only when the attorney says a licence is needed and the answer is in writing. Pay by the month. Ask for the student discount.
7. **After a good pilot: [Apple](https://developer.apple.com/programs/whats-included/) $99 a year and [Google](https://support.google.com/googleplay/android-developer/answer/6112435) $25 once.** Decide first whether the accounts are yours or the LLC's. A personal account shows your legal name.
8. **Before the first paid league: [insurance quotes](https://www.insureon.com/technology-business-insurance/mobile-app-developers/cost)** and the league contract.

## Do not pay for these yet

| Cost | Wait for |
|---|---|
| Delaware corporation, $500 plus $325 a year and a $105 Indiana filing | An investor who asks for it |
| Mac mini, $799 | Cloud builds have failed |
| Trademark, $350 a class | You are sure of the name |
| Paid security test, $2,999 | A partner, or many players |
| Cyber insurance, $186 a month | Many people's details are stored |
| White-label data rights, $9,600 a year | A signed partner |
| Bookkeeper, $149 a month or more | Regular sales |
| Email service, bigger server, business mailbox | The free or small one stops being enough |
| Any website that charges for an EIN, a D-U-N-S number or a FinCEN report | Never |

## Easy to miss

- **Renewals:** domain, Apple and agent every year. The Indiana report every two years, $31 online.
- **The iPhone app needs Apple's Xcode, which runs on a Mac.** Codemagic rents Mac time and gives 250 free minutes a month. We have not tried it with this app.
- **Your address can become public.** Google shows the full address of a personal account that earns money. Indiana filings show the agent's address.
- **Google needs 12 testers for 14 days in a row** for a new personal account. A company account needs a free D-U-N-S number instead. Google also requires a company account for apps with financial products or services. Ask whether a pretend-money game counts.
- **Sales inside the apps cost 15%.** Apple takes 15% once you join its small business program, Google 10% plus 5%. Ask whether a club league paid outside the app is allowed.
- **A deleted server stops the bill. A switched-off one does not.**
- **Real money is out of scope.** It is a different and far larger cost, and it needs a licensed partner.

## The full list

Stage is when you first need it. "Need" is must-have, can wait or skip. A page is marked if I could not open it today.

### Hosting

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Server, 1 GB, with daily images | Runs the game on the web | B | $7.80 a month | This one: $6 plus 30% for daily backups | must-have | [page](https://www.digitalocean.com/pricing/droplets) | A switched-off server is still billed. Delete it to stop paying |
| Second server for a paid league | One server holds one league table today | D | $7.80 a month | One month per 20-day round | must-have | [page](https://www.digitalocean.com/pricing/droplets) | Assumes 3 league rounds. LEAD would remove this by building leagues into the app |
| Bigger server, 2 GB (extra on top of 1 GB) | Only if pages get slow at the 15:45 lock | C | $7.80 a month | Stay on 1 GB until slow | can wait | [page](https://www.digitalocean.com/pricing/droplets) | $12 plus 30% is $15.60, less the $7.80 already counted |
| Extra backup copy outside the server company | A second copy if the server account is lost | B | $0 | First 10 GB free, then $6.95 per TB a month | can wait | [page](https://www.backblaze.com/cloud-storage/pricing) | The daily job already copies a backup to your computer |
| Web address (.com) | People need an address to open | B | $11.81 a year | Porkbun. Cloudflare says it adds no markup but shows no .com price | must-have | [page](https://porkbun.com/tld/com) | Privacy, 20 email forwards and the security certificate are free. Renews every year |
| Site monitor | Tells you when the site is down | B | $0 | Free plan: 50 checks, every 5 minutes, business use allowed | must-have | [page](https://uptimerobot.com/pricing/) |  |
| Daily job monitor | Tells you when prices did not arrive | B | $0 | Free plan: 20 jobs. Next plan that adds jobs is $20 | can wait | [page](https://healthchecks.io/pricing/) | The page does not say whether the free plan allows business use |

### Contact

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Contact email address | Terms, privacy notice and both stores need one | B | $0 | Free forwarding that comes with the domain | must-have | [page](https://porkbun.com/tld/com) |  |
| Business mailbox (Google Workspace Starter) | Send as your own address. Apple wants a work email for a company account | C | $7 a month | Free forwarding until you apply as a company | can wait | [page](https://workspace.google.com/intl/en_us/pricing) | $7 with a one-year commitment. A half-price offer runs from 2027-01-12 |
| Phone number | Apple App Review and Google both ask for one | C | $10 a month | Your own phone, $0. Google Voice free plan is for personal use only | can wait | [page](https://support.google.com/voice/answer/9249103?hl=en) | Price is Google Voice Starter. A company account at Google shows the developer phone to the public |
| Postal address (USPS box, 6 months) | Keeps your home address off notices. Google shows your full address if a personal account earns money | C | $81 per 6 months (estimate) | Your own address, $0 | can wait | [page](https://pe.usps.com/resources/PriceChange/July%202026%20Price%20Change%20-%20Notice123%20PDF%20-%207.10.26.pdf) | Smallest box is $31 to $170 depending on the post office. $81 is one middle price, not yours. Apple refuses PO boxes when you enroll |
| Email sending service | Password resets and notices by email | C | $0 | Free for 100 emails a month, then $15 for 10,000 | skip | [page](https://postmarkapp.com/pricing) | The game does not collect emails today |

### Price data

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Fund prices, 29 US funds: Twelve Data Venture | The right to show prices to other people | B | $149 a month | $0 only if the attorney accepts a free source in writing. Students are offered 20% off for 12 months, which is $119.20 | must-have | [page](https://twelvedata.com/pricing-business) | The page also says redistribution needs a separate agreement. Get a written yes |
| US stock add-on for outside use | May be needed on top of the plan | B | $2,400 a year | Ask first. The $149 plan already says "external display" | can wait | [page](https://twelvedata.com/pricing-business) | Counted from public launch, billed once a year. Could be needed in the pilot |
| VIX and one-day VIX: Cboe licence | The Big move call and its forecast use both | B | **Quote needed** | Ask for one price for both. If too high, drop the Big move call | must-have | [page](https://cdn.cboe.com/resources/us/indices/Information_License_Request_Form.pdf) | No price published for this use. Cboe DataShop shows an estimate of $1,500 a month for outside distribution of its index feed: [link](https://datashop.cboe.com/sip-fees) |
| Treasury bill rate | Used in the daily calculation | B | $0 | US Treasury feed | must-have | [page](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) (**not opened by me**) | Read by the Data role on 2026-12-29, not by me |
| Alternative: Tiingo start-up licence | Second choice for fund prices | B | $250 a month | Use instead of Twelve Data, not with it | skip | [page](https://www.tiingo.com/products/end-of-day-stock-price-data) | No VIX. The $30 and $50 plans are internal use only |
| Alternative: Intrinio Startup | Third choice for fund prices | B | $333 a month | Not a fit: 5 years of history, the game needs data from 2002 | skip | [page](https://intrinio.com/pricing) | $333 for 6 months, then $666, then $999 |
| Extra rights for a partner brand (white label) | Only if a business shows the game as its own | D | $9,600 a year | Do not buy until a partner has signed | skip | [page](https://twelvedata.com/pricing-business) | Needs Twelve Data's custom plan too, which is by quote |

### App stores

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Apple developer account | Needed for TestFlight and the App Store | C | $99 a year | No student waiver. Schools and nonprofits can ask for one | must-have | [page](https://developer.apple.com/programs/whats-included/) | Renews every year. A personal account shows your legal name as the seller |
| Google Play account | Needed for the Android app | C | $25 once | This one | must-have | [page](https://support.google.com/googleplay/android-developer/answer/6112435) | Prepaid cards are refused. The fee is not returned if your ID check fails |
| Google test with 12 people for 14 days in a row | New personal accounts must do it before public release | C | $0 | Use pilot testers who have Android phones | must-have | [page](https://support.google.com/googleplay/android-developer/answer/14151465) | Costs time, not money. Plan at least 14 extra days |
| Building the iPhone app without owning a Mac | Apple's Xcode software is required and you work on Windows | C | $0 | Codemagic: 250 free Mac minutes a month, then $0.095 a minute | must-have | [page](https://codemagic.io/pricing/) | GitHub also gives $12 of free build time, about 190 Mac minutes: [link](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Not tried with this app |
| Mac mini, student price | Only if cloud builds are too painful | C | $799 once | Borrow a Mac, or use cloud builds | skip | [page](https://www.apple.com/us-edu/shop/buy-mac/mac-mini) | $899 without the student price |
| A real iPhone and a real Android phone | Google makes personal accounts prove they have an Android device | C | $0 | Use your own and borrow the other | must-have | [page](https://support.google.com/googleplay/android-developer/answer/6112435) | A used phone was not priced |
| D-U-N-S company number | Needed for a company account at Apple or Google | C | $0 | Free. Do not pay anyone for it | can wait | [page](https://developer.apple.com/help/account/membership/D-U-N-S/) | Allow about 5 business days, plus 2 for Apple |
| Apple's share of in-app sales, 15% | Only if you sell inside the iPhone app | D | Share of sales | Join the Small Business Program for 15%. Without it, 30% | skip | [page](https://developer.apple.com/app-store/small-business-program/) | Nothing is sold in the app today. Ask whether a club league paid outside the app is allowed |
| Google's share of in-app sales, 10% plus 5% | Only if you sell inside the Android app | D | Share of sales | 10% on the first $1 million, plus 5% if Google takes the payment | skip | [page](https://support.google.com/googleplay/android-developer/answer/16954621?hl=en) | US rates since 2026-06-30 |

### Company

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Indiana LLC, filed online | Separates the business from you. Signs contracts and licences | B | $95 once | File it yourself at INBiz. By post it is $100 | must-have | [page](https://iga.in.gov/ic/2026/Title_23/Article_0.5.pdf) | $75 in state law plus a $20 online fee: [link](https://www.in.gov/sos/business/files/Regulatory-Analysis-Business-Entity-LSA-25-155-OMB-2024-73R.pdf). A small card fee may be added. Not legally required for the free test |
| Indiana business entity report, every 2 years | Keeps the LLC alive | D | $31 every 2 years | File online. By post it is $50 | must-have | [page](https://iga.in.gov/ic/2026/Title_23/Article_0.5.pdf) | $20 plus $11 online fee. First one falls about 24 months after you form, after the period counted here |
| Registered agent | A person or firm with an Indiana street address that takes legal mail | B | $125 a year | Be your own agent, $0, but your address becomes public | can wait | [page](https://www.northwestregisteredagent.com/registered-agent/indiana) | Renews every year |
| Company tax number (EIN) | Bank account, tax forms | B | $0 | Apply at the IRS. Never pay a website for it | must-have | [page](https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number) |  |
| Ownership report to FinCEN | US companies no longer file it | B | $0 | Nothing to do. A bill for it is likely a scam | skip | [page](https://fincen.gov/boi) |  |
| Business bank account | Keeps club money apart from yours | D | $0 | Mercury basic: no monthly fee or minimum | must-have | [page](https://mercury.com/pricing) | Open it after the LLC and EIN |

### Investor path

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Delaware C corporation through Stripe Atlas | The form most investors ask for | D | $500 once | Wait for a real investor | skip | [page](https://stripe.com/atlas) | Includes state fees, tax number and one year of registered agent |
| Delaware yearly tax and report | Due every March 1 | D | $225 a year | $175 least tax plus $50 report. The other way of working it out starts at $400 plus $50 | skip | [page](https://corp.delaware.gov/paytaxes/) | Late costs $200 plus 1.5% a month |
| Delaware registered agent, from year 2 | Delaware requires one | D | $100 a year | Stripe Atlas renewal price | skip | [page](https://stripe.com/atlas) |  |
| Register the Delaware company in Indiana | You would work from Indiana | D | $105 once | $75 plus $30 online | skip | [page](https://iga.in.gov/ic/2026/Title_23/Article_0.5.pdf) | An Indiana LLC avoids this |
| Company tax return, form 1120 | A corporation files its own return | D | $172.99 a year | Do it yourself with TaxAct. State return costs extra | skip | [page](https://www.taxact.com/business-taxes) | An accountant costs more: quote needed |

### Legal

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| LEGAL LINE: attorney checks terms, privacy and test notices | Gate 1 of the pilot | B | $850.50 once (estimate) | Names and free clinics are in LAWYERS.md | must-have | [page](https://www.contractscounsel.com/b/terms-of-service-and-privacy-policy-cost) | Average review price on one marketplace, $810, plus its 5% fee. A fixed quote replaces it |
| LEGAL LINE: contest and advice questions, ownership | Gates 1 and 2 of the pilot | B | $2,500 once (estimate) | Screens and short meetings, about $500, may not be enough | can wait | [page](https://www.contractscounsel.com/b/terms-of-service-and-privacy-policy-cost) | From LAWYERS.md: $1,500 plus $1,000, its low end. Its high end adds $1,400 |
| LEGAL LINE: league contract and data contract | Data before you sign, league before the first sale | B | **Quote needed** | See LAWYERS.md | must-have | [page](https://www.contractscounsel.com/b/terms-of-service-and-privacy-policy-cost) | No price found for these |
| Trademark, one class | Protects the name | D | $350 once | Search first, which is free. Wait until you keep the name | can wait | [page](https://www.uspto.gov/trademarks/trademark-fee-information) | Per class. If you file before using the name, add $150 later. Keeping it costs $325 a class between years 5 and 6 |
| Copyright complaint contact (DMCA agent) | Protection if players can post content | D | $6 every 3 years | Skip while players can only post a name. Ask the attorney | can wait | [page](https://www.copyright.gov/dmca-directory/faq.html) |  |

### Insurance

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| General liability | Injury and property claims. Some clubs ask for it | D | $40 a month (estimate) | Get three quotes | must-have | [page](https://www.insureon.com/technology-business-insurance/mobile-app-developers/cost) | Median price paid, not a quote. BUDGET.md wants it before the first paid contract |
| Technology errors | Claims that the game got something wrong | D | $121 a month (estimate) | Get three quotes | must-have | [page](https://www.insureon.com/technology-business-insurance/mobile-app-developers/cost) | Median price paid, not a quote. Say "stock market game" when asking |
| Cyber | Costs after a data leak | D | $186 a month (estimate) | Wait until you hold many people's details | can wait | [page](https://www.insureon.com/technology-business-insurance/mobile-app-developers/cost) | Median price paid, not a quote |

### Money and tax

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Card fee on a $149 league | Clubs pay by card | D | $4.62 a sale | Stripe: 2.9% plus $0.30. Bank transfer is 0.8%, or $1.19 | must-have | [page](https://stripe.com/pricing) | Assumes 3 sales. Stripe invoices add 0.4%, about $0.60. A payment dispute costs $15 or more |
| Bookkeeping | You need records for tax | D | $0 | Wave free plan. $19 a month adds bank import | must-have | [page](https://www.waveapps.com/pricing) | A Wave bookkeeper starts at $149 or $199 a month: the page shows both |
| Yearly tax return, one-owner LLC | Goes on your own return, on Schedule C | D | $179 a year | IRS Free File, $0 with income up to $95,000. Reopens January 2027. Check that Schedule C is covered | must-have | [page](https://www.hrblock.com/online-tax-filing/self-employed-online-tax-filing/) (**not opened by me**) | $130 plus $49 for the state, from a search result. The page refused to open for me |
| Accountant, one meeting | Answers the questions at the end of COSTS.md | D | **Quote needed** | Indiana SBDC advises for free | can wait | [page](https://www.in.gov/isbdc/) | The SBDC gives business advice. It does not replace a licensed accountant |
| Indiana sales tax registration | Only if what you sell is taxable | D | $25 once | Probably not needed: Indiana says software used over the internet is not taxed | skip | [page](https://forms.in.gov/download.aspx?id=2466) | Bulletin 8, November 2026: [link](https://secure.in.gov/dor/files/sib08.pdf). Other states differ |

### Security

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Automatic security scan | Finds common holes | B | $0 | ZAP, free and open source | must-have | [page](https://www.zaproxy.org/) | Run it only against your own server |
| Paid security test | An outside check before partners rely on it | D | $2,999 once | Astra's cheapest test, which is mostly automatic | can wait | [page](https://www.getastra.com/pricing) | $5,999 with human testers. Another firm lists $2,750 to $9,250: [link](https://www.brightdefense.com/resources/penetration-testing-pricing) |

### Tools

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Claude Pro | Builds and fixes the app | A | $20 a month | $200 paid yearly works out at $17 a month | can wait | [page](https://claude.com/pricing) | You may already pay for this or a bigger plan, from $100 a month. Then it is not a new cost |
| Code storage (GitHub) | A safe copy of the code. Today it is on one computer | A | $0 | Free plan, private | must-have | [page](https://github.com/pricing) |  |
| GitHub Student Developer Pack | Free tools for verified students | A | $0 | A free first-year domain from a set list, error tracking, $13 a month of Heroku credit for 24 months | can wait | [page](https://education.github.com/pack) | DigitalOcean is not on the list today. Free domains renew at the normal price |
| Fonts, icons and design | The app uses fonts already on the phone | A | $0 | Nothing to buy | skip | none | Checked in the code, not on a price page. If you add a font, check that its licence covers apps |

### People

| What | Why the app needs it | Stage | Price | Cheapest that works | Need | Page | Notes |
|---|---|---|---|---|---|---|---|
| Rewards for testers | The plan forbids pay, prizes and gifts | B | $0 | None. See RECRUITING.md | skip | none | Company rule, no price page. The university may also have to review a test with people. Whether that has a fee is unknown |
| Printed codes and snacks | Handy for a club visit | B | $60 once (estimate) | $0: send codes by message | can wait | [page](https://www.vistaprint.com/marketing-materials/flyers) | $60 is the top guess in BUDGET.md. The page shows no price until you choose options |
| Launch outreach | The 30-day public plan | C | $170 once (estimate) | $0: club visits and free posts | can wait | [page](https://www.vistaprint.com/marketing-materials/flyers) | $170 is the cap in marketing.md. No ads |

## Where this disagrees with our other files

| File | It says | I found |
|---|---|---|
| BUDGET.md | Pilot licence $149, so $473 for three months | Same prices. My stage B is $482 for these lines because the domain is paid for a full year |
| BUDGET.md | Attorney about $810 to $1,100, one-time cap $1,500 | LAWYERS.md now plans $3,351 to $4,751. The cap is too low for that |
| BUDGET.md | Cboe price unknown, stop if data is over $250 a month | Still unknown, but Cboe's own estimate for its feed is $1,500 a month. That alone would trigger the stop rule |
| BUDGET.md | Domain $0.87 a month in the size table | $0.98 a month, as its own pilot table says |
| BUDGET.md | Bookkeeper $149 | The page shows both $149 and $199 |
| data_quotes.md | Intrinio by quote | Now [listed](https://intrinio.com/pricing): $333 a month to start, with 5 years of history |
| data_quotes.md | EODHD has low list prices | [$499 a month](https://eodhd.com/commercial-pricing), and showing the data to outsiders is not allowed |
| investor_model.py | Data $499 a month | Fund prices fit inside it. A $1,500 Cboe fee would not |
| investor_model.py | No line for store accounts, trademark, Delaware tax or tax return | About $872 in the first year, plus $100 a year for the agent from year 2 |
| investor_model.py | Security review $10,000 | Listed prices start at $2,750 to $5,999. $10,000 is cautious, not wrong |
| legal/11 checklist | Form a Delaware corporation | This list uses an Indiana LLC until an investor asks. The attorney should choose, because changing later costs money |

PILOT.md's costs agree with this list.

## Questions for a real accountant

1. Should I start as an Indiana LLC or a Delaware corporation if I may raise money within a year? What would changing later cost?
2. Which costs from before the company existed can I deduct, and what records do I need?
3. Do I owe estimated tax or self-employment tax on small league income, and does it affect financial aid or my parents' return?
4. Is a $149 club league taxable in Indiana or in the club's state?
5. If I pay a helper, which forms do I file and when?

## What I could not check

- **Cboe's price.** It is by quote.
- **Indiana's online checkout.** I used state law and a state fee document, so a small card fee may be added.
- **H&R Block and Canva** refused to open. The $179 tax price comes from a search result, and Canva is left out.
- **D&B and SCORE** also refused. Apple's page confirms the D-U-N-S number is free.
- **Your post office's box price** and any fee for a university review.
- **Insurance prices** are middle prices from one seller, not quotes for this game.
