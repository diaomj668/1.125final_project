"""Import returned human score CSVs, preserving blank scores and reviewer identities."""
import argparse
import csv
from pathlib import Path

FIELDS=['case','variant','reviewer','feasibility','usefulness','evidence','minutes_spent']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('scores',type=Path,nargs='+')
    args=p.parse_args(); target=args.run/'review/scores.csv'
    with target.open(newline='') as f: old=list(csv.DictReader(f))
    allowed={(file.stem,variant) for file in (args.run/'review').glob('[0-9][0-9].md') for variant in ('A','B')}
    rows=[r for r in old if r['feasibility'] or r['usefulness']]
    seen={(r['case'],r['variant'],r['reviewer']) for r in rows}
    for file in args.scores:
        with file.open(newline='') as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=FIELDS: p.error(f'{file.name}: unexpected CSV columns')
            for row in reader:
                if not row['feasibility'] and not row['usefulness']: continue
                if (row['case'],row['variant']) not in allowed or not row['reviewer'].strip():
                    p.error(f'{file.name}: invalid case, variant or reviewer')
                try:
                    if any(not 1<=int(row[k])<=5 for k in ('feasibility','usefulness')): raise ValueError()
                except ValueError: p.error(f'{file.name}: both ratings must be integers 1–5')
                row['reviewer']=row['reviewer'].strip()
                identity=(row['case'],row['variant'],row['reviewer'])
                if identity in seen: p.error(f'{file.name}: duplicate rating; existing file was not changed')
                seen.add(identity); rows.append(row)
    with target.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(f'Imported actual ratings; {len(rows)} rated options saved. Run compare.py summarize next.')


if __name__=='__main__':main()
