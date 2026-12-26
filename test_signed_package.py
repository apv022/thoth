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
    if target == 'linux-amd64':
        verify = [sys.executable, root/'sol/verify_release.py', '--record', record, '--publisher', pin]
        run(*verify, '--expected-previous', 'first', '--output', tmp/'verified')
        assert (tmp/'verified'/filename).read_bytes() == artifact.read_bytes()
        assert (tmp/'verified'/record.name).read_bytes() == record.read_bytes()

        # A signed test predecessor. The actual source stays at its reviewed version.
        manifest_path = app/'app.json'
        older = json.loads(manifest_path.read_text())
        older['version'] = '0.1.0'
        manifest_path.write_text(json.dumps(older))
        old = tmp/'old.tar'
        prior = tmp/'prior.bin'
        run(publisher, 'pack', '--dir', app, '--out', old)
        run(publisher, 'sign', '--app', 'thoth', '--version', older['version'],
            '--repository', 'apv022/thoth', '--publisher', pin, '--first', '--artifact',
            f'{target}={old}', '--out', prior, '--key', key)
        next_record = tmp/'next.bin'
        run(publisher, 'sign', *[a for a in args if a != '--first'], '--previous', prior,
            '--out', next_record, '--key', key)
        first = hashlib.sha256(prior.read_bytes()).hexdigest()
        accepted = [sys.executable, root/'sol/verify_release.py', '--publisher', pin, '--record', next_record,
                    '--previous', prior, '--expected-previous', first]
        run(*accepted, '--output', tmp/'next')
        replay = hashlib.sha256(next_record.read_bytes()).hexdigest()
        for overrides in (['--expected-previous', '0'*64], ['--publisher', 'a'*52],
                          ['--previous', next_record, '--expected-previous', replay],
                          ['--record', prior], ['--compatible', '0.1.0']):
            refused = subprocess.run([*accepted, *overrides, '--output', tmp/'bad'],
                                     env=env, capture_output=True, text=True)
            assert refused.returncode != 0 and not (tmp/'bad').exists(), overrides
        print('PASS release rebuild, prior pin, signature, monotonic upgrade, replay and compatibility checks')
    print('PASS deterministic signed package, verified bootstrap, unchanged contract, private reader and library')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
