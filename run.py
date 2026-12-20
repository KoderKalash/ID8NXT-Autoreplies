"""Run the sample inbox pipeline and export review records."""
import argparse
from pathlib import Path
from support_inbox.pipeline import run

parser = argparse.ArgumentParser()
parser.add_argument("--input", type=Path, default=Path("data/client-inbox.json"))
parser.add_argument("--output", type=Path, default=Path("outputs"))
args = parser.parse_args()
results = run(args.input, args.output)
print(f"Processed {len(results)} emails. Wrote {args.output / 'processed_inbox.json'} and CSV.")
