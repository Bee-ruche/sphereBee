"""Which rows of bee/judge/records.tsv the table has moved past. Run by hand; neither the judge nor a workflow uses it.

  python3 -I -B bee/check_table.py [<a saved copy of the front page>]

It reads the front page of https://spherical-codes.org/ (one GET), the page the site's robots.txt leaves open to any
client; not the plain table. A case's value is the least cosine listed for as many or more points in as many or fewer
dimensions. It changes nothing."""

import os
import re
import sys
import urllib.request
from decimal import Decimal

PAGE = "https://spherical-codes.org/"


def main(argv):
    if len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            page = f.read()
    else:
        request = urllib.request.Request(PAGE, headers={"User-Agent": "records-check/1.0"})
        with urllib.request.urlopen(request, timeout=60) as answer:
            page = answer.read().decode("utf-8")
    listed = [(int(d), int(n), Decimal(v)) for d, n, v in re.findall(r'href="/code/(\d+)/(\d+)">(-?[0-9.]+)<', page)]
    if len(listed) < 10000:
        sys.exit(f"only {len(listed)} entries read: the page is not the table, or its form has changed")
    moved = total = 0
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "judge", "records.tsv"), encoding="ascii") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            d, n, record = line.split("\t")[:3]
            d, n, record = int(d), int(n), Decimal(record) / 10 ** 12
            values = [v for d2, n2, v in listed if d2 <= d and n2 >= n]
            total += 1
            if not values:
                print(f"d{d}/n{n}: no entry read")
            elif min(values) < record:
                moved += 1
                print(f"d{d}/n{n}: the record here {record:.12f}, the table now {min(values):.12f}")
    print(f"{moved} of {total} rows moved past")


if __name__ == "__main__":
    main(sys.argv)
