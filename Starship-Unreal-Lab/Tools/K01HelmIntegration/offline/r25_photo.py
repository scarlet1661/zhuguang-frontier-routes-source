"""Render the R25 cabin from the accepted cameras and pair it with the R24 frames."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r25_cabin as build

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    build.photograph(args.names)
