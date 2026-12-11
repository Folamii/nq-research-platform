import glob

import pandas as pd

files = glob.glob("archive_sample/**/*.parquet", recursive=True)
files += glob.glob("archive_sample/**/*.csv", recursive=True)

print("Files found:", len(files))

for path in files[:40]:
    print()
    print(path)
    if path.endswith(".parquet"):
        table = pd.read_parquet(path)
    else:
        table = pd.read_csv(path, nrows=2000)
    print("  rows read:", len(table))
    print("  columns:", list(table.columns))
    print("  index:", table.index.name, "| first:", table.index[0], "| last:", table.index[-1])
    print(table.head(2).to_string())