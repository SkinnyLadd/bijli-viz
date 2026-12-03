"""Download and verify the pinned REWD-P release, then inventory its files."""

import argparse
import hashlib
import json
import shutil
import sys
import zlib
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RECORDED_CSV_COUNTS = {"electricity": 69, "weather": 6}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_structure(path, component):
    with ZipFile(path) as archive:
        damaged = archive.testzip()
        if damaged is not None:
            raise ValueError(f"corrupt archive member: {damaged}")

        if component == "metadata":
            archive.getinfo("[Content_Types].xml")
            workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
            sheets = [sheet.attrib["name"] for sheet in workbook.findall("{*}sheets/{*}sheet")]
            if not sheets:
                raise ValueError("metadata workbook contains no worksheets")
            return {"worksheets": sheets}

        members = sorted(
            member.filename
            for member in archive.infolist()
            if not member.is_dir() and member.filename.lower().endswith(".csv")
        )
        if not members:
            raise ValueError("archive contains no CSV members")
        return {"csv_count": len(members), "csv_members": members}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_file(path, component, source):
    size = path.stat().st_size
    if size != source["bytes"]:
        raise ValueError(f"expected {source['bytes']} bytes, found {size}")
    if sha256(path) != source["sha256"]:
        raise ValueError("SHA-256 differs from the pinned release")
    return read_structure(path, component)


def download(url, output):
    with urlopen(url, timeout=60) as response:
        shutil.copyfileobj(response, output, length=1024 * 1024)


def fetch_file(destination, component, source):
    print(f"Downloading {destination.name} from {source['url']}", flush=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            dir=destination.parent, suffix=".part", delete=False
        ) as output:
            temporary = Path(output.name)
            download(source["url"], output)
        downloaded_at = utc_now()
        structure = verify_file(temporary, component, source)
        if destination.exists():
            return verify_file(destination, component, source), None
        temporary.replace(destination)
        return structure, downloaded_at
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_inventory(path, sources, differences):
    inventory = {
        "verified_at_utc": utc_now(),
        "sources": sources,
        "inventory_differences": differences,
    }
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as output:
            temporary = Path(output.name)
            json.dump(inventory, output, indent=2)
            output.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def setup(data_dir, local_only):
    lock_path = data_dir / "rewdp_sources.json"
    inventory_path = data_dir / "rewdp_inventory.json"
    raw_dir = data_dir / "raw" / "rewdp"
    sources = json.loads(lock_path.read_text(encoding="utf-8"))
    if not isinstance(sources, dict) or sources.keys() != {"electricity", "weather", "metadata"}:
        raise ValueError("source lock must list electricity, weather, and metadata")
    try:
        previous = json.loads(inventory_path.read_text(encoding="utf-8"))["sources"]
    except (FileNotFoundError, ValueError, KeyError):
        previous = {}

    verified = {}
    differences = []
    for component, source in sources.items():
        destination = raw_dir / source["filename"]
        downloaded_at = None
        try:
            if destination.exists():
                structure = verify_file(destination, component, source)
                earlier = previous.get(component, {})
                if earlier.get("sha256") == source["sha256"]:
                    downloaded_at = earlier.get("downloaded_at_utc")
                print(f"Reused verified local file: {destination.name}")
            elif local_only:
                raise FileNotFoundError(f"place the source file at {destination}")
            else:
                structure, downloaded_at = fetch_file(destination, component, source)
                print(f"Downloaded and verified: {destination.name}")
        except (
            OSError,
            HTTPException,
            ValueError,
            BadZipFile,
            ElementTree.ParseError,
            KeyError,
            RuntimeError,
            EOFError,
            zlib.error,
        ) as error:
            raise ValueError(f"{destination.name}: {error}") from error

        verified[component] = {**source, "downloaded_at_utc": downloaded_at, **structure}
        if "csv_count" in structure:
            observed = structure["csv_count"]
            recorded = RECORDED_CSV_COUNTS[component]
            print(f"{component}: {observed} CSV members")
            if observed != recorded:
                differences.append(
                    f"{component}: found {observed} CSV members, report records {recorded}"
                )
        else:
            print(f"{component}: {len(structure['worksheets'])} worksheets")

    write_inventory(inventory_path, verified, differences)
    for difference in differences:
        print(f"Inventory difference: {difference}")
    print(f"Wrote inventory: {inventory_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local-only", action="store_true", help="verify local files without downloading"
    )
    args = parser.parse_args()
    try:
        setup(DATA_DIR, args.local_only)
    except (OSError, ValueError) as error:
        print(f"REWD-P setup failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
