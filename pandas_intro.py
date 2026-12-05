import pandas as pd

# Five made-up one-minute NQ bars (practice data, not real prices)
bars = pd.DataFrame({
    "time":  ["08:30", "08:31", "08:32", "08:33", "08:34"],
    "open":  [21000.00, 21004.25, 21009.50, 21006.00, 21012.75],
    "high":  [21006.00, 21011.00, 21012.00, 21014.50, 21018.00],
    "low":   [20998.50, 21003.00, 21005.25, 21004.75, 21010.00],
    "close": [21004.25, 21009.50, 21006.00, 21012.75, 21016.50],
})

print(bars)

# Add a new column: how big was each bar?
bars["range"] = bars["high"] - bars["low"]
print(bars)

# Opening range: highest high and lowest low of these bars
print("Highest high:", bars["high"].max())
print("Lowest low:", bars["low"].min())

# Keep only the rows where price closed higher than it opened
up_bars = bars[bars["close"] > bars["open"]]
print(up_bars)