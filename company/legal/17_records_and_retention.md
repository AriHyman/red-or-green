# Records and retention table

DRAFT for attorney review. The column "Today" was read from the code on 2026-12-29. The column "Proposed" is our suggestion. The Privacy Notice must say the same as this table.

## Game data
| Record | Where | Today | When a player deletes the account | Proposed |
|---|---|---|---|---|
| Player name, password hash and salt | `players` | Kept | Erased | Keep as is |
| Signup time, test group, screen version, suspension | `players` | Kept | **Stays under a number** | [12] months after the pilot, then erase |
| Who invited the player | `players.referred_by` | Kept | Own entry **stays**. Entries that point to this player are erased | Erase both |
| Sign-ins | `sessions` | 30 days | Erased | Keep as is |
| Calls, and days with no call | `picks` | Kept | Erased | Keep as is |
| Season wins | `round_wins` | Kept | Erased | Keep as is |
| Days visited | `visits` | Kept | Erased | Keep as is |
| Balance changes | `ledger` | Kept. The database refuses edits | **Stays under a number** | Attorney to say if this is allowed. See question 2 |
| Blitz games and moves | `blitz_runs`, `blitz_moves` | Kept, also games played without an account | Link to the player erased, game stays | [12] months |
| Invite code, who used it and when | `invites` | Kept | **Stays under a number** | Erase the link |
| Daily market results | `results` | Kept | Not personal | Keep |
| Operator events | `events` | Kept | No player names are written there by the tools | Keep |
| Notice shown to players | `settings` | Until replaced | Not personal | Save each notice with its dates |

## Outside the database
| Record | Where | Today | Proposed |
|---|---|---|---|
| Internet addresses for sign-in limits | Server memory | Until the server restarts or the list is cleaned. Not on a one-hour timer | Clear after 1 hour |
| Server logs | Server | The setup file sets 14 days. **Not yet run on a real server** | [14] days |
| Backups on the server | Server | Erased after 35 days, when the daily job runs | Keep as is |
| Newest copy on the server | Server | Replaced at each settlement | Keep as is |
| Backups on the founder's computer | Founder's computer | **Never erased** | [35] days, encrypted |
| Host's own server images | [HOST] | As the host does it | [ASK THE HOST] |
| Invitation list | [PLACE] | Not in the software | [30] days after the pilot |
| Consent sheets, file 13 | [PLACE] | Not started | [ATTORNEY: how long] |
| Support messages, survey answers, interview notes | [MAILBOX, PLACE] | Not started | [12] months |
| Store tester lists and crash reports | Apple or Google, if used | Not started | [AS THE STORE ALLOWS] |

## Business records
| Record | Proposed |
|---|---|
| Every version of the Terms, Privacy Notice and Beta Notice, with dates | Keep for as long as the company exists |
| Which version each player agreed to | [ATTORNEY: how long]. **Not stored today.** The game keeps only the signup time |
| University answer, assignment, data licence, contracts | Keep for as long as the company exists |
| Tax and accounting papers | [TAX ADVISER] |
| Incident record, file 15 | [ATTORNEY: how long] |
| Forward test log and frozen rules | Keep. Never edit |
| Code history, including the older copies in the trading repository | Keep. It shows who made what and when |

## Stop deleting when there is a dispute
If someone threatens a claim or an authority asks a question, stop all deletion that touches it and call the attorney.

## Questions for the attorney
1. Is a record under a number, with no name, still personal data where our testers live?
2. Apple says deletion should cover data linked to the account that we are not legally required to keep. May the balance rows stay under a number, or must they go?
3. May a deleted player remain in old backups until those run out?
4. How long must we be able to prove that a player agreed to the terms?
