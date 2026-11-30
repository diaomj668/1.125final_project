"""Prepare a self-contained cloud build bundle without credentials or review data."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();metadata=args.data/'meta-Massachusetts.json.gz'
    if not metadata.is_file():p.error('Metadata file missing')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(args.out,'w:gz') as archive:
        for directory in ('planner','web'):
            for file in sorted((ROOT/directory).rglob('*')):
                if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc':
                    archive.add(file,arcname=str(file.relative_to(ROOT)))
        archive.add(ROOT/'deploy/Dockerfile.cloud',arcname='Dockerfile')
        archive.add(metadata,arcname='data/raw/meta-Massachusetts.json.gz')
    print(json.dumps({'bundle':str(args.out),'sha256':hashlib.sha256(args.out.read_bytes()).hexdigest(),
                      'bytes':args.out.stat().st_size,'contains_credentials':False}))


if __name__=='__main__':main()
