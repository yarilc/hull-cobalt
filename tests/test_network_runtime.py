"""Opt-in production-wrapper network acceptance with synthetic state."""
import json
import os
from pathlib import Path
import secrets
import shutil
import select
import subprocess
import sys
import tempfile
import unittest
import uuid
import time
import hashlib


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'network'))
from revisions import TLS_ENFORCEMENT  # noqa: E402
import agent_profile  # noqa: E402
import qualification_records as records  # noqa: E402
sys.path.insert(0, str(ROOT / 'tests'))
from guard_terminal_probe import terminal_skip_reason  # noqa: E402
sys.path.insert(0, str(ROOT / 'setup'))
import engine  # noqa: E402
IMAGE = os.environ.get('ANTIGRAVITY_CONTAINER_IMAGE', 'localhost/antigravity-cli:latest')
ENGINE_IMAGE = os.environ.get('ANTIGRAVITY_CONTAINER_ENGINE_IMAGE', 'localhost/antigravity-cli-engine:latest')
GUARD_FILES = tuple('network/bin/' + name for name in (records.GUARD, records.GUARD + '.sha256'))


def install_checkout(root):
    profile = agent_profile.load(ROOT / 'agent/profile.json')
    names = [name for name in records.code_files(profile) if name not in GUARD_FILES]
    names.extend(('setup/common.py', 'Containerfile', '.containerignore', *engine.INPUTS))
    names.extend(source.relative_to(ROOT).as_posix() for source in (ROOT / 'network').glob('*.py'))
    for name in dict.fromkeys(names):
        destination = root / name
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)


class NetworkRuntimeInstallation(unittest.TestCase):
    def test_checkout_installation_holds_every_qualified_file(self):
        profile = agent_profile.load(ROOT / 'agent/profile.json')
        with tempfile.TemporaryDirectory(dir=os.environ.get('SANDBOX_TEST_TMPDIR')) as directory:
            install = Path(directory)
            install_checkout(install)
            for name in records.code_files(profile):
                if name not in GUARD_FILES:
                    with self.subTest(path=name):
                        self.assertEqual((install / name).read_bytes(), (ROOT / name).read_bytes())


