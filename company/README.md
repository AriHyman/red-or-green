# Company papers

These are practice drafts for a company that does not exist. **No lawyer or accountant has reviewed any of them.** They were written largely with an AI tool. Do not sign, send or rely on them until a professional in your state has read them.

## Fill in first
- `founder.json`: your name, background and advisers. Empty fields print a placeholder on the deck.
- Anything in `[SQUARE BRACKETS]` or marked `[CHANGE]` in the other files.

## What is here
| Folder or file | What it holds |
|---|---|
| `legal/` | Draft terms, privacy notice, share and contractor papers, a brief for an attorney. Start with `00_READ_FIRST.md` |
| `legal_federal.md`, `legal_state_platform.md` | Research notes on US rules. Not legal advice |
| `operations/` | Every cost with a source link, budget, pilot plan, support, lawyer price list |
| `investor/01_seed_deck.pptx` | The pitch deck, with placeholders for the founder |
| `investor/06_investor_model.xlsx` | The financial model, with live formulas. All sales figures are guesses. There were no customers |
| `business.md`, `product.md`, `marketing.md`, `sales.md` | Research and plans |

## Rebuild the deck
1. Change numbers in `investor_model.py`, then run `python build_docs.py --sheet`.
2. Open `investor/06_investor_model.xlsx` in Excel and save it, so the formulas are worked out.
3. Run `python build_deck.py`. It stops if a number on a slide has no source.

This needs `pip install python-pptx python-docx openpyxl`.

## Good to know
- Prices, laws and web links were read in late December 2026. Check them again.
- The game design tested in these papers used a different and larger set of funds than `get_data.py`. Your numbers will not match the papers. The original strategy code is not in this repository.
- Some papers mention files that are not here, such as the forward test log and the phone app.
- The game design failed its own strict test. The papers say so, and you should too.
