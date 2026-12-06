# Cleaning log

- FRED via official API (key found)
- gas_price: FRED APU000074714, 610 obs
- vmt: FRED TRFVOLUSM227NFWA, 681 obs
- income: FRED DSPIC96, 814 obs
- cpi: FRED CPIAUCSL, 957 obs
- gas_consumption: EIA MGFUPUS2 (thousand barrels/day), 981 months
- wti: yfinance CL=F, 317 months
- xle: yfinance XLE, 337 months
- gpr: 503 months
- cpi: 1 missing months, 1 filled by linear interpolation (gaps <= 2)
- kept 313 of 316 months with all core series (2000-09 to 2026-09); trailing months wait on the slowest release
