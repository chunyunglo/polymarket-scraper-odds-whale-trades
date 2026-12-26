# Polymarket Scraper: Odds, Whale Trades & Leaderboard

This Polymarket scraper (also: Polymarket API data, prediction market odds data, Polymarket whale tracker) returns live market odds, large whale trades and trader leaderboards as clean JSON rows. One call costs **$0.005**.

It reads Polymarket's free public read-only APIs (Gamma and Data API). No login, no API key and no code needed.

## What you can get

### Market odds (Polymarket odds API)
Current prices, implied probability of the leading outcome, volume, liquidity and end date of active markets. Search by words in the market question, or leave empty to get the highest-volume markets.

### Whale trades (Polymarket whale tracker)
Recent trades whose value is above your USD threshold, with side, outcome, price, shares, value, market and transaction hash. Wallet addresses and trader names are intentionally not returned.

### Leaderboard export
Top traders by profit (PNL) or volume (VOL) for the last day, week, month or all time, returning the public leaderboard username, rank, profit and volume.

## Input example

```json
{
  "mode": "marketOdds",
  "query": "bitcoin",
  "limit": 10
}
```

Fields: `mode` (marketOdds, whaleTrades, leaderboard), `query` (marketOdds only, max 200 chars), `limit` (1-100), `minTradeUsd` (100-10,000,000, whaleTrades only), `leaderboardPeriod` (DAY, WEEK, MONTH, ALL), `leaderboardOrderBy` (PNL, VOL), `offlineData` (advanced: JSON array of API objects to parse instead of calling the API).

## Output example

```json
{
  "status": "ok",
  "question": "Will Bitcoin hit $200k in 2026?",
  "slug": "will-bitcoin-hit-200k-in-2026",
  "url": "https://polymarket.com/market/will-bitcoin-hit-200k-in-2026",
  "outcomes": ["Yes", "No"],
  "prices": [0.1, 0.9],
  "leadingOutcome": "No",
  "leadingProbabilityPct": 90.0,
  "volumeUsd": 5000000.0,
  "liquidityUsd": 120000.0,
  "endDate": "2026-12-31T00:00:00Z",
  "closed": false
}
```

Every row has a `status` field: `ok`, `not_found` (nothing matched) or `error` (the Polymarket API call failed). Invalid input is rejected with a clear message.

## Pricing

$0.005 per call (one run returns up to 100 rows).

## Limits

- Maximum 100 rows per call; marketOdds search looks at the 500 highest-volume active markets.
- Data is as fresh as Polymarket's public APIs; prices are probabilities between 0 and 1.
- If Polymarket rate-limits or blocks the request, you get a `status: error` row; the tool does not retry or work around limits.
- Not financial advice.

## For AI agents (MCP)

Call this Actor through Apify's MCP server. Copy-paste input:

```json
{"mode": "whaleTrades", "minTradeUsd": 10000, "limit": 10}
```

One call does one complete job and costs $0.005. Always check the `status` field of each row: `ok`, `not_found` or `error`. Field names are camelCase and stable.

## Credits

Data comes from Polymarket's public APIs (gamma-api.polymarket.com and data-api.polymarket.com). This tool is not affiliated with or endorsed by Polymarket. No third-party library code is used besides `requests` (Apache-2.0). Please respect Polymarket's terms of use.


---
**Hosted version:** [Apify Store](https://apify.com/chun_yung_lo/polymarket-scraper-odds-whale-trades) · **Docs:** [https://chunyunglo.github.io/afw-tools/polymarket-scraper-odds-whale-trades/](https://chunyunglo.github.io/afw-tools/polymarket-scraper-odds-whale-trades/)
