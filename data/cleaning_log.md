# Cleaning log

- gas_price: EIA EMM_EPMR_PTE_NUS_DPG, 433 months (1990-09 to 2026-11)
- gas_consumption: EIA MGFUPUS2, 981 months (1945-01 to 2026-09)
- cpi: BLS CUSR0000SA0, 345 months (1998-01 to 2026-10)
- income: BEA A067RX, 814 months (1959-01 to 2026-10)
- wti: yfinance CL=F, 317 months
- xle: yfinance XLE, 337 months
- gpr: Caldara-Iacoviello, 503 months
- gas_price: 2 missing months, 2 filled by linear interpolation (gaps <= 2)
- cpi: 1 missing months, 1 filled by linear interpolation (gaps <= 2)
- kept 313 of 316 months with all core series (2000-09 to 2026-09); trailing months wait on the slowest release
