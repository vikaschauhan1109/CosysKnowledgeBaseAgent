import base64
import binascii
import warnings
from pathlib import Path

from bs4 import BeautifulSoup


MAX_REPORT_BYTES = 30 * 1024 * 1024
MAX_IMAGE_BYTES = 8 * 1024 * 1024

IMAGE_TYPES = {
    "data:image/png;base64": (".png", (b"\x89PNG\r\n\x1a\n",)),
    "data:image/jpeg;base64": (".jpg", (b"\xff\xd8\xff",)),
    "data:image/gif;base64": (".gif", (b"GIF87a", b"GIF89a")),
}


def parse_execution_report(
    path: Path,
) -> tuple[list[dict], dict[str, bytes]]:
    if not path.is_file():
        raise FileNotFoundError(f"Report not found: {path}")

    with path.open("rb") as source:
        report = source.read(MAX_REPORT_BYTES + 1)

    if len(report) > MAX_REPORT_BYTES:
        raise ValueError("Report exceeds the 30 MB development limit")

    soup = BeautifulSoup(report, "html.parser")
    steps = []
    screenshots = {}
    matched_tables = 0

    for table_number, table in enumerate(soup.find_all("table"), start=1):
        headings = [
            cell.get_text(" ", strip=True).casefold()
            for cell in table.find_all("th")
            if cell.find_parent("table") is table
        ]

        if headings != ["status", "timestamp", "details"]:
            continue

        matched_tables += 1
        rows = [
            row
            for row in table.find_all("tr")
            if row.find_parent("table") is table
        ]

        for row_number, row in enumerate(rows, start=1):
            cells = row.find_all("td", recursive=False)

            if not cells:
                continue

            if len(cells) != 3:
                raise ValueError(
                    f"Unexpected layout in table {table_number}, "
                    f"row {row_number}: expected 3 cells"
                )

            status_cell, timestamp_cell, details_cell = cells
            step_number = len(steps) + 1
            image_paths = []
            format_warnings = []

            for link in details_cell.find_all("a"):
                href = str(link.get("href", "")).strip()
                label = link.get_text(" ", strip=True).casefold()

                if not href.lower().startswith("data:image/"):
                    if "base64-img" in label:
                        raise ValueError(
                            f"Step {step_number}: screenshot button "
                            "does not contain an embedded image"
                        )
                    continue

                header, separator, encoded = href.partition(",")

                if not separator:
                    raise ValueError(
                        f"Step {step_number}: malformed image data URL "
                        "(missing comma)"
                    )

                declared_header = header.lower()

                if declared_header not in IMAGE_TYPES:
                    raise ValueError(
                        f"Step {step_number}: unsupported screenshot "
                        f"header {header[:100]!r}"
                    )

                encoded = "".join(encoded.split())
                max_encoded_length = 4 * ((MAX_IMAGE_BYTES + 2) // 3)

                if len(encoded) > max_encoded_length:
                    raise ValueError(
                        f"Step {step_number}: screenshot exceeds 8 MB"
                    )

                try:
                    image = base64.b64decode(encoded, validate=True)
                except binascii.Error as exc:
                    raise ValueError(
                        f"Step {step_number}: invalid screenshot base64"
                    ) from exc

                if len(image) > MAX_IMAGE_BYTES:
                    raise ValueError(
                        f"Step {step_number}: screenshot exceeds 8 MB"
                    )

                detected_header = None
                extension = None

                for supported_header, (
                    supported_extension,
                    signatures,
                ) in IMAGE_TYPES.items():
                    if image.startswith(signatures):
                        detected_header = supported_header
                        extension = supported_extension
                        break

                if detected_header is None or extension is None:
                    raise ValueError(
                        f"Step {step_number}: decoded screenshot has "
                        "no recognized PNG, JPEG, or GIF signature"
                    )

                image_number = len(image_paths) + 1
                relative_path = (
                    f"screenshots/step_{step_number:04d}"
                    f"_{image_number:02d}{extension}"
                )

                if detected_header != declared_header:
                    warning_message = (
                        f"Step {step_number}: report declares "
                        f"{declared_header!r}, but the image signature "
                        f"indicates {detected_header!r}. "
                        f"Saving as {extension}."
                    )
                    warnings.warn(
                        warning_message,
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    format_warnings.append(
                        {
                            "screenshot": relative_path,
                            "declared_header": declared_header,
                            "detected_header": detected_header,
                        }
                    )

                screenshots[relative_path] = image
                image_paths.append(relative_path)

                # Preserve the association without indexing the button label.
                link.decompose()

            steps.append(
                {
                    "step_number": step_number,
                    "table_number": table_number,
                    "source_row_number": row_number,
                    "timestamp": timestamp_cell.get_text(" ", strip=True),
                    "status_text": status_cell.get_text(" ", strip=True),
                    "status_icon_classes": [
                        icon.get("class", [])
                        for icon in status_cell.find_all("i")
                    ],
                    "details": details_cell.get_text(" ", strip=True),
                    "screenshots": image_paths,
                    "screenshot_format_warnings": format_warnings,
                }
            )

    if matched_tables == 0:
        raise ValueError("No Status/Timestamp/Details table found")

    if not steps:
        raise ValueError("Execution tables contain no data rows")

    return steps, screenshots