@unittest.skipUnless(os.environ.get('SANDBOX_RUNTIME_TESTS') == '1', 'requires real rootless engine')
class NetworkRuntime(unittest.TestCase):
    _shared_fixtures = False
    _provider_cache = None

    @classmethod
    def setUpClass(cls):
        cls._shared_fixtures = True
        cls._provider_cache = None
        cls.guard_output = tempfile.TemporaryDirectory(prefix='network-guard-', dir=os.environ.get('SANDBOX_TEST_STATE_ROOT'))
        cls.addClassCleanup(cls.guard_output.cleanup)
        result = subprocess.run(['bash', str(ROOT / 'network/build-guard.sh'), cls.guard_output.name],
            env=os.environ | {'ANTIGRAVITY_CONTAINER_MAINTENANCE': '1'}, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)

    def engine_profile(self):
        """The engine seccomp profile derived once from the engine host's default, or None without an engine image."""
        cached = Path(self.guard_output.name) / 'engine-seccomp.json'
        if cached.exists():
            return cached
        if subprocess.run(['podman', 'image', 'exists', ENGINE_IMAGE], capture_output=True).returncode:
            return None
        default = subprocess.run(['podman', 'info', '--format', '{{.Host.Security.SECCOMPProfilePath}}'],
                                 capture_output=True, text=True, check=True, timeout=60).stdout.strip()
        content = subprocess.run(['podman', 'run', '--rm', '--network=none', '--volume', default + ':/default.json:ro',
                                  '--entrypoint', 'cat', IMAGE, '/default.json'], capture_output=True, check=True, timeout=60).stdout
        source = Path(self.guard_output.name) / 'default-seccomp.json'
        source.write_bytes(content)
        engine.write_seccomp(source, cached)
        return cached

    def podman(self, *args):
        result = subprocess.run(['podman', *args], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.strip()

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='network-runtime-', dir=os.environ.get('SANDBOX_TEST_STATE_ROOT')))
        self.addCleanup(shutil.rmtree, self.base)
        self.install = Path(self.guard_output.name) / 'installed' if self._shared_fixtures else self.base / 'installed'
        self.install.mkdir(mode=0o700, exist_ok=True)
        install_checkout(self.install)
        self.wrapper = self.install / 'antigravity-container.sh'
        self.wrapper.chmod(0o700)
        binary_dir = self.install / 'network/bin'
        binary_dir.mkdir(mode=0o700, exist_ok=True)
        for name in ('sandbox-egress-guard', 'sandbox-egress-guard.sha256'):
            (binary_dir / name).unlink(missing_ok=True)
            shutil.copyfile(Path(self.guard_output.name) / name, binary_dir / name)
        (binary_dir / 'sandbox-egress-guard').chmod(0o500)
        engine_profile = self.engine_profile()
        if engine_profile:
            shutil.copyfile(engine_profile, self.install / engine.SECCOMP)
        self.project = self.base / f'project-{secrets.token_hex(4)}'
        self.project.mkdir()
        self.runtime = self.base / 'runtime'
        self.runtime.mkdir(mode=0o700)
        (self.base / 'home').mkdir(mode=0o700)
        self.env = {'PATH': os.environ['PATH'], 'HOME': str(self.base / 'home'),
                    'CONTAINER_HOST': os.environ['CONTAINER_HOST'],
                    # Ordinary launches require explicit mode since N20.
                    'ANTIGRAVITY_CONTAINER_NETWORK': 'offline',
                    'ANTIGRAVITY_CONTAINER_STATE_DIR': str(self.base / 'state'),
                    'ANTIGRAVITY_CONTAINER_IMAGE': IMAGE,
                    'ANTIGRAVITY_CONTAINER_NETWORK_RUNTIME_DIR': str(self.runtime)}
        self._qualified = set()

    def ensure_qualification(self, environment):
        values = self.env | environment
        # Prepare real reports on the same protected installation. Never copy or
        # fabricate receipts; both state modes are covered by each actual gate.
        inputs = {key:value for key,value in values.items() if key.startswith('ANTIGRAVITY_CONTAINER_')
                  and key not in ('ANTIGRAVITY_CONTAINER_STATE_DIR','ANTIGRAVITY_CONTAINER_NETWORK_RUNTIME_DIR')}
        for key in ('ANTIGRAVITY_CONTAINER_NETWORK_POLICY','ANTIGRAVITY_CONTAINER_CA_BUNDLE'):
            path = values.get(key)
            if path and Path(path).is_file():
                inputs[key + '_sha256'] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        token = json.dumps(inputs,sort_keys=True)
        if token in self._qualified:
            return
        clean = {key:value for key,value in values.items() if not key.startswith('NETWORK_')}
        clean['PATH'] = self.env['PATH']
        check = subprocess.run(['python3','-I',str(self.install/'network/qualify.py'),'check'],
            cwd=self.project,env=clean,capture_output=True,text=True,timeout=360)
        if check.returncode:
            result = subprocess.run([str(self.wrapper),'--container-qualify'],cwd=self.project,
                env=clean,capture_output=True,text=True,timeout=360)
            self.assert_success(result)
        self._qualified.add(token)

    def shell(self, script, qualify=True, **environment):
        if qualify:
            self.ensure_qualification(environment)
        return subprocess.run([str(self.wrapper), '--container-shell'], cwd=self.project,
                              env=self.env | environment, input='set -Eeuo pipefail\n' + script,
                              text=True, capture_output=True, timeout=45)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def owned_proxies(self):
        # Other operators/tests can legitimately have the same role label.
        # Attribute resources to this disposable runtime, never to the role alone.
        owned = []
        for ident in self.podman('ps', '--all', '--no-trunc', '--filter',
                                 'label=io.antigravity-container.egress', '--format', '{{.ID}}').splitlines():
            result = subprocess.run(['podman', 'inspect', '--format', '{{json .Mounts}}', ident],
                                    capture_output=True, text=True, timeout=10)
            if result.returncode and ('no such' in result.stderr or 'not known' in result.stderr):
                continue  # A concurrent foreign session may have exited.
            self.assertEqual(result.returncode, 0, result.stderr)
            if any(Path(mount['Source']).is_relative_to(self.runtime)
                   for mount in json.loads(result.stdout) if mount.get('Source')):
                owned.append(ident)
        return owned

    def test_leftover_delegation_opt_in_and_other_values(self):
        # Host Podman delegation was removed: the exact old opt-in stops every
        # restricted launch, and other values or the old socket override change nothing.
        _, provider = self.provider_fixture()
        for mode in ('offline', 'provider'):
            # Provider mode checks its own settings first, so the grid supplies them.
            settings = provider if mode == 'provider' else {}
            for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
                for shell in (False, True):
                    for yolo in ('0', '1'):
                        result = subprocess.run([str(self.wrapper), *(['--container-shell'] if shell else ['--version'])],
                            cwd=self.project, env=self.env | settings | {'ANTIGRAVITY_CONTAINER_NETWORK':mode,
                                'ANTIGRAVITY_CONTAINER_STATE_DIR':state, 'ANTIGRAVITY_YOLO':yolo,
                                'ANTIGRAVITY_CONTAINER_PODMAN':'1'}, input='', capture_output=True, text=True, timeout=10)
                        self.assertEqual(result.returncode, 1)
                        self.assertIn('ANTIGRAVITY_CONTAINER_PODMAN=1: host Podman delegation was removed', result.stderr)
        for mode in ('offline', 'provider'):
            for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
                environment = provider | {'ANTIGRAVITY_CONTAINER_NETWORK':mode}
                result = self.shell('test ! -S /run/podman/podman.sock; test -z "${CONTAINER_HOST+x}${DOCKER_HOST+x}"\n',
                    **environment, ANTIGRAVITY_CONTAINER_STATE_DIR=state,
                    ANTIGRAVITY_CONTAINER_PODMAN='true', ANTIGRAVITY_CONTAINER_PODMAN_SOCKET='/absent/disabled.sock')
                self.assert_success(result)

    def provider_fixture(self):
        if self._shared_fixtures and type(self)._provider_cache:
            context, fixture_id, value = type(self)._provider_cache
            policy_file = self.install/'test-policy.json'
            policy_file.write_text(json.dumps(value)); policy_file.chmod(0o600)
            self.policy_file = policy_file
            shutil.copyfile(context/'cert.pem',self.project/'cert.pem')
            return context, dict(ANTIGRAVITY_CONTAINER_NETWORK='provider',
                ANTIGRAVITY_CONTAINER_NETWORK_POLICY=str(policy_file),ANTIGRAVITY_CONTAINER_NETWORK_PROFILE='controlled-test',
                ANTIGRAVITY_CONTAINER_EGRESS_IMAGE=fixture_id)
        context = (Path(self.guard_output.name) if self._shared_fixtures else self.base) / 'fixture'
        context.mkdir(mode=0o700)
        # Build production proxy from the checked-out source and pin the result
        # by immutable image ID for this disposable operator policy invocation.
        proxy_tag = 'localhost/antigravity-egress-test-' + uuid.uuid4().hex
        cleanup = type(self).addClassCleanup if self._shared_fixtures else self.addCleanup
        cleanup(self.podman, 'rmi', '--force', proxy_tag)
        self.podman('build', '--pull=never', '--tag', proxy_tag, '--file',
                    str(ROOT / 'network/Containerfile'), str(ROOT / 'network'))
        proxy_id = self.podman('image', 'inspect', '--format', '{{.Id}}', proxy_tag)
        self.podman('run', '--rm', '--network=none', '--userns=keep-id',
                    '--user', f'{os.getuid()}:{os.getgid()}', '--volume', f'{context}:/fixture:rw',
                    '--entrypoint', 'openssl', IMAGE, 'req', '-x509', '-newkey', 'rsa:2048',
                    '-nodes', '-days', '1', '-subj', '/CN=localhost.localdomain', '-addext',
                    'subjectAltName=DNS:localhost.localdomain,DNS:alternate.test,DNS:oauth2.googleapis.com,'
                    'DNS:cloudcode-pa.googleapis.com,DNS:daily-cloudcode-pa.googleapis.com,'
                    'DNS:generativelanguage.googleapis.com,DNS:play.googleapis.com,DNS:www.googleapis.com,'
                    'DNS:aicode.googleapis.com,DNS:www.gstatic.com,'
                    'DNS:autopush-cloudcode-pa.sandbox.googleapis.com,'
                    'DNS:preprod-daily-cloudcode-pa.sandbox.googleapis.com,'
                    'DNS:antigravity-cli-auto-updater-974169037036.us-central1.run.app',
                    # Strict TLS clients reject a CA certificate used as the server certificate.
                    '-addext', 'basicConstraints=critical,CA:FALSE', '-addext', 'extendedKeyUsage=serverAuth',
                    '-keyout', '/fixture/key.pem',
                    '-out', '/fixture/cert.pem')
        shutil.copyfile(ROOT / 'tests/network_tls_fixture.py', context / 'upstream.py')
        (context / 'Containerfile').write_text(f'FROM {proxy_id}\nCOPY cert.pem key.pem upstream.py /test/\nENTRYPOINT ["python3", "/test/upstream.py"]\n')
        # Synthetic key is world-readable inside only this disposable test image.
        (context / 'key.pem').chmod(0o644)
        fixture_tag = 'localhost/antigravity-tls-test-' + uuid.uuid4().hex
        cleanup(self.podman, 'rmi', '--force', fixture_tag)
        self.podman('build', '--pull=never', '--tag', fixture_tag, str(context))
        fixture_id = self.podman('image', 'inspect', '--format', '{{.Id}}', fixture_tag)
        value = json.loads((ROOT / 'agent/policies/default.json').read_text())
        value['profiles']['controlled-test'] = {'authentication': 'custom', 'disable_optional_traffic': True,
            'destinations': [{'host': 'localhost.localdomain', 'port': 8443, 'addresses': ['127.0.0.1', '::1']}]}
        for name in ('google-account', 'gemini-api'):
            profile = json.loads(json.dumps(value['profiles'][name]))
            for destination in profile['destinations']:
                destination['addresses'] = ['127.0.0.1']
            value['profiles']['controlled-' + name] = profile
        policy_file = self.install / 'test-policy.json'
        policy_file.write_text(json.dumps(value))
        shutil.copyfile(context / 'cert.pem', self.project / 'cert.pem')
        environment = {'ANTIGRAVITY_CONTAINER_NETWORK': 'provider',
                       'ANTIGRAVITY_CONTAINER_NETWORK_POLICY': str(policy_file),
                       'ANTIGRAVITY_CONTAINER_NETWORK_PROFILE': 'controlled-test',
                       'ANTIGRAVITY_CONTAINER_EGRESS_IMAGE': fixture_id}
        import sys
        sys.path.insert(0, str(ROOT / 'network'))
        from policy import revision
        print('controlled TLS evidence: proxy=' + proxy_id + ' fixture=' + fixture_id
              + ' enforcement=' + TLS_ENFORCEMENT + ' policy=' + revision(value), flush=True)
        self.policy_file = policy_file
        if self._shared_fixtures:
            type(self)._provider_cache = (context, fixture_id, value)
        return context, environment

    def test_tls_destination_binding_controlled_profiles(self):
        _, environment = self.provider_fixture()
        shutil.copyfile(ROOT / 'tests/tls_binding_fixture.py', self.project / 'binding.py')
        for profile, hosts in (('controlled-test', 'localhost.localdomain'),
                               ('controlled-google-account', 'oauth2.googleapis.com,cloudcode-pa.googleapis.com,'
                                'daily-cloudcode-pa.googleapis.com,www.googleapis.com,aicode.googleapis.com,'
                                'www.gstatic.com,play.googleapis.com'),
                               ('controlled-gemini-api', 'generativelanguage.googleapis.com')):
            # The shared fixture takes one comma-separated argument and checks every host.
            result = self.shell('python3 binding.py ' + hosts + '\n', **(environment | {
                'ANTIGRAVITY_CONTAINER_NETWORK_PROFILE': profile}))
            self.assert_success(result)
            self.assertIn('tls-destination-binding-ok profiles=' + hosts + ' ', result.stdout)
        # Update, Gemini API and sandbox Cloud Code hosts are policy denials
        # under google-account, even though the fixture resolver and
        # certificate would still serve them. Account hosts, including
        # telemetry, are denied under gemini-api.
        denial_script = """python3 - <<'PY'
import socket
for host in (%s):
    connection = socket.create_connection(('127.0.0.1', 18080), 5)
    connection.sendall(('CONNECT ' + host + ':443 HTTP/1.1\\r\\n\\r\\n').encode())
    response = connection.recv(64)
    assert not response.startswith(b'HTTP/1.1 200'), response
    connection.close()
print('optional-hosts-denied')
PY
"""
        for profile, hosts in (
                ('controlled-google-account', ('antigravity-cli-auto-updater-974169037036.us-central1.run.app',
                    'generativelanguage.googleapis.com', 'autopush-cloudcode-pa.sandbox.googleapis.com',
                    'preprod-daily-cloudcode-pa.sandbox.googleapis.com')),
                ('controlled-gemini-api', ('play.googleapis.com', 'daily-cloudcode-pa.googleapis.com',
                    'cloudcode-pa.googleapis.com', 'oauth2.googleapis.com', 'www.googleapis.com',
                    'aicode.googleapis.com', 'www.gstatic.com'))):
            result = self.shell(denial_script % ', '.join(repr(host) for host in hosts),
                                **(environment | {'ANTIGRAVITY_CONTAINER_NETWORK_PROFILE': profile}))
            self.assert_success(result)
            self.assertIn('optional-hosts-denied', result.stdout)
            self.assertIn('policy-denied', result.stderr)
            self.assertIn(hosts[0], result.stderr)

    def test_provider_uses_real_proxy_and_cleans_resources(self):
        context, environment = self.provider_fixture()
        # An unrelated container with the same role label must survive cleanup.
        foreign = self.podman('create', '--network=none', '--label',
            'io.antigravity-container.egress=unrelated-fixture', '--volume',
            f'{self.base}:/unrelated:ro', '--entrypoint', '/bin/true', IMAGE)
        self.addCleanup(self.podman, 'rm', '--force', '--ignore', foreign)
        result = self.shell("""test "$HTTP_PROXY" = http://127.0.0.1:18080
test "$http_proxy" = "$HTTP_PROXY"
test "$NO_PROXY" = localhost,127.0.0.1,::1
test -z "${ALL_PROXY+x}"
test -z "${SSL_CERT_FILE+x}${REQUESTS_CA_BUNDLE+x}${CURL_CA_BUNDLE+x}${NODE_EXTRA_CA_CERTS+x}"
test ! -e /config/policy.json
test ! -e /logs/denials.jsonl
test "$(curl --fail --silent --show-error --max-time 10 --cacert cert.pem https://localhost.localdomain:8443/)" = controlled-production-proxy-ok
test "$(curl --fail --silent --show-error --max-time 10 --cacert cert.pem https://localhost.localdomain:8443/stream)" = abc
if curl --silent --show-error --max-time 3 https://localhost.localdomain:8443/; then exit 43; fi
if curl --silent --show-error --max-time 3 https://unapproved.test/; then exit 41; fi
if curl --location --fail --silent --show-error --max-time 3 --cacert cert.pem https://localhost.localdomain:8443/redirect; then exit 44; fi
if curl --fail --silent --show-error --max-time 3 https://localhost.localdomain.evil.test:8443/; then exit 45; fi
if curl --fail --silent --show-error --max-time 3 https://localhost.localdomain:8444/; then exit 46; fi
if curl --noproxy '' --fail --silent --show-error --max-time 3 https://127.0.0.1:8443/; then exit 47; fi
if curl --fail --silent --show-error --max-time 3 http://127.0.0.1:18080/admin; then exit 48; fi
if env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy curl --max-time 3 https://1.1.1.1/; then exit 42; fi
python3 - <<'PY'
import socket,ssl
connection=socket.create_connection(('127.0.0.1',18080),3)
connection.sendall(b'CONNECT localhost.localdomain:8443 HTTP/1.1\\r\\n\\r\\n')
response=b''
while not response.endswith(b'\\r\\n\\r\\n'): response+=connection.recv(1)
assert b'200' in response
context=ssl.create_default_context(cafile='cert.pem')
with context.wrap_socket(connection,server_hostname='localhost.localdomain') as secure:
    secure.sendall(b'GET /websocket HTTP/1.1\\r\\nHost: localhost.localdomain\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\\r\\nSec-WebSocket-Version: 13\\r\\n\\r\\n')
    response=b''
    while not response.endswith(b'\\r\\n\\r\\n'): response+=secure.recv(1)
    assert b'101' in response
    assert secure.recv(4)==b'\\x81\\x02ok'
PY
""", **environment)
        self.assert_success(result)
        self.assertIn('profile=controlled-test', result.stderr)
        self.assertFalse(list(self.runtime.iterdir()), 'session transport/configuration leaked')
        self.assertIn('policy-denied', result.stderr)
        self.assertNotIn('fixture-secret-token', result.stderr)
        ca_result = self.shell("""test "$SSL_CERT_FILE" = /antigravity-home/ca/bundle.pem
test "$REQUESTS_CA_BUNDLE" = "$SSL_CERT_FILE"
test "$CURL_CA_BUNDLE" = "$SSL_CERT_FILE"
test "$NODE_EXTRA_CA_CERTS" = "$SSL_CERT_FILE"
test ! -w "$SSL_CERT_FILE"
test "$(curl --fail --silent --show-error --max-time 10 https://localhost.localdomain:8443/)" = controlled-production-proxy-ok
""", **environment, ANTIGRAVITY_CONTAINER_TRUST_HOST_CA='1',
            ANTIGRAVITY_CONTAINER_CA_BUNDLE=str(context / 'cert.pem'))
        self.assert_success(ca_result)
        self.assertEqual((self.base / 'state/ca').stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.base / 'state/ca').stat().st_uid, os.getuid())
        self.assertFalse(list(self.runtime.iterdir()))
        self.assertEqual(self.owned_proxies(), [])
        self.podman('container', 'exists', foreign)

    def test_guarded_arguments_stdin_status_and_tty_both_state_modes(self):
        import pty
        context = self.base / 'invocation-fixture'
        context.mkdir()
        source = '''#!/usr/bin/python3
import errno,json,socket,sys
try: socket.socket(socket.AF_UNIX)
except OSError as error: assert error.errno==errno.EPERM
else: raise AssertionError('guard missing')
if sys.argv[1:]==['--version']:
 print('Synthetic invocation fixture'); sys.exit(0)
is_terminal=sys.stdin.isatty()
print(json.dumps({'argv':sys.argv[1:],'stdin':'' if is_terminal else sys.stdin.read(),'tty':is_terminal}),flush=True)
sys.exit(37)
'''
        (context / 'agy-fixture').write_text(source)
        (context / 'Containerfile').write_text(f'FROM {IMAGE}\nUSER root\nRUN rm -f /usr/local/bin/agy\nCOPY agy-fixture /usr/local/bin/agy\nRUN chmod 555 /usr/local/bin/agy\n')
        tag = 'localhost/antigravity-invocation-test-' + uuid.uuid4().hex
        self.addCleanup(self.podman, 'rmi', '--force', tag)
        self.podman('build', '--pull=never', '--tag', tag, str(context))
        for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
            environment = self.env | {'ANTIGRAVITY_CONTAINER_STATE_DIR': state, 'ANTIGRAVITY_CONTAINER_IMAGE': tag}
            self.ensure_qualification(environment)
            arguments = ['-p', 'space value', '', '--help']
            try:
                result = subprocess.run([str(self.wrapper), *arguments], cwd=self.project, env=environment,
                    input='synthetic stdin\n', capture_output=True, text=True, timeout=30)
            except subprocess.TimeoutExpired as error:
                self.fail(f'guarded pipe timed out; isolated={bool(state)} stdout={error.stdout!r} stderr={error.stderr!r}')
            self.assertEqual(result.returncode, 37, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout), {'argv':arguments, 'stdin':'synthetic stdin\n', 'tty':False})
            with self.subTest(terminal=True, isolated=bool(state)):
                reason = terminal_skip_reason(IMAGE)
                if reason:
                    self.skipTest(reason)
                master, slave = pty.openpty()
                proc = None
                try:
                    proc = subprocess.Popen([str(self.wrapper), '--tty-probe'], cwd=self.project, env=environment,
                        stdin=slave, stdout=slave, stderr=subprocess.PIPE)
                    os.close(slave); slave = -1
                    _, error = proc.communicate(timeout=30)
                    self.assertEqual(proc.returncode, 37, error.decode())
                    output = b''
                    while True:
                        try:
                            data = os.read(master, 65536)
                        except OSError:
                            break
                        if not data: break
                        output += data
                    records = [json.loads(line) for line in output.decode().splitlines() if line.startswith('{"argv"')]
                    self.assertEqual(records, [{'argv':['--tty-probe'], 'stdin':'', 'tty':True}])
                finally:
                    if proc is not None and proc.poll() is None:
                        proc.terminate()
                        try:
                            proc.communicate(timeout=25)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.communicate(timeout=5)
                    if slave >= 0: os.close(slave)
                    os.close(master)

    def test_cli_credentials_and_optional_controls_both_state_modes(self):
        _, environment = self.provider_fixture()
        keys = {'GEMINI_API_KEY': 'synthetic-g', 'GOOGLE_API_KEY': 'synthetic-other',
                'HTTPS_PROXY': 'http://host-proxy.invalid:3128', 'AGY_CLI_DISABLE_AUTO_UPDATE': 'false',
                'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/run/user/1000/bus', 'SSL_CERT_FILE': '/etc/hosts'}
        protected = ('test "$AGY_CLI_DISABLE_AUTO_UPDATE" = true; test -z "${DBUS_SESSION_BUS_ADDRESS+x}"; '
                     'test -z "${SSL_CERT_FILE+x}"; test "$ANTIGRAVITY_CONTAINER_CONFIG_DIR" = /antigravity-home/.gemini')
        for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
            for profile, credential in (('controlled-test', None), ('google-account', None),
                                        ('gemini-api', 'GEMINI_API_KEY')):
                with self.subTest(state=state, profile=profile):
                    checks = [f'test "${{{name}}}" = {value}' if name == credential else f'test -z "${{{name}+x}}"'
                              for name, value in keys.items() if name in ('GEMINI_API_KEY', 'GOOGLE_API_KEY')]
                    checks.append('test "$HTTPS_PROXY" = http://127.0.0.1:18080')
                    result = self.shell('\n'.join(checks) + '\n' + protected + '\n', **(environment | keys | {
                        'ANTIGRAVITY_CONTAINER_STATE_DIR': state, 'ANTIGRAVITY_CONTAINER_NETWORK_PROFILE': profile}))
                    self.assert_success(result)
            values = self.env | environment | {'ANTIGRAVITY_CONTAINER_STATE_DIR': state}
            result = subprocess.run([str(self.wrapper), '--version'], cwd=self.project, env=values, input='',
                                    text=True, capture_output=True, timeout=60)
            self.assert_success(result)
            self.assertEqual(result.stdout.strip(), '1.5.3')
            self.assertFalse(list(self.runtime.iterdir()))

    def test_actual_agy_tool_with_synthetic_gemini_api(self):
        context, environment = self.provider_fixture()
        # The controlled gemini-api profile resolves generativelanguage.googleapis.com
        # to the local synthetic endpoint; the fixture CA authorizes only it. No
        # account state, real key or external model is involved.
        for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
            with self.subTest(state=state):
                sentinel = self.project / 'agy-tool-sentinel'
                sentinel.unlink(missing_ok=True)
                script = ("GEMINI_API_KEY=synthetic-not-a-real-key agy --dangerously-skip-permissions --settings '{\"modelProvider\":\"gemini\"}' "
                          "-p fixture-tool-operation --print-timeout 90s </dev/null\n"
                          "test \"$(cat agy-tool-sentinel)\" = actual-agy-tool-ok\n")
                result = self.shell(script, **(environment | {'ANTIGRAVITY_CONTAINER_NETWORK_PROFILE': 'controlled-gemini-api'}),
                    ANTIGRAVITY_CONTAINER_STATE_DIR=state,
                    ANTIGRAVITY_CONTAINER_TRUST_HOST_CA='1', ANTIGRAVITY_CONTAINER_CA_BUNDLE=str(context / 'cert.pem'))
                self.assert_success(result)
                self.assertIn('fixture-tool-complete', result.stdout + result.stderr)
                self.assertEqual(sentinel.read_text(), 'actual-agy-tool-ok')

    def test_agy_tui_starts_and_quits_under_the_guard(self):
        import pty

        reason = terminal_skip_reason(IMAGE)
        if reason:
            self.skipTest(reason)
        for state in ('', self.env['ANTIGRAVITY_CONTAINER_STATE_DIR']):
            with self.subTest(state=state):
                environment = self.env | {'ANTIGRAVITY_CONTAINER_STATE_DIR': state}
                self.ensure_qualification(environment)
                master, slave = pty.openpty()
                proc = subprocess.Popen([str(self.wrapper)], cwd=self.project, env=environment | {'TERM': 'xterm-256color'},
                                        stdin=slave, stdout=slave, stderr=subprocess.PIPE)
                os.close(slave)
                output = b''
                def pump(seconds):
                    nonlocal output
                    deadline = time.monotonic() + seconds
                    while time.monotonic() < deadline:
                        ready, _, _ = select.select([master], [], [], 0.2)
                        if not ready:
                            continue
                        try:
                            data = os.read(master, 65536)
                        except OSError:
                            return
                        if not data:
                            return
                        output += data
                        if b'\x1b[6n' in data:
                            os.write(master, b'\x1b[24;1R')
                try:
                    pump(15)
                    for _ in range(2):
                        os.write(master, b'\x03')
                        time.sleep(0.5)
                    _, error = proc.communicate(timeout=30)
                    pump(1)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.communicate(timeout=5)
                    os.close(master)
                self.assertEqual(proc.returncode, 0, error.decode() + output.decode(errors='replace')[-2000:])
                self.assertIn('network mode=offline', error.decode())
                self.assertGreater(len(output), 1000)
