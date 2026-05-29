#!/usr/bin/env python3
"""
DEX Price Monitor — Fetch real-time token prices from Uniswap V2/V3 via The Graph.

Usage:
    python monitor.py <token_address> [token_address2 ...]
    python monitor.py 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2
    python monitor.py --protocol v2 0x... 0x...
"""

import argparse
import os
import sys
from datetime import datetime, timezone
from typing import Optional

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

load_dotenv()

console = Console()

# ─── Subgraph endpoints ───────────────────────────────────────────────────────

SUBGRAPH_URLS = {
    "v2": "https://gateway.thegraph.com/api/{api_key}/subgraphs/id/0x0e4831319a54089947247305fdf40d0698596a39-0",
    "v3": "https://gateway.thegraph.com/api/{api_key}/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV",
}

# Public Uniswap subgraph endpoints (no API key required, lower rate limits)
PUBLIC_SUBGRAPH_URLS = {
    "v2": "https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v2",
    "v3": "https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v3",
}


def get_subgraph_url(protocol: str) -> str:
    """Return the subgraph URL, preferring gateway (API key) when available."""
    api_key = os.getenv("THE_GRAPH_API_KEY", "").strip()
    if api_key and api_key != "your_key_here":
        return SUBGRAPH_URLS[protocol].format(api_key=api_key)
    return PUBLIC_SUBGRAPH_URLS[protocol]


# ─── GraphQL helpers ──────────────────────────────────────────────────────────

def _post_query(url: str, query: str, variables: dict) -> dict:
    """Execute a GraphQL query and return the response JSON."""
    resp = requests.post(url, json={"query": query, "variables": variables}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]


# ─── Uniswap V3 queries ───────────────────────────────────────────────────────

def fetch_token_v3(address: str) -> Optional[dict]:
    """Fetch token data from the Uniswap V3 subgraph."""
    url = get_subgraph_url("v3")
    query = """
    query ($id: ID!) {
      token(id: $id) {
        id
        name
        symbol
        decimals
        derivedETH
        volume
        totalValueLocked
        txCount
        tokenDayData(first: 2, orderBy: date, orderDirection: desc) {
          date
          priceUSD
          volume
          totalValueLockedUSD
        }
      }
      bundle(id: "1") {
        ethPriceUSD
      }
    }
    """
    data = _post_query(url, query, {"id": address.lower()})
    token = data.get("token")
    bundle = data.get("bundle")

    if not token:
        return None

    eth_price = float(bundle["ethPriceUSD"]) if bundle else 0.0
    derived_eth = float(token.get("derivedETH", 0))
    price_usd = derived_eth * eth_price

    day_data = token.get("tokenDayData", [])
    prev_price = None
    volume_24h = 0.0
    liquidity = 0.0

    if len(day_data) >= 1:
        volume_24h = float(day_data[0].get("volume", 0))
        liquidity = float(day_data[0].get("totalValueLockedUSD", 0))
    if len(day_data) >= 2:
        prev_price = float(day_data[1].get("priceUSD", 0))

    change_24h = None
    if prev_price and prev_price > 0:
        change_24h = ((price_usd - prev_price) / prev_price) * 100

    return {
        "name": token.get("name", "Unknown"),
        "symbol": token.get("symbol", "???"),
        "address": address,
        "price": price_usd,
        "change_24h": change_24h,
        "volume_24h": volume_24h,
        "liquidity": liquidity,
        "tx_count": int(token.get("txCount", 0)),
        "protocol": "V3",
    }


# ─── Uniswap V2 queries ───────────────────────────────────────────────────────

def fetch_token_v2(address: str) -> Optional[dict]:
    """Fetch token data from the Uniswap V2 subgraph."""
    url = get_subgraph_url("v2")
    query = """
    query ($id: ID!) {
      token(id: $id) {
        id
        name
        symbol
        decimals
        derivedETH
        tradeVolume
        totalLiquidity
        txCount
        tokenDayData(first: 2, orderBy: date, orderDirection: desc) {
          date
          priceUSD
          dailyVolumeUSD
          totalLiquidityUSD
        }
      }
      bundle(id: "1") {
        ethPrice
      }
    }
    """
    data = _post_query(url, query, {"id": address.lower()})
    token = data.get("token")
    bundle = data.get("bundle")

    if not token:
        return None

    eth_price = float(bundle["ethPrice"]) if bundle else 0.0
    derived_eth = float(token.get("derivedETH", 0))
    price_usd = derived_eth * eth_price

    day_data = token.get("tokenDayData", [])
    prev_price = None
    volume_24h = 0.0
    liquidity = 0.0

    if len(day_data) >= 1:
        volume_24h = float(day_data[0].get("dailyVolumeUSD", 0))
        liquidity = float(day_data[0].get("totalLiquidityUSD", 0))
    if len(day_data) >= 2:
        prev_price = float(day_data[1].get("priceUSD", 0))

    change_24h = None
    if prev_price and prev_price > 0:
        change_24h = ((price_usd - prev_price) / prev_price) * 100

    return {
        "name": token.get("name", "Unknown"),
        "symbol": token.get("symbol", "???"),
        "address": address,
        "price": price_usd,
        "change_24h": change_24h,
        "volume_24h": volume_24h,
        "liquidity": liquidity,
        "tx_count": int(token.get("txCount", 0)),
        "protocol": "V2",
    }


