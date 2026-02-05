from __future__ import annotations

import datetime as dt
import re

MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def parse_month_yyyy_mm(s: str) -> dt.date:
    if not MONTH_RE.match(s):
        raise ValueError("month must be YYYY-MM")
    year, month = s.split("-")
    y = int(year)
    m = int(month)
    if m < 1 or m > 12:
        raise ValueError("month must be YYYY-MM")
    return dt.date(y, m, 1)


def format_month(d: dt.date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def add_months(d: dt.date, months: int) -> dt.date:
    # d is first day of month
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    return dt.date(y, m, 1)
