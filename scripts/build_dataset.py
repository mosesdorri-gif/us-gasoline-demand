"""Download EIA, BLS, BEA, yfinance and GPR data, clean and merge with pandas, write data/merged_monthly.csv."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gasdemand import data as D  # noqa: E402

df = D.build_live()
path = D.save(df)
log = "\n".join(f"- {line}" for line in df.attrs.get("cleaning_log", []))
(path.parent / "cleaning_log.md").write_text(f"# Cleaning log\n\n{log}\n")
print(f"wrote {path} ({len(df)} months, {df.index.min()} to {df.index.max()})")
print(log)
