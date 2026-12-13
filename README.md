# European bank spread model

Can relative moves in European and US bank stocks help time exposure to European banks? This study reconstructs a Eurex research idea from two ETF closing-price series. The spread determines direction. **Only the European ETF earns a return in the simulation.** KBE provides information and carries no position.

![Growth of 100 for the workbook, a calendar-constrained cost case and passive EXV1](growth.svg)

## What drove the result?

The gross index rose from 100 to 417.63 across 1,252 return intervals. Its maximum drawdown reached 47.56% on April 3, 2020. Annualized daily volatility was 28.52%, close to the passive ETF's 28.59%. The backtest shows higher historical returns with similar risk.

**2022 matters.** The gross model gained 112.87% while the European ETF lost 5.06%. Compounding all other intervals together gives a gross gain of 96.19%. For the calendar-constrained simulation at 10 basis points, the gain excluding 2022 was just 7.37%. This is a concentration check using the same positions, without retuning the model.

## Signal and execution timeline

The workbook uses unadjusted closing prices for EXV1.DE (iShares STOXX Europe 600 Banks UCITS ETF) and KBE (SPDR S&P Bank ETF). Each series uses its own quoted currency. No exchange-rate return is added.

1. Use KBE dates as the observation calendar. Carry the last European close forward when a quote is missing.
2. At row t, subtract the mean of the last three KBE returns from the mean of the last six EXV1 returns. Both windows end at t−1, so the US close for t is unnecessary.
3. Compare the spread with the median of the latest three spreads, including t. Go short if strictly above the median. Otherwise go long, including ties.
4. Apply that position to the EXV1 close-to-close return from t to t+1. Compound from 100 on January 10, 2019.

The first two European windows use four and five available returns. The first two median windows use one and two spreads. The implementation retains these Excel startup conventions. The formula already lags the inputs, so delaying execution another session based on the workbook comments would produce a different strategy.

## Performance and trading friction

January 10, 2019 through January 2, 2024. Returns are hypothetical. CAGR uses elapsed calendar days. Maximum drawdown uses daily index values.

| Simulation | Ending index | Total return | CAGR | Maximum drawdown |
| --- | ---: | ---: | ---: | ---: |
| Original workbook | 417.63 | +317.63% | 33.27% | −47.56% |
| Passive EXV1 | 122.98 | +22.98% | 4.24% | −48.72% |
| Calendar constraint | 498.46 | +398.46% | 38.09% | −44.63% |
| Calendar + 5 bp | 311.53 | +211.53% | 25.65% | −49.56% |
| Calendar + 10 bp | 194.61 | +94.61% | 14.31% | −54.06% |
| Calendar + 20 bp | 75.84 | −24.16% | −5.41% | −61.89% |

**Market calendars.** On 19 US dates the workbook had no matching European close. The original calculation can change direction at a carried price. The alternative holds the existing position until a fresh European quote appears. Ten interval positions differ. This still omits Europe-only dates and cannot establish actual futures fills.

**Turnover.** The original model was long for 783 intervals and short for 469, with 478 reversals. The constrained model had 470 reversals. Each reversal trades two units. Including initial entry and excluding final liquidation gives 941 one-way units. A 10 bp assumption therefore costs 0.20% of equity on each reversal. The assumed rates are scenarios, not broker quotes.

For each interval, subtract the absolute position change times the one-way rate from the constrained return. Solving for the rate that equates compounded wealth with passive EXV1 gives approximately **14.87 bp**. At **17.07 bp** ending wealth falls to the starting value.

| Year | Original gross | Passive EXV1 | Calendar + 10 bp |
| --- | ---: | ---: | ---: |
| 2019 partial | +13.32% | +5.12% | −3.47% |
| 2020 | −20.95% | −25.68% | −22.85% |
| 2021 | +59.53% | +36.61% | +27.30% |
| 2022 | +112.87% | −5.06% | +81.25% |
| 2023 | +36.13% | +20.34% | +12.29% |
| 2024 one interval | +0.85% | +0.85% | +0.85% |

## Validation and limits

The replay matched all 1,253 spread values, signals and index levels and all 1,252 strategy returns within 0.00000001. Changing the final closes leaves the final signal unchanged. This checks the input delay. It does not verify market data or execution quality.

The ETF proxy excludes dividends, short borrow, financing and currency conversion. No Eurex contract prices, settlement times, rolls, collateral, margin or basis are modeled. The next research step is a held-out futures replay with timestamped observations and actual trading costs. No out-of-sample performance is claimed.

## Run the analysis

Download [spread.py](spread.py) and use Python 3.10 or later.

```bash
python -m pip install numpy pandas matplotlib openpyxl XlsxWriter
python spread.py
```

The default uses deterministic synthetic data. To use your own CSV, run `python spread.py prices.csv`. Supply Date, EXV1 and KBE columns in ascending order on US trading dates. Use ISO dates, positive closes and blanks for missing European closes after the first row.

To replay the original workbook, pass its quoted path instead of the CSV. This reads DATA and validates against saved Analysis values. The original price data stays private.

Each run replaces **Bank_Spread_Review.xlsx**, **bank_spread.png**, **daily.csv** and **summary.csv**. In Daily, Signal is the closing decision, Held is the workbook position earning the current return and Constrained is the position after enforcing the European close requirement.
