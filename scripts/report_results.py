"""Regenerate the single final report from retained raw ratings; no API calls."""
import argparse
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.final_evaluation import summarize

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=ROOT/'evaluation/final')
    p.add_argument('--out',type=Path,default=ROOT/'evaluation/final_report.md')
    a=p.parse_args()
    summarize(SimpleNamespace(out=a.run,report_path=a.out))

if __name__=='__main__':main()
