

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from services.ingestion import parse_execution_report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract execution rows and screenshots locally."
    )
    parser.add_argument("report", type=Path)
    args = parser.parse_args()

    steps, screenshots = parse_execution_report(args.report)

    output = PROJECT_ROOT / "storage" / "extracted" / uuid4().hex
    output.mkdir(parents=True, exist_ok=False)

    for relative_path, image in screenshots.items():
        destination = output / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(image)

    manifest = {
        "source_filename": args.report.name,
        "step_count": len(steps),
        "screenshot_count": len(screenshots),
        "steps": steps,
    }

    # Write the manifest last; a folder without it is incomplete.
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Execution rows extracted: {len(steps)}")
    print(f"Screenshots extracted: {len(screenshots)}")
    print(f"Rows with screenshots: {sum(bool(s['screenshots']) for s in steps)}")
    print(f"Output directory: {output}")


if __name__ == "__main__":
    main()