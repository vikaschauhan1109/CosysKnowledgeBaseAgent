import argparse
from pathlib import Path

from bs4 import BeautifulSoup


def describe_reference(value: str) -> str:
    value = value.strip()
    lower = value.lower()

    if not value:
        return "empty"
    if lower.startswith("data:image/"):
        return "embedded image data"
    if lower.startswith("javascript:"):
        return "JavaScript reference; not executed"
    if value.startswith("#"):
        return "reference to another HTML element"
    if lower.startswith(("https://", "http://", "//")):
        return "network URL"
    if "base64," in lower:
        return "contains base64 data"

    return f"other value ({len(value)} characters; not printed)"


def inspect_report(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Report not found: {path}")

    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    tables = soup.find_all("table")

    print("REPORT SUMMARY")
    print(f"File size: {path.stat().st_size:,} bytes")
    print(f"Tables: {len(tables)}")
    print(f"Images: {len(soup.find_all('img'))}")

    print("\nTABLE HEADINGS")
    for number, table in enumerate(tables, start=1):
        headings = [
            cell.get_text(" ", strip=True)
            for cell in table.find_all("th")
            if cell.find_parent("table") is table
        ]
        print(f"Table {number}: {headings or '(no headings)'}")

    buttons = [
        element
        for element in soup.find_all(["a", "button"])
        if "base64-img" in element.get_text(" ", strip=True).lower()
    ]

    print(f"\nBASE64-IMG BUTTONS: {len(buttons)}")

    for number, button in enumerate(buttons[:3], start=1):
        print(f"\nButton {number}: <{button.name}>")

        for name, value in button.attrs.items():
            text = " ".join(value) if isinstance(value, list) else str(value)
            print(f"  {name}: {describe_reference(text)}")

        row = button.find_parent("tr")
        if row is not None:
            cells = row.find_all(["td", "th"], recursive=False)
            print(f"  Parent row cell count: {len(cells)}")

    print("\nInspection only: no scripts executed or network requests made.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Inspect report layout and screenshot references locally."
    )
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    inspect_report(args.report)