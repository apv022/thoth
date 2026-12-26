"""Rebuild the reviewed Linux package and verify an offline Sol record. No key or upload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def verify(output, record, publisher, expected_previous, previous=None, compatible=None):
    if not re.fullmatch('[a-z2-7]{51}[aq]', publisher):
        raise ValueError('Set the independently approved Thoth channel fingerprint')
    if expected_previous == 'first' and previous is None:
        history = ['--first']
    elif previous and re.fullmatch('[0-9a-f]{64}', expected_previous):
        if hashlib.sha256(previous.read_bytes()).hexdigest() != expected_previous:
            raise ValueError('Previous record differs from the approved ledger')
        history = ['--previous', previous]
    else:
        raise ValueError('Require an explicit first release or both previous record and pinned SHA-256')
    if compatible:
        history += ['--no-data-change-from', compatible]

    version = json.loads((ROOT/'sol/app.json').read_text())['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Expected a stable Thoth version')
    output = output.absolute()
    # Only the two verified files leave this private, fresh directory.
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'release'
        subprocess.run([sys.executable, ROOT/'package_sol.py', stage,
                        '--publisher', publisher], check=True)
        archive = stage/'thoth-linux-amd64.tar'
        if not archive.is_file():
            raise ValueError('Use a Linux amd64 build with the pinned Go toolchain')
        signed = stage/'sol-channel.bin'
        signed.write_bytes(record.read_bytes())
        subprocess.run([os.environ.get('SOLPUBLISH', 'solpublish'), 'verify',
                        '--app', 'thoth', '--version', version, '--repository', 'apv022/thoth',
                        '--publisher', publisher, *history, '--record', signed,
                        '--artifact', f'linux-amd64={archive}'], check=True)
        output.mkdir()
        for asset in (archive, signed):
            asset.rename(output/asset.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publisher', required=True)
    parser.add_argument('--record', type=Path, required=True)
    parser.add_argument('--expected-previous', required=True, help='protected SHA-256 or literal first')
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--compatible', help='only for reviewed signed no-data-change claims')
    parser.add_argument('--output', type=Path, required=True)
    try:
        verify(**vars(parser.parse_args()))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Release refused: {exc}\n')
