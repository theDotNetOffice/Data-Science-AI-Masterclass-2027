"""Get the free sales data for Section 3 and pack it as one small ZIP.

What it does:
1. downloads Online Retail II from the UCI Machine Learning Repository (about 44 MB)
2. turns the Excel file into one CSV file, without changing any value
3. packs the CSV as Online-Retail-Dataset.zip, in the folder of this file

Data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. Licence: CC BY 4.0.
"""
import csv
import io
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import openpyxl

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
HERE = Path(__file__).parent
SOURCE = HERE / "online_retail_ii_original.zip"
RESULT = HERE / "Online-Retail-Dataset.zip"
EXPECTED = 1_067_371
CREDIT = """Online Retail II
Real sales of a UK online gift shop, December 2009 to December 2011. 1,067,371 rows.

Credit: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
DOI 10.24432/C5CG6D. Licence: Creative Commons Attribution 4.0 International (CC BY 4.0).

Change made for this course: the two sheets of the Excel file were saved one after the other
in one CSV file. No value was changed.
"""


def download():
    if SOURCE.exists() and zipfile.is_zipfile(SOURCE):
        print("The original file is already here, no download needed.")
        return
    print("Downloading the original file (about 44 MB) ...")
    part = SOURCE.with_suffix(".part")
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as web, open(part, "wb") as file:
        size = shown = 0
        while block := web.read(1 << 20):
            file.write(block)
            size += len(block)
            if size - shown >= 10 << 20:
                shown = size
                print(f"  {size >> 20} MB")
    if not zipfile.is_zipfile(part):
        raise SystemExit("The download is not a ZIP file. Please run this file again.")
    part.replace(SOURCE)


def clean(value):
    """Write whole numbers without .0 and dates without parts of a second. Nothing else changes."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def convert():
    print("Turning Excel into CSV. This takes a few minutes, please wait ...")
    with zipfile.ZipFile(SOURCE) as pack:
        name = next(n for n in pack.namelist() if n.lower().endswith(".xlsx"))
        excel = io.BytesIO(pack.read(name))
    book = openpyxl.load_workbook(excel, read_only=True, data_only=True)
    rows, header = 0, None
    part = RESULT.with_suffix(".part")
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        with pack.open("online_retail_II.csv", "w", force_zip64=True) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
            writer = csv.writer(text)
            for sheet in book.worksheets:
                lines = sheet.iter_rows(values_only=True)
                names = [str(cell).strip() for cell in next(lines) if cell is not None]
                if header is None:
                    header = names
                    writer.writerow(header)
                elif names != header:
                    raise SystemExit(f"The columns of sheet {sheet.title} are different: {names}")
                for line in lines:
                    line = line[: len(header)]
                    if all(cell is None for cell in line):
                        continue
                    writer.writerow([clean(cell) for cell in line])
                    rows += 1
                    if rows % 200_000 == 0:
                        print(f"  {rows:,} rows")
            text.flush()
            text.detach()
        pack.writestr("DATA-CREDIT.txt", CREDIT)
    part.replace(RESULT)
    return header, rows


def main():
    start = time.time()
    download()
    header, rows = convert()
    print()
    print("Columns:", ", ".join(header))
    print(f"Rows: {rows:,}", "OK" if rows == EXPECTED else f"but we expected {EXPECTED:,}")
    print(f"File: {RESULT.name}, {RESULT.stat().st_size / 1024 / 1024:.1f} MB")
    print(f"Time: {time.time() - start:.0f} seconds")
    return 0 if rows == EXPECTED else 1


if __name__ == "__main__":
    sys.exit(main())
