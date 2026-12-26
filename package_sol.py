"""Stage a portable source package or prepare a Sol SDK artifact for offline signing."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

from install_sol import root, stage


def sdk_package(folder, publisher):
    tool = os.environ.get('SOLPUBLISH', 'solpublish')
    # The SDK requires a real platform executable. Only the release package
    # needs Go. Never copy a checkout, library-root or profile into the tar.
    env = dict(os.environ, CGO_ENABLED='0', GOPROXY='off', GOTOOLCHAIN='local')
    system, arch = subprocess.check_output(
        ['go', 'env', 'GOOS', 'GOARCH'], text=True, env=env).split()
    if system not in ('linux', 'darwin'):
        raise SystemExit('Build for a Linux or macOS Python host.')
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / 'stage'
        bundle.mkdir()
        stage(bundle, portable=True)
        manifest = bundle / 'app.json'
        app = json.loads(manifest.read_text())
        declaration = Path(tmp) / 'channel.json'
        subprocess.run([tool, 'init', '--app', 'thoth', '--version', app['version'],
                        '--publisher', publisher, '--repository', 'apv022/thoth',
                        '--exec', 'thoth', '--out', declaration], check=True)
        app['updates'] = json.loads(declaration.read_text())['updates']
        manifest.write_text(json.dumps(app, indent=2) + '\n')
        executable = bundle / 'thoth'
        executable.rename(bundle / 'host.py')
        (bundle / 'host.py').chmod(0o600)
        subprocess.run(['go', 'build', '-trimpath', '-buildvcs=false', '-ldflags=-s -w',
                        '-o', executable, root / 'sol/launch.go'], check=True, env=env)
        artifact = folder / f'thoth-{system}-{arch}.tar'
        subprocess.run([tool, 'pack', '--dir', bundle, '--out', artifact], check=True)
        print(f'Prepared {artifact} for Thoth {app["version"]}. Unsigned.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='new output directory')
    parser.add_argument('--publisher', help='reviewed public Sol channel fingerprint for SDK packaging')
    args = parser.parse_args()
    folder = args.folder
    folder.mkdir(parents=True, exist_ok=False)
    if args.publisher is not None:
        sdk_package(folder, args.publisher)
        return
    stage(folder, portable=True)
    with tarfile.open(folder.with_suffix('.tar.gz'), 'x:gz') as out:
        out.add(folder, arcname='thoth')


if __name__ == '__main__':
    main()