# ─── Unified fetch ─────────────────────────────────────────────────────────────

def fetch_token(address: str, protocol: str = "v3") -> Optional[dict]:
    """Fetch token data from the specified protocol."""
    if protocol == "v2":
        return fetch_token_v2(address)
    return fetch_token_v3(address)


# ─── Display ───────────────────────────────────────────────────────────────────

def format_number(n: float) -> str:
    """Format large numbers with K/M/B suffixes."""
    if abs(n) >= 1_000_000_000:
        return f"${n / 1_000_000_000:,.2f}B"
    if abs(n) >= 1_000_000:
        return f"${n / 1_000_000:,.2f}M"
    if abs(n) >= 1_000:
        return f"${n / 1_000:,.2f}K"
    return f"${n:,.2f}"


def format_price(n: float) -> str:
    """Format token price with appropriate decimal places."""
    if n == 0:
        return "$0.00"
    if n < 0.000001:
        return f"${n:.10f}"
    if n < 0.01:
        return f"${n:.8f}"
    if n < 1:
        return f"${n:.6f}"
    if n < 1000:
        return f"${n:.4f}"
    return f"${n:,.2f}"


def format_change(change: Optional[float]) -> str:
    """Format 24h price change with color hints."""
    if change is None:
        return "N/A"
    sign = "+" if change >= 0 else ""
    return f"{sign}{change:.2f}%"


def build_table(tokens: list[dict], protocol: str) -> Table:
    """Build a rich Table for the token data."""
    table = Table(
        title=f"DEX Price Monitor — Uniswap {protocol.upper()}",
        title_style="bold cyan",
        show_lines=True,
        header_style="bold magenta",
        border_style="dim",
    )
    table.add_column("Token", style="bold white", min_width=10)
    table.add_column("Symbol", style="cyan", justify="center")
    table.add_column("Price", style="green", justify="right")
    table.add_column("24h Δ", justify="right")
    table.add_column("Volume 24h", style="yellow", justify="right")
    table.add_column("Liquidity", style="blue", justify="right")
    table.add_column("Txns", justify="right")

    for t in tokens:
        change_text = format_change(t["change_24h"])
        if t["change_24h"] is not None:
            if t["change_24h"] >= 0:
                change_text = f"[green]{change_text}[/green]"
            else:
                change_text = f"[red]{change_text}[/red]"

        table.add_row(
            t["name"][:20],
            t["symbol"],
            format_price(t["price"]),
            change_text,
            format_number(t["volume_24h"]),
            format_number(t["liquidity"]),
            f"{t['tx_count']:,}",
        )

    return table


def print_address_panel(address: str, name: str = None):
    """Print a compact info line for an address lookup."""
    label = f" ({name})" if name else ""
    console.print(f"  [dim]→[/dim] {address[:10]}...{address[-6:]}{label}")


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Monitor DEX token prices via The Graph (Uniswap V2/V3).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python monitor.py 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2
  python monitor.py 0x... 0x... 0x...
  python monitor.py --protocol v2 0x6B175474E89094C44Da98b954EedeAC495271d0F
        """,
    )
    parser.add_argument(
        "addresses",
        nargs="+",
        help="One or more token contract addresses (checksum not required)",
    )
    parser.add_argument(
        "--protocol",
        "-p",
        choices=["v2", "v3"],
        default=os.getenv("DEFAULT_PROTOCOL", "v3"),
        help="Uniswap protocol version (default: v3)",
    )

    args = parser.parse_args()
    protocol = args.protocol

    console.print()
    console.print(
        Panel(
            f"[bold]Fetching {len(args.addresses)} token(s) from Uniswap {protocol.upper()}[/bold]\n"
            f"[dim]{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S UTC}[/dim]",
            border_style="cyan",
        )
    )

    tokens = []
    failed = []

    for addr in args.addresses:
        addr = addr.strip()
        if not addr.startswith("0x") or len(addr) != 42:
            console.print(f"  [red]✗[/red] Invalid address format: {addr}")
            failed.append(addr)
            continue

        try:
            console.print(f"  [cyan]⟳[/cyan] Querying {addr[:10]}...{addr[-6:]}")
            result = fetch_token(addr, protocol)
            if result:
                tokens.append(result)
                console.print(f"    [green]✓[/green] {result['symbol']} — {result['name']}")
            else:
                console.print(f"    [yellow]⚠[/yellow] Token not found in subgraph")
                failed.append(addr)
        except requests.exceptions.RequestException as e:
            console.print(f"    [red]✗[/red] Network error: {e}")
            failed.append(addr)
        except RuntimeError as e:
            console.print(f"    [red]✗[/red] Query error: {e}")
            failed.append(addr)

    console.print()

    if tokens:
        table = build_table(tokens, protocol)
        console.print(table)
        console.print()

    if failed:
        console.print(f"[yellow]⚠ {len(failed)} address(es) could not be resolved.[/yellow]")
        console.print("[dim]  Tip: Make sure the address is a valid ERC-20 token on Ethereum mainnet.[/dim]")
        console.print()

    return 0 if tokens else 1


if __name__ == "__main__":
    sys.exit(main())
