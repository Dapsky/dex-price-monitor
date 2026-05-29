#!/usr/bin/env python3
"""
DEX Price Alert — Monitor a token and alert when price crosses a threshold.

Usage:
    python price_alert.py <token_address> --above 2000
    python price_alert.py <token_address> --below 1500
    python price_alert.py <token_address> --above 2000 --below 1800 --interval 60
"""

import argparse
import os
import sys
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.table import Table

from monitor import fetch_token, format_price, format_change, format_number

load_dotenv()
console = Console()


def build_status_table(token: dict, above: float, below: float) -> Table:
    """Build a live status table showing current price and thresholds."""
    table = Table(show_header=False, border_style="dim", pad_edge=False)
    table.add_column("Key", style="bold")
    table.add_column("Value")

    table.add_row("Token", f"{token['symbol']} — {token['name']}")
    table.add_row("Price", f"[green]{format_price(token['price'])}[/green]")

    if token["change_24h"] is not None:
        color = "green" if token["change_24h"] >= 0 else "red"
        table.add_row("24h Change", f"[{color}]{format_change(token['change_24h'])}[/{color}]")

    table.add_row("Volume 24h", format_number(token["volume_24h"]))

    if above:
        table.add_row("Alert Above", f"[yellow]{format_price(above)}[/yellow]")
    if below:
        table.add_row("Alert Below", f"[yellow]{format_price(below)}[/yellow]")

    return table


def check_alerts(token: dict, above: float, below: float) -> list[str]:
    """Check if price has crossed any thresholds. Returns list of alert messages."""
    alerts = []
    price = token["price"]

    if above and price >= above:
        alerts.append(
            f"🔔 PRICE ALERT: {token['symbol']} is at {format_price(price)} "
            f"(above threshold {format_price(above)})"
        )

    if below and price <= below:
        alerts.append(
            f"🔔 PRICE ALERT: {token['symbol']} is at {format_price(price)} "
            f"(below threshold {format_price(below)})"
        )

    return alerts


def main():
    parser = argparse.ArgumentParser(
        description="Monitor a DEX token price and alert when it crosses a threshold.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python price_alert.py 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2 --above 4000
  python price_alert.py 0x... --below 100 --interval 120
  python price_alert.py 0x... --above 100 --below 90
        """,
    )
    parser.add_argument("address", help="Token contract address")
    parser.add_argument("--above", type=float, default=None, help="Alert when price goes above this value (USD)")
    parser.add_argument("--below", type=float, default=None, help="Alert when price goes below this value (USD)")
    parser.add_argument("--interval", "-i", type=int, default=30, help="Check interval in seconds (default: 30)")
    parser.add_argument("--protocol", "-p", choices=["v2", "v3"], default=os.getenv("DEFAULT_PROTOCOL", "v3"),
                        help="Uniswap protocol version (default: v3)")
    parser.add_argument("--once", action="store_true", help="Check once and exit (no loop)")

    args = parser.parse_args()

    if not args.above and not args.below:
        console.print("[red]Error: At least one of --above or --below is required.[/red]")
        sys.exit(1)

    address = args.address.strip()

    console.print()
    console.print(
        Panel(
            f"[bold]Price Alert Monitor[/bold]\n"
            f"Token: [cyan]{address[:10]}...{address[-6:]}[/cyan]\n"
            f"Protocol: Uniswap {args.protocol.upper()}\n"
            f"Thresholds: {'above ' + format_price(args.above) if args.above else ''}"
            f"{'  ' if args.above and args.below else ''}"
            f"{'below ' + format_price(args.below) if args.below else ''}\n"
            f"Check interval: {args.interval}s",
            border_style="yellow",
        )
    )
    console.print()

    triggered = set()

    while True:
        try:
            token = fetch_token(address, args.protocol)
            if not token:
                console.print(f"[red]Token not found: {address}[/red]")
                if args.once:
                    sys.exit(1)
                time.sleep(args.interval)
                continue

            now = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
            status = build_status_table(token, args.above or 0, args.below or 0)

            console.print(f"[dim]{now}[/dim]")
            console.print(status)

            alerts = check_alerts(token, args.above or 0, args.below or 0)
            for alert in alerts:
                alert_key = alert.split("(above")[0].split("(below")[0].strip()
                if alert_key not in triggered:
                    console.print(f"\n[bold red]{alert}[/bold red]\n")
                    triggered.add(alert_key)

            if args.once:
                break

            console.print(f"[dim]Next check in {args.interval}s... (Ctrl+C to stop)[/dim]\n")
            time.sleep(args.interval)

        except KeyboardInterrupt:
            console.print("\n[dim]Alert monitor stopped.[/dim]")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            if args.once:
                sys.exit(1)
            console.print(f"[dim]Retrying in {args.interval}s...[/dim]")
            time.sleep(args.interval)

    return 0


if __name__ == "__main__":
    sys.exit(main())
