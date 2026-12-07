# research-terminal

A local, private research dashboard in the spirit of a trader's terminal: command bar, watchlist, daily chart, Finnhub quote / profile / news, and SEC EDGAR filing links. Small Flask app, one HTML template, no database.

> Built with Claude.

For personal research only. No exchange redistribution or professional use is intended; check each provider's current terms and data entitlements yourself. This is an MVP, not a trading platform or an exhaustive screener.

## Run
1. Python 3.10+ and `pip install -r requirements.txt`.
2. Set your own keys as environment variables (see `.env.example`; the app reads the environment and does not load a `.env` file):
   - `FINNHUB_API_KEY`: your Finnhub API key (quotes, profile, news).
   - `SEC_USER_AGENT`: a descriptive value with your real contact email, required by the SEC's fair-access policy (e.g. `"My Research you@example.com"`).
   - `PORT` (optional, default 5000).
   - macOS/Linux: `export FINNHUB_API_KEY=...; export SEC_USER_AGENT="My Research you@example.com"`
   - Windows PowerShell: `$env:FINNHUB_API_KEY="..."; $env:SEC_USER_AGENT="My Research you@example.com"`
3. `python app.py`, then open http://127.0.0.1:5000

Never paste keys into the browser.

## Use
Type a ticker, `/news TICKER`, or `/filings TICKER`. The watchlist persists in the browser's localStorage. The chart uses delayed daily Stooq history and works without a Finnhub key. The chart library loads from a CDN, so internet access is required.

If Stooq answers with a browser-check page instead of CSV, the daily chart will show an error rather than a line. The SEC company list uses hyphenated class-share tickers (`BRK-B`); the app also accepts the dotted form (`BRK.B`) when looking up filings.

Do not expose this development server to the public internet. Add authentication and production hosting controls before any remote access.

## License
MIT
