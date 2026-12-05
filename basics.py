# Part 1: variables and math
entry_price = 21000.00
exit_price = 21025.00
point_value = 20

points_gained = exit_price - entry_price
dollars = points_gained * point_value

print("Points gained:", points_gained)
print("Dollars per contract:", dollars)

# Part 2: a list and a loop
trade_results = [25, -10, -40, -15, 30]

total = 0
for result in trade_results:
    total = total + result

print("Total points:", total)

# Part 3: an if inside a loop
wins = 0
for result in trade_results:
    if result > 0:
        wins = wins + 1

print("Winning trades:", wins, "of", len(trade_results))