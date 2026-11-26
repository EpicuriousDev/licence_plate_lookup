#License plate lookup using the Dutch RDW database.
#License plate is referred to as lp in variables.
import requests as r
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import argparse
from datetime import datetime, date

console = Console()

def _normalize_plate(input: str) -> str:
    """Normalizes plate string as a string with uppercase letters joined without dashes.
    params: input str
    returns: lp str"""
    lp_uppercase = input.upper()
    lp = lp_uppercase.replace("-", "").replace(" ", "")
    return lp

def _fetch(lp_normalized: str) -> dict | None:
    """Fetches data on a plate string
    params: lp_normalized str
    returns: dictionary with vehicle data or None"""
    lookup = r.get("https://opendata.rdw.nl/resource/m9d7-ebf2.json", params = {"kenteken": f"{lp_normalized}"}, timeout=10)
    lookup.raise_for_status()
    vehicle = lookup.json()
    if not vehicle:
        return None
    return vehicle[0]

def _showcase(vehicle: dict) -> None:
    """Showcases car in CLI
    params: vehicle dict """
    if bool(vehicle) == False:
        console.print("This vehicle doesn't appear in the RDW database. Did you type the license plate correctly?")
        return
    console.print(f"[bold]{vehicle.get("merk", "?")} {vehicle.get("handelsbenaming", "?")}[/]")

    apk_raw = vehicle.get("vervaldatum_apk")
    if(apk_raw):
        parsed_date = _dateparser(f"{vehicle.get("vervaldatum_apk", "?")}")
        current_date = date.today()

        if parsed_date > current_date:
            console.print(f"[green]This vehicle has a valid APK for another {(parsed_date - current_date).days} days.[/]")
        elif parsed_date < current_date:
            console.print(f"[bold][red]This vehicle hasn't had a valid APK since {parsed_date}.[/]")
        else:
            console.print(f"[yellow]This vehicle's APK expires today.[/]")
    else:
        console.print(f"[bold][red]No APK registered for this vehicle.")

    price = vehicle.get("catalogusprijs")
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="dim")      
    grid.add_column()                 
    grid.add_row("Type", f"{vehicle.get("voertuigsoort", "?")} - {vehicle.get("inrichting", "?")}")
    grid.add_row("Colour", f"{vehicle.get("eerste_kleur", "?")}")

    if price:
        grid.add_row("Price (new)", f"€{int(price):,}".replace(",", "."))

    today = date.today()

    if vehicle.get("datum_eerste_toelating"):
        first = _dateparser(vehicle["datum_eerste_toelating"])
        grid.add_row("First registered", f"{first:%d %b %Y} ({(today - first).days // 365} years ago)")
    if vehicle.get("datum_tenaamstelling"):
        owner = _dateparser(vehicle["datum_tenaamstelling"])
        grid.add_row("Current owner since", f"{owner:%d %b %Y} ({(today - owner).days // 365} years)")
    console.print(Panel(grid, title=f"[black on yellow] {vehicle.get("kenteken", "?")}[/]", expand=False))

def _dateparser(date_apk: str):
    """Handles the date parsing.
    params: date str
    returns: parsed_date"""
    date_apk = datetime.strptime(f"{date_apk}", "%Y%m%d").date()
    return date_apk
def main():
    """Main function that handles everything the CLI"""
    parser = argparse.ArgumentParser(description="Look up a Dutch car through their license plate.")
    _ = parser.add_argument("license_plate", help="Mention a license plate as an arugment to look it up.")
    args = parser.parse_args()
    plate = _normalize_plate(args.license_plate)

    try:
        with console.status(f"[bold]Looking up {plate}…[/]", spinner="dots"):
            vehicle = _fetch(plate)
    except r.RequestException:
        console.print("[red]Couldn't reach the RDW database. Check your connection and try again.[/]")
        return

    if vehicle is None:
        console.print("[red]No car found for that plate.[/]")
    else:
        _showcase(vehicle)

if __name__ == "__main__":
    main()