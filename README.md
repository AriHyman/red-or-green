# Red or Green

A daily guessing game about the US stock market, played with **pretend money**. Your whole balance sits in the market. Each day you can add a call on top: Green (up), Red (down) or Big move (1% or more either way). Then the day is revealed and you see whether you beat the market.

This was built for practice. It is a hobby project, not a business, and it was never meant to make money. You are welcome to take it and build on it.

![A result screen](company/investor/img/result.png)

## Run it
You need Python 3.11 or newer.

```
pip install -r requirements.txt
python get_data.py
python play.py
```

`get_data.py` downloads prices from Yahoo and writes `data.json` on your computer. `play.py` opens the game in your browser at http://localhost:8765. Set `RG_PORT` to use another port.

Run the tests with `python -m pytest app/tests`.

## What is in it
| Path | What it is |
|---|---|
| `app/` | The game: FastAPI, SQLite and one HTML page. Balances are kept in whole cents in a ledger |
| `get_data.py` | Builds the daily results for the three calls from public prices |
| `company/` | Practice legal, accounting and pitch papers with placeholders. Read `company/README.md` first |
| `roles/round10.json` | Simulation results that the pitch workbook reads |

## Please read
- **Not investment advice.** The three calls are simple game pieces, not trading strategies anyone should use.
- **The design failed its own test.** With real trading costs, simulated players who are right half the time finished behind the market most of the time.
- **Prices are not included.** Yahoo's data is for personal use. Showing prices to other people needs a licence.
- **Not ready for the public internet.** It has been run on one computer only and has had no outside security review.
- **Real money would change everything.** It would bring in gambling, securities and broker rules. Talk to a lawyer first.
- Much of the code and text was written with an AI tool.

## License
MIT. See [LICENSE](LICENSE).
