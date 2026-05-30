# 🔍 DEX Price Monitor

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![The Graph](https://img.shields.io/badge/Data_Source-The_Graph-purple.svg)](https://thegraph.com/)
[![Uniswap](https://img.shields.io/badge/DEX-Uniswap_V2_%2F_V3-pink.svg)](https://uniswap.org/)

Real-time DEX token price monitoring powered by [The Graph](https://thegraph.com/) protocol. Fetch prices, 24h changes, volume, and liquidity from **Uniswap V2** and **V3** — right from your terminal.

---

## ✨ Features

- **Multi-token queries** — check several tokens in a single command
- **Uniswap V2 & V3** support — switch with a simple `--protocol` flag
- **Rich terminal output** — clean, color-coded tables via [Rich](https://github.com/Textualize/rich)
- **Price alerts** — get notified when a token crosses a price threshold
- **24h metrics** — price change, trading volume, and liquidity data
- **The Graph Gateway** — optional API key for higher rate limits
- **Zero config** — works out of the box with public endpoints

---

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/dex-price-monitor.git
cd dex-price-monitor

# Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# (Optional) Set up your Graph API key for higher rate limits
cp .env.example .env
# Edit .env and add your API key from https://thegraph.com/studio/
```

---

## 🚀 Usage

### Monitor Token Prices

```bash
# Single token (default: Uniswap V3)
python monitor.py 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2

# Multiple tokens at once
python monitor.py \
  0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2 \
  0x6B175474E89094C44Da98b954EedeAC495271d0F \
  0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48

# Use Uniswap V2 instead
python monitor.py --protocol v2 0x6B175474E89094C44Da98b954EedeAC495271d0F
```

**Example output:**

```
  DEX Price Monitor — Uniswap V3
┌──────────┬────────┬─────────────┬─────────┬────────────┬───────────┬──────────┐
│ Token    │ Symbol │       Price │   24h Δ │ Volume 24h │ Liquidity │     Txns │
├──────────┼────────┼─────────────┼─────────┼────────────┼───────────┼──────────┤
│ Wrapped  │  WETH  │ $3,842.5600 │  +2.34% │     $1.25B │   $4.12B  │ 1,234,567│
│ Ether    │        │             │         │            │           │          │
└──────────┴────────┴─────────────┴─────────┴────────────┴───────────┴──────────┘
```

### Price Alerts

```bash
# Alert when ETH goes above $4,000
python price_alert.py 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2 --above 4000

# Alert when DAI drops below $0.99
python price_alert.py 0x6B175474E89094C44Da98b954EedeAC495271d0F --below 0.99

# Both thresholds with custom check interval (in seconds)
python price_alert.py 0x... --above 2000 --below 1800 --interval 60

# Single check (no loop)
python price_alert.py 0x... --above 4000 --once
```

---

## 🌐 How The Graph Works

[The Graph](https://thegraph.com/) is an indexing protocol for querying blockchain data. Instead of running expensive calls against Ethereum nodes, The Graph maintains **subgraphs** — pre-indexed, queryable datasets built from on-chain events.

### The Data Pipeline

```
  Ethereum Blockchain
         │
         ▼
  ┌─────────────┐
  │  Subgraph    │  ← Indexes events (Swap, Mint, Burn, etc.)
  │  Indexer     │
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │  GraphQL     │  ← Structured, queryable API
  │  Endpoint    │
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │  This tool   │  ← Fetches & displays token data
  │  (monitor)   │
  └─────────────┘
```

1. **Indexers** listen for on-chain events (trades, liquidity changes, etc.)
2. The data is organized into entities (tokens, pairs, day data) in a **subgraph**
3. You query the subgraph via a **GraphQL API** — fast, structured, and reliable
4. This tool sends GraphQL queries and formats the results for your terminal

### Public vs. Gateway Endpoints

| Endpoint | Rate Limit | API Key Required |
|----------|-----------|-----------------|
| Public (`api.thegraph.com`) | Limited | No |
| Gateway (`gateway.thegraph.com`) | Higher | Yes |

Get a free API key at [The Graph Studio](https://thegraph.com/studio/) and add it to your `.env` file for better reliability.

---

## 🗂 Project Structure

```
dex-price-monitor/
├── monitor.py         # Main price monitoring script
├── price_alert.py     # Price alert monitoring script
├── requirements.txt   # Python dependencies
├── .env.example       # Environment variable template
├── .gitignore         # Git ignore rules
└── README.md          # This file
```

---

## ⚙️ Configuration

Environment variables (set in `.env`):

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `THE_GRAPH_API_KEY` | No | — | API key for The Graph Gateway (higher limits) |
| `DEFAULT_PROTOCOL` | No | `v3` | Default protocol: `v2` or `v3` |

---

## 📝 Common Token Addresses (Ethereum Mainnet)

| Token | Address |
|-------|---------|
| WETH | `0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2` |
| USDC | `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48` |
| USDT | `0xdAC17F958D2ee523a2206206994597C13D831ec7` |
| DAI | `0x6B175474E89094C44Da98b954EedeAC495271d0F` |
| WBTC | `0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599` |
| UNI | `0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984` |
| LINK | `0x514910771AF9Ca656af840dff83E8264EcF986CA` |
| AAVE | `0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9` |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## ⚠️ Disclaimer

This tool is for **informational and educational purposes only**. It does not provide financial advice. Always verify prices on official DEX interfaces before making any trades. Token data accuracy depends on The Graph subgraph indexing.

## Changelog

- v1.0.0: Initial release with core features
