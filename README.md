# async-api-collector

A small script I use when I have a list of JSON api urls and I want the same fields from all of them in one csv file. It fetches the urls at the same time instead of one by one so a long list finishes much faster.

Only the Python standard library is used. There is nothing to install.

## How to use

Put one url per line in a text file. Lines starting with # are ignored. Then run:

```bash
python3 collect.py urls.txt --fields id,userId,title --out output.csv
```

The fields option is the list of keys to keep from each response. Every row also gets a source_url column so I can see where it came from.

Some endpoints return one object and some return a list of objects. Both work. A list response becomes one row per item in the list.

## Options

- `--limit` sets how many requests run at the same time. The default is 8.
- `--timeout` sets the timeout in seconds for one request. The default is 15.
- `--retries` sets how many times a failed url is tried again. The default is 2.

A url that still fails after the retries is printed and skipped. The rest of the rows are still saved.

Nested values like an address object are saved as json text in the cell so nothing is lost.

## Sample

The urls.txt file in this repo has 5 sample post urls and sample_output.csv is the result of running the command above on them.

Only use it on public apis and respect the rate limits of the site you are calling.
