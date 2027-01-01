"""Offline Linux/macOS smoke test using disposable keys and synthetic books only."""
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import time

from guides import guides
from install_sol import root
from test_reader_themes import fixtures


def check_signing(tmp, publisher, key, pin, version, artifact, prior, replay, wrong_key):
    # Run the actual signing workflow shell offline, including its cleanup traps.
    workflow = (root/'.github/workflows/sol-sign.yml').read_text()
    assert workflow.count('secrets.SOL_CHANNEL_KEY_B64') == 1

    def step(name):
        section = workflow.split('      - name: '+name, 1)[1]
        return textwrap.dedent(section.split('        run: |\n', 1)[1].split('\n      - ', 1)[0])

    checks = r'''gh() {
      case "$*" in
        attestation\ verify*) [[ "${PROOF:-ok}" == ok ]] ;;
        api*actions/workflows/*) echo "${RESULT:-success}" ;;
        api*releases?per*) echo "${COUNT:-0}" ;;
        api*matching-refs*) echo "${TAGS:-0}" ;;
        api*ref/heads*) echo "${HEAD_SHA:-$GITHUB_SHA}" ;;
        release\ download*) cp "$HISTORY" "$RUNNER_TEMP/previous.bin" ;;
        *) exit 29 ;;
      esac
    }
''' + step('Require reviewed source')
    sign = step('Sign using only the protected')
    directory = tmp/'sign'
    directory.mkdir()
    (directory/'solpublish').symlink_to(Path(shutil.which(publisher)).absolute())
    (directory/'incoming').mkdir()
    shutil.copyfile(artifact, directory/'incoming'/artifact.name)
    record = directory/'sol-channel.bin'
    summary = directory/'summary'
    env = dict(PATH=os.environ['PATH'], HOME=str(directory), RUNNER_TEMP=str(directory),
               GITHUB_STEP_SUMMARY=str(summary), GITHUB_SHA='f'*40, VERSION=version, PIN=pin,
               PREVIOUS='first', COMPATIBLE='', DIGEST=hashlib.sha256(artifact.read_bytes()).hexdigest())

    def exercise(script, success, **params):
        cmd = subprocess.run(['bash', '-c', script], cwd=directory, env={**env, **params},
                             capture_output=True)
        for fixture in (key, wrong_key):
            raw = fixture.read_bytes()
            assert raw not in cmd.stdout+cmd.stderr and base64.b64encode(raw) not in cmd.stdout+cmd.stderr
        assert not list(directory.glob('thoth-key.*'))
        assert (cmd.returncode == 0) == success
        assert record.exists() == (success and script == sign)
        if record.exists():
            assert hashlib.sha256(record.read_bytes()).hexdigest() in summary.read_text()
            record.unlink()

    for bad in (dict(PROOF='bad'), dict(HEAD_SHA='stale'), dict(COUNT='1'), dict(TAGS='1'),
                dict(RESULT='failure'), dict(DIGEST='0'*64), dict(COMPATIBLE='0.1.0'),
                dict(PREVIOUS='a'*64, HISTORY=str(prior))):
        exercise(checks, False, **bad)
    exercise(checks, True)
    for value in ('', 'invalid!', base64.b64encode(wrong_key.read_bytes()).decode()):
        exercise(sign, False, SOL_CHANNEL_KEY_B64=value)
    encoded = base64.b64encode(key.read_bytes()).decode()
    exercise(sign, True, SOL_CHANNEL_KEY_B64=encoded)
    for history in (prior, replay):
        previous = hashlib.sha256(history.read_bytes()).hexdigest()
        exercise(checks, True, PREVIOUS=previous, HISTORY=str(history))
        exercise(sign, history == prior, SOL_CHANNEL_KEY_B64=encoded, PREVIOUS=previous,
                 COMPATIBLE='0.1.0' if history == prior else '')
    print('PASS protected first and successor signing, key cleanup, preflight refusals and replay rejection')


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
    shell = set('''ICON-LICENSE.txt LICENSE app.js app.json board.js build.py catalog.json
        covers.py epub-theme.css fetch.py guides.css guides.html guides.js guides.py
        host.py icon.svg index.html library_data.py library_sync.py navigation.js queue.tsv
        reader.py research.py setup.css setup.js setup_host.py study.css study.html study.js
        study.py style.css thoth'''.split())
    public = guides()
    resources = {'studies/'+name: text.encode('utf-8') for name,text in public.items()}
    for name in ('editions','held','licensed','works'):
        path = 'sources/'+name+'.json'
        resources[path] = (root/path).read_bytes()
    expected = shell | resources.keys()
    with tarfile.open(artifact) as archive:
        for member in archive:
            # Only the indexed Markdown and four exact public ledgers can be
            # nested. Reject extra assets, duplicate names and non-files.
            assert member.isfile() and member.name in expected, member.name
            expected.remove(member.name)
            target_file = app/member.name
            target_file.parent.mkdir(exist_ok=True)
            content = archive.extractfile(member).read()
            if member.name in resources:
                assert content == resources[member.name]
            target_file.write_bytes(content)
            target_file.chmod(member.mode & 0o755)
    assert not expected, expected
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
            conn = http.client.HTTPConnection('localhost')
            conn.sock = socket.socket(socket.AF_UNIX)
            conn.sock.settimeout(5)
            conn.sock.connect(str(sock))
            conn.request('GET', '/guides.json', headers=headers)
            response = conn.getresponse()
            assert response.status == status
            if status == 200:
                assert json.loads(response.read()) == {'pages': public, 'available': []}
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
        wrong_key = tmp/'wrong.key'
        run(sol, 'channel', 'new', 'wrong', '--out', wrong_key)
        check_signing(tmp, publisher, key, pin, source['version'], artifact, prior, next_record, wrong_key)
        print('PASS release rebuild, prior pin, signature, monotonic upgrade, replay and compatibility checks')
    print('PASS deterministic signed package, verified bootstrap, unchanged contract, private reader and library')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))
