#!/usr/bin/env python3
"""Validates rates.json with the SAME rules the app uses (core/RatesFeed.kt). Exit 1 on any error.
The app drops invalid entries silently, so this check is what tells the maintainer about a typo."""
import csv, json, re, sys, datetime

MAX_BYTES, MIN_C, MAX_C, MAX_SOURCE, MAX_AGE = 64 * 1024, 100, 6000, 120, 12
raw = open("rates.json", "rb").read()
errors = []
if len(raw) > MAX_BYTES:
    errors.append(f"rates.json is {len(raw)} bytes (max {MAX_BYTES})")
doc = json.loads(raw)
codes = {r["code"] for r in csv.DictReader(open("utilities.csv", encoding="utf-8"))}
if doc.get("schema") != 1:
    errors.append("schema must be 1")
today = datetime.date.today()
now = today.year * 12 + today.month - 1
seen = {}
for i, e in enumerate(doc.get("rates", [])):
    where = f"rates[{i}] ({e.get('code')})"
    code = str(e.get("code", "")).strip().upper()
    if code not in codes:
        errors.append(f"{where}: unknown code (see utilities.csv)")
    per = str(e.get("perKwh", "")).strip()
    if not re.fullmatch(r"\d{1,2}(\.\d{1,4})?", per):
        errors.append(f"{where}: perKwh must look like 13.48 or 13.4812")
    else:
        c = round(float(per) * 100)
        if not MIN_C <= c <= MAX_C:
            errors.append(f"{where}: perKwh out of range 1.00..60.00")
    period = str(e.get("period", ""))
    m = re.fullmatch(r"(\d{4})-(\d{2})", period)
    if not m or not 1 <= int(m.group(2)) <= 12:
        errors.append(f"{where}: period must be YYYY-MM")
    else:
        p = int(m.group(1)) * 12 + int(m.group(2)) - 1
        if p > now + 1: errors.append(f"{where}: period is in the future")
        if p + MAX_AGE < now: errors.append(f"{where}: period older than {MAX_AGE} months (the app ignores it)")
    src = str(e.get("source", "")).strip()
    if not src or len(src) > MAX_SOURCE:
        errors.append(f"{where}: source is required (max {MAX_SOURCE} chars)")
    if (code, period) in seen:
        errors.append(f"{where}: duplicate of rates[{seen[(code, period)]}]")
    seen[(code, period)] = i
for err in errors:
    print(f"::error file=rates.json::{err}")
print(f"{len(doc.get('rates', []))} entries, {len(errors)} errors")
sys.exit(1 if errors else 0)
