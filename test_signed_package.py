"""Offline Linux/macOS smoke test using disposable keys and synthetic books only."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tarfile
import tempfile
import time

from install_sol import root
from test_reader_themes import fixtures


def check(tmp):
    sol = os.getenv('SOL', 'sol')
    publisher = os.getenv('SOLPUBLISH', 'solpublish')
    profile = tmp / 'profile'
    env = {k: v for k, v in os.environ.items() if not k.startswith('SOL_')}
    env.update(HOME=str(tmp), SOL_DIR=str(profile), SOLPUBLISH=publisher)

    def run(*args):
        return subprocess.check_output(args, text=True, env=env)

    key = tmp / 'test.key'
    pin = run(sol, 'channel', 'new', 'test', '--out', key).splitlines()[0].split()[-1]
    target = '-'.join(run('go', 'env', 'GOOS', 'GOARCH').split())
    filename = f'thoth-{target}.tar'
    for name in ('one', 'two'):
        run(sys.executable, root/'package_sol.py', tmp/name, '--publisher', pin)
    artifact = tmp/'one'/filename
    assert artifact.read_bytes() == (tmp/'two'/filename).read_bytes()
    source = json.loads((root/'sol/app.json').read_text())
    args = ['--app', 'thoth', '--version', source['version'], '--repository', 'apv022/thoth',
            '--publisher', pin, '--first', '--artifact', f'{target}={artifact}']
    record = tmp/'sol-channel.bin'
    run(publisher, 'sign', *args, '--key', key, '--out', record)
    receipt = run(publisher, 'verify', *args, '--record', record)
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert f'sol app bootstrap thoth apv022/thoth {pin} {digest}' in receipt.splitlines()

    app = profile/'apps/thoth'
    app.mkdir(parents=True)
    with tarfile.open(artifact) as archive:
        for member in archive:
            assert member.isfile() and Path(member.name).name == member.name
            assert member.name not in ('library-root', 'test.key', 'wireframes.json')
            assert not member.name.endswith(('.db', '.pdf', '.epub'))
            target_file = app/member.name
            target_file.write_bytes(archive.extractfile(member).read())
            target_file.chmod(member.mode & 0o755)
    manifest = json.loads((app/'app.json').read_text())
    assert manifest.pop('updates') == dict(method='github-channel', format='sol-app',
                                            repository='apv022/thoth', publisher=pin)
    assert manifest == source
    data = profile/'appdata/thoth'
    fixtures(data/'managed')
    saved = {p: p.read_bytes() for p in data.rglob('*') if p.is_file()}
    assert 'Keeping the Sol-managed reader' in run(sys.executable, root/'thoth.py', 'update', '--app-only')
    direct = subprocess.run([sys.executable, root/'install_sol.py'], env=env, capture_output=True, text=True)
    assert direct.returncode != 0 and 'managed by Sol' in direct.stderr
    sock = tmp/'reader.sock'
    child = subprocess.Popen([app/'thoth'], cwd=app, env=dict(env, SOL_APP_DATA=str(data),
                             SOL_APP_LISTEN='unix://'+str(sock)))
    try:
        for _ in range(200):
            if sock.is_socket() or child.poll() is not None:
                break
            time.sleep(.05)
        for headers, status in [({}, 403), ({'Sol-Self': '1'}, 200)]:
            conn = http.client.HTTPConnection('localhost')
            conn.sock = socket.socket(socket.AF_UNIX)
            conn.sock.settimeout(5)
            conn.sock.connect(str(sock))
            conn.request('POST', '/_sol/actions/thoth.search', '{"query":"Fixture"}', headers)
            response = conn.getresponse()
            assert response.status == status
            if status == 200:
                assert json.loads(response.read())['total'] == 2
            conn.close()
    finally:
        child.terminate()
        child.wait(10)
    assert all(p.read_bytes() == content for p, content in saved.items())
    print('PASS deterministic signed package, verified bootstrap, unchanged contract, private reader and library')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
