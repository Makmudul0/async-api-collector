import argparse
import asyncio
import csv
import json
import sys
import urllib.request


def fetch(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "async-api-collector"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def clean(value):
    # nested lists and dicts do not fit in one csv cell as they are
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    if value is None:
        return ""
    return value


def rows_from(data, fields, url):
    # some endpoints return one object and some return a list of objects
    items = data if isinstance(data, list) else [data]
    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        row = {field: clean(item.get(field, "")) for field in fields}
        row["source_url"] = url
        rows.append(row)
    return rows


async def fetch_one(url, fields, sem, timeout, retries):
    async with sem:
        last_error = None
        for attempt in range(retries + 1):
            try:
                data = await asyncio.to_thread(fetch, url, timeout)
                return rows_from(data, fields, url)
            except Exception as error:
                last_error = error
                if attempt < retries:
                    await asyncio.sleep(1 + attempt)
        print(f"failed {url}: {last_error}", file=sys.stderr)
        return []


async def collect(urls, fields, limit, timeout, retries):
    sem = asyncio.Semaphore(limit)
    tasks = [fetch_one(url, fields, sem, timeout, retries) for url in urls]
    results = await asyncio.gather(*tasks)
    rows = []
    for part in results:
        rows.extend(part)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Fetch many JSON urls at once and save rows to csv")
    parser.add_argument("urls_file", help="text file with one url per line")
    parser.add_argument("--fields", required=True, help="comma separated field names to keep")
    parser.add_argument("--out", default="output.csv")
    parser.add_argument("--limit", type=int, default=8, help="how many requests at a time")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args()

    with open(args.urls_file, encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    fields = [field.strip() for field in args.fields.split(",") if field.strip()]
    if not urls or not fields:
        print("need at least one url and one field", file=sys.stderr)
        return 2

    rows = asyncio.run(collect(urls, fields, args.limit, args.timeout, args.retries))
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields + ["source_url"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved {len(rows)} rows from {len(urls)} urls to {args.out}")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
