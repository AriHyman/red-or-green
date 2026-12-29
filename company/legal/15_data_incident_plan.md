# Data incident plan

DRAFT for attorney review. A working plan for the founder. The legal deadlines are open questions, not answers. The technical steps are in `company/operations/OPERATIONS.md`, section 9.

## What counts as an incident
- Someone who should not have it sees or copies the database, a backup, the logs or the invitation list.
- A laptop, key or account that can reach them is lost, stolen or taken over.
- A player can see or change another player's account.
- Data is lost and cannot be restored.
- A supplier or league organizer tells us that any of this happened to them.

A wrong price or a late result is not a data incident. Use the operations guide for that.

## What we hold that could leak
| Place | What is in it |
|---|---|
| Game database | Player names, scrambled passwords, calls, pretend balances, days played, invite codes used |
| Backups, on the server and on the founder's computer | The same, including players who deleted their account since |
| Server logs | Internet addresses, times and pages asked for |
| Invitation list, outside the game | **Real names, contact details, state, invite code** |
| Consent sheets and support messages | Names, contact details and what people wrote |

There are no email addresses, bank details, government numbers or birth dates in the game database. **The invitation list is the most sensitive item.** Keep it apart from the database, encrypted, and never on the server.

## Who does what
| Job | Person |
|---|---|
| Leads and decides | [FOUNDER NAME] |
| Stands in if the lead cannot be reached | [NAME, PHONE] |
| Attorney, called the same day | [NAME, PHONE] |
| Security help | [NAME, PHONE] |
| Host's emergency contact | [HOST, LINK] |
| Insurer, if any | [NAME, POLICY] |

## Steps
1. **Write down the time** you found out, and how. The legal clock may start here.
2. **Stop the harm.** Close the way in. Take the site offline if data is still leaving.
3. **Copy the evidence** before changing anything: database, logs, file times. Keep it apart, with a note of who touched it.
4. **Call the attorney the same day**, before writing to players or posting anything about the cause.
5. **Work out the facts:** which data, how many people, which states and countries, since when, copied or only exposed.
6. **End all sign-ins and change every key and password.** Reset player passwords if scrambled passwords leaked.
7. **Tell people** as the attorney advises. Use the notice in the game and the contacts on the invitation list. The game notice holds only 300 characters and shows the same text to everyone, so it can only point to a longer page.
8. **Tell others who must know:** authorities, the store, the data company, the insurer, league organizers and partners.
9. **Fix the cause**, then reopen.
10. **Record it** in the table below, even if nobody had to be told.

## Message to players (draft)
> On [DATE] we found that [WHAT HAPPENED, IN ONE SENTENCE]. The information involved was [LIST]. It did not include [LIST, ONLY IF CHECKED]. We have [WHAT WE DID]. Please [WHAT THE PLAYER SHOULD DO, such as change this password anywhere else you use it]. Questions: [CONTACT EMAIL]. We are sorry.

Say only what has been checked. Do not guess at the cause or say that data is safe unless we know.

## Questions left open for the attorney
1. Does a player name with a scrambled password count as personal information under the breach laws of the states where testers live?
2. Do the invitation list and the internet addresses change that answer?
3. How long do we have in each state, and when does the clock start? Our search on 2026-12-29 found that Indiana sets a limit of 45 days after discovery, with notice to the attorney general. See the statute at [Justia](https://law.justia.com/codes/indiana/title-24/article-4-9/chapter-3/section-24-4-9-3-3-5/) and the [attorney general's page](https://secure.in.gov/attorneygeneral/consumer-protection-division/id-theft-prevention/security-breaches/security-breach-faqs-and-notification-form-for-businesses/?a=494818). We read search extracts only, so please check the current text.
4. Which authorities must be told, and how many people must be affected first?
5. How do we give valid notice to a player when the game holds no email address?
6. Must anyone be told if only pretend balances and player names leaked?
7. If a tester lives outside the US, which law and deadline apply?
8. What must a league organizer or partner tell us, and how fast? File 16 suggests 24 hours.
9. Should the investigation run through the attorney, so that the notes are protected?
10. Do we need cyber insurance before the pilot?

## Incident record
| Date and time found | What happened | Data and number of people | Who was told, and when | Cause and fix | Closed |
|---|---|---|---|---|---|
| | | | | | |

## Before the first tester
- [ ] The names and phone numbers above are filled in
- [ ] One practice run is done, with the time it took written here: [TIME]
- [ ] The invitation list is stored apart from the game, and encrypted
