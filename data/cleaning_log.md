# Cleaning log

- FRED via official API (key found)
- gas_price: FRED APU000074714, 610 obs
- gas_consumption: FRED DGOERA3M086SBEA failed (400 Client Error: Bad Request for url: https://api.stlouisfed.org/fred/series/observations?series_id=DGOERA3M086SBEA&api_key=REDACTED&file_type=json)
- gas_consumption: FRED DNRGRA3M086SBEA, 814 obs
- vmt: FRED TRFVOLUSM227NFWA, 681 obs
- income: FRED DSPIC96, 814 obs
- cpi: FRED CPIAUCSL, 957 obs
- wti: yfinance CL=F, 317 months
- xle: yfinance XLE, 337 months
- gpr: 503 months
- cpi: 1 missing months, 1 filled by linear interpolation (gaps <= 2)
- kept 314 of 316 months with all core series (2000-09 to 2026-10); trailing months wait on the slowest release
