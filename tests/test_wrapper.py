"""Antigravity-specific launcher checks: the real entry script with Antigravity's agent part.

The launcher behavior is tested once, for every wrapper, by the shared
tests/test_launcher.py against fixture agent parts. These cases cover what only
Antigravity's own profile and agent part show: the approval bypass hook and its
help, the entrypoint as the restricted application, the fixed session settings
and the API key that follows the selected policy profile.
"""
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-cobalt.sh'
FAKE = (ROOT / 'tests/fake_podman.py').read_text()
sys.path.insert(0, str(ROOT / 'tests'))
from test_launcher import build_inputs_hash, synthetic_install  # noqa: E402

EXEC = '/usr/local/bin/hull-cobalt-entrypoint'
RELAY = ['/usr/bin/python3', '-I', '/opt/hull-egress/relay.py']
BYPASS = '--dangerously-skip-permissions'
TRUE = ('1', 'true', 'TrUe', 'yes', 'YeS')
FALSE = ('', '0', 'false', 'FaLsE', 'no', 'nO')
LABEL_HASH = build_inputs_hash(ROOT, ('container-entrypoint.sh',))


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='cobalt-',
                                               dir=os.environ.get('HULL_TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        podman = self.bin / 'podman'
        podman.write_text(FAKE)
        podman.chmod(0o755)
        self.project = self.base / 'parent with spaces' / 'my project'
        self.project.mkdir(parents=True)
        self.log = self.base / 'calls.jsonl'
        self.state = self.base / 'isolated'
        self.home = self.base / 'host-home'
        self.library = self.home / '.local/share/hull-toolchains'
        # The shared launcher tests cover the session container engine; these
        # checks start without it (always-start-session-engine, design D8).
        self.env = {'PATH': str(self.bin) + ':' + os.environ['PATH'], 'HOME': str(self.home),
                    'HULL_COBALT_NETWORK': 'unrestricted', 'HULL_COBALT_MAINTENANCE': '1', 'HULL_COBALT_ENGINE': '0',
                    'FAKE_LABEL_HASH': LABEL_HASH, 'FAKE_LOG': str(self.log)}
        fstype = subprocess.run(['findmnt', '-n', '-o', 'FSTYPE', '-T', str(self.base)],
                                text=True, capture_output=True).stdout.strip()
        if fstype in ('virtiofs', 'drvfs', '9p', 'vboxsf', 'fuse.osxfs'):
            # The core keeps guest cache and scratch off host shares, as the reference's test_wrapper.py does.
            native_tmp = tempfile.TemporaryDirectory(prefix='hull-cobalt-native-')
            self.addCleanup(native_tmp.cleanup)
            native_base = Path(native_tmp.name)
            (native_base / 'cache').mkdir(mode=0o700)
            (native_base / 'state').mkdir(mode=0o700)
            self.env['XDG_CACHE_HOME'] = str(native_base / 'cache')
            self.env['XDG_STATE_HOME'] = str(native_base / 'state')

    def run_wrapper(self, *args, wrapper=WRAPPER, **env):
        self.log.unlink(missing_ok=True)
        return subprocess.run([str(wrapper), *args], cwd=self.project, env=self.env | env, input='input payload',
                              text=True, capture_output=True, timeout=30)

    def calls(self):
        return [json.loads(s) for s in self.log.read_text().splitlines()] if self.log.exists() else []

    def agent_create(self):
        return next(c for c in self.calls() if c[0] == 'create' and not any('.egress=' in a for a in c))

    @staticmethod
    def environment(create):
        return [create[i + 1] for i, arg in enumerate(create) if arg == '--env']

    @staticmethod
    def command(create):
        """Everything after the image: the entrypoint's arguments."""
        return create[next(i for i, a in enumerate(create) if a.startswith('localhost/hull-cobalt')) + 1:]

    def toolchain_index(self, entries):
        sys.path.insert(0, str(ROOT / 'setup'))
        import toolchains
        base = toolchains.base_reference(ROOT)
        self.library.mkdir(parents=True, mode=0o700, exist_ok=True)
        entry = {'version': '1', 'default': True, 'commands': ['tool'], 'requires': [], 'notes': [],
                 'check': ['tool'], 'source': {}, 'verified': {'base': base, 'date': '2026-11-14'}}
        (self.library / 'index.json').write_text(json.dumps(
            {'schema': 1, 'toolchains': [{**entry, **value} for value in entries]}))

    def test_help_documents_the_agent_variables_and_the_provider_hosts(self):
        result = subprocess.run(['/bin/bash', str(WRAPPER), '--hull-help'], cwd=self.project,
                                env={'PATH': '/usr/bin:/bin', 'HOME': self.env['HOME']},
                                text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        for text in ('HULL_COBALT_YOLO', BYPASS, 'GEMINI_API_KEY', 'no D-Bus session or keyring',
                     'gemini-api: generativelanguage.googleapis.com',
                     'google-account: oauth2.googleapis.com, cloudcode-pa.googleapis.com, '
                     'daily-cloudcode-pa.googleapis.com, www.googleapis.com, aicode.googleapis.com, '
                     'www.gstatic.com, play.googleapis.com'):
            self.assertIn(text, result.stdout)
        self.assertLess(result.stdout.index('HULL_COBALT_NETWORK'), result.stdout.index('HULL_COBALT_YOLO'))
        self.assertIn('Host Podman delegation was removed: HULL_COBALT_PODMAN=1 stops startup.',
                      result.stdout)
        self.assertFalse(self.log.exists())

    def test_approval_bypass_keeps_session_hardening(self):
        for isolated, yolo in itertools.product((False, True), ('0', '1')):
            with self.subTest(isolated=isolated, yolo=yolo):
                result = self.run_wrapper('-p', 'test', HULL_COBALT_YOLO=yolo,
                                          HULL_COBALT_STATE_DIR=str(self.state) if isolated else '')
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.agent_create()
                self.assertEqual(BYPASS in create, yolo == '1')
                self.assertFalse(any('podman.sock' in argument for argument in create))
                self.assertEqual(create[-2:], ['-p', 'test'])
                self.assertIn('--cap-drop=all', create)
                self.assertEqual([arg for arg in create if arg.startswith('--security-opt')],
                                 ['--security-opt=no-new-privileges'])
                self.assertNotIn('--privileged', create)

    def test_yolo_values_and_shell_mode(self):
        for shell, value in itertools.product((False, True), TRUE + FALSE):
            with self.subTest(shell=shell, value=value):
                options = ['--hull-shell'] if shell else []
                result = self.run_wrapper(*options, '-p', 'prompt with spaces', '', HULL_COBALT_YOLO=value)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = ['-p', 'prompt with spaces', '']
                if not shell and value in TRUE:
                    expected.insert(0, BYPASS)
                self.assertEqual(self.command(self.agent_create())[-len(expected):], expected)
                self.assertEqual(BYPASS in self.agent_create(), not shell and value in TRUE)
        result = self.run_wrapper(BYPASS, '-p', 'prompt', HULL_COBALT_YOLO='false')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.command(self.agent_create()), [BYPASS, '-p', 'prompt'])
        for value in ('maybe', ' true '):
            with self.subTest(invalid=value):
                result = self.run_wrapper(HULL_COBALT_YOLO=value)
                self.assertEqual(result.returncode, 1)
                self.assertIn('HULL_COBALT_YOLO', result.stderr)
                self.assertFalse(any(c[0] in ('build', 'create') for c in self.calls()))

    def test_unrestricted_sessions_use_the_image_entrypoint(self):
        result = self.run_wrapper('-p', 'x')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        self.assertNotIn('--entrypoint', create)
        self.assertNotIn(EXEC, create)
        self.assertEqual(self.command(create), ['-p', 'x'])

    def test_fixed_settings_win_over_toolchain_and_forwarded_variables(self):
        self.toolchain_index([{'name': 'noisy', 'path': ['/toolchains/noisy/bin'],
                               'env': {'AGY_CLI_DISABLE_AUTO_UPDATE': 'false'}}])
        result = self.run_wrapper(DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1000/bus',
                                  AGY_CLI_DISABLE_AUTO_UPDATE='false',
                                  HULL_COBALT_ENV_VARS='AGY_CLI_DISABLE_AUTO_UPDATE DBUS_SESSION_BUS_ADDRESS')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        environment = self.environment(create)
        settings = [e for e in environment if e.startswith('AGY_CLI_DISABLE_AUTO_UPDATE')]
        # Both names are reserved: the forwarding list skips them with a notice.
        self.assertEqual(settings, ['AGY_CLI_DISABLE_AUTO_UPDATE=true'])
        self.assertFalse(any(e.startswith('DBUS_SESSION_BUS_ADDRESS') for e in environment))
        self.assertIn('DBUS_SESSION_BUS_ADDRESS', [create[i + 1] for i, a in enumerate(create) if a == '--unsetenv'])
        for name in ('AGY_CLI_DISABLE_AUTO_UPDATE', 'DBUS_SESSION_BUS_ADDRESS'):
            self.assertIn(f'skipping {name}', result.stderr)

    def test_unrestricted_api_key_only_by_explicit_name(self):
        result = self.run_wrapper('-p', 'x', GEMINI_API_KEY='host-key')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('GEMINI_API_KEY', self.environment(self.agent_create()))
        result = self.run_wrapper('-p', 'x', GEMINI_API_KEY='host-key', HULL_COBALT_ENV_VARS='GEMINI_API_KEY')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        self.assertIn('GEMINI_API_KEY', self.environment(create))
        self.assertNotIn('host-key', ' '.join(create))

    def test_unrestricted_godebug_is_only_forwarded_by_name(self):
        sentinel = 'host-only-tlsechgrease=1'
        result = self.run_wrapper('-p', 'x', GODEBUG=sentinel)
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        self.assertFalse(any(e == 'GODEBUG' or e.startswith('GODEBUG=') for e in self.environment(create)))
        result = self.run_wrapper('-p', 'x', GODEBUG=sentinel, HULL_COBALT_ENV_VARS='GODEBUG')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        environment = self.environment(create)
        self.assertIn('GODEBUG', environment)
        self.assertFalse(any(e.startswith('GODEBUG=') for e in environment))
        self.assertNotIn(sentinel, ' '.join(create))


class RestrictedTests(WrapperTests):
    """Inspect restricted launch arguments through a synthetic installation."""
    def setUp(self):
        super().setUp()
        self.wrapper = synthetic_install(self.base, ROOT, WRAPPER.name)
        shutil.copyfile(ROOT / 'container-entrypoint.sh', self.wrapper.parent / 'container-entrypoint.sh')
        self.policy = self.wrapper.parent / 'agent/policies/default.json'
        self.policy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'agent/policies/default.json', self.policy)
        self.runtime = self.base / 'runtime'
        self.runtime.mkdir(mode=0o700)
        self.restricted = {'GEMINI_API_KEY': 'host-key', 'FAKE_NETWORK': '1',
                           'FAKE_INFO': 'true linux true', 'CONTAINER_HOST': 'unix:///run/service.sock'}

    def run_offline(self, *args, **env):
        return self.run_wrapper(*args, wrapper=self.wrapper, HULL_COBALT_NETWORK='offline',
                                **(self.restricted | env))

    def run_mirror(self, *args, **env):
        return self.run_wrapper(*args, wrapper=self.wrapper, HULL_COBALT_NETWORK='mirror',
                                HULL_COBALT_NETWORK_RUNTIME_DIR=str(self.runtime),
                                HULL_COBALT_EGRESS_IMAGE='sha256:' + 'e' * 64, **(self.restricted | env))

    def run_provider(self, *args, profile='gemini-api', **env):
        return self.run_wrapper(*args, wrapper=self.wrapper, HULL_COBALT_NETWORK='provider',
                                HULL_COBALT_NETWORK_PROFILE=profile,
                                HULL_COBALT_NETWORK_POLICY=str(self.policy),
                                HULL_COBALT_NETWORK_RUNTIME_DIR=str(self.runtime),
                                HULL_COBALT_EGRESS_IMAGE='sha256:' + 'e' * 64, **(self.restricted | env))

    def tail(self, create, relay_mode=None):
        """Check the relay prefix and return the application after the guard's mode separator."""
        command = create[create.index('--') + 1:]
        prefix = RELAY + [relay_mode] if relay_mode else []
        self.assertEqual(command[:len(prefix)], prefix)
        return command[len(prefix):]

    def restricted_modes(self):
        # Mirror sessions run the CONNECT frontend beside the mirror (hull-ref-21).
        return ((self.run_offline, None), (self.run_mirror, '--mirror-with-provider'),
                (self.run_provider, '--mirror-with-provider'))

    def test_restricted_application_is_the_entrypoint(self):
        for (run, relay_mode), yolo in itertools.product(self.restricted_modes(), ('', '1')):
            with self.subTest(mode=run.__name__, yolo=yolo):
                result = run('-p', 'hello world', '', HULL_COBALT_YOLO=yolo)
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.agent_create()
                self.assertEqual(self.tail(create, relay_mode), [EXEC, *([BYPASS] if yolo else []), '-p', 'hello world', ''])
                self.assertIn('AGY_CLI_DISABLE_AUTO_UPDATE=true', self.environment(create))

    def test_offline_forwards_no_api_key_by_default(self):
        result = self.run_offline('-p', 'x')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('GEMINI_API_KEY', self.environment(self.agent_create()))
        # Only an explicit forwarding list sends it, by name (contract M5/U13).
        result = self.run_offline('-p', 'x', HULL_COBALT_ENV_VARS='GEMINI_API_KEY')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        self.assertIn('GEMINI_API_KEY', self.environment(create))
        self.assertNotIn('host-key', ' '.join(create))

    def test_provider_api_key_per_profile(self):
        for profile in ('gemini-api', 'google-account'):
            with self.subTest(profile=profile):
                result = self.run_provider('-p', 'x', profile=profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f'network profile={profile}', result.stderr)
                create = self.agent_create()
                self.assertEqual('GEMINI_API_KEY' in self.environment(create), profile == 'gemini-api')
                self.assertNotIn('host-key', ' '.join(create))

    def test_operator_profile_receives_no_api_key(self):
        value = json.loads(self.policy.read_text())
        value['profiles']['custom-api'] = json.loads(json.dumps(value['profiles']['gemini-api']))
        self.policy.write_text(json.dumps(value))
        result = self.run_provider('-p', 'x', profile='custom-api')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('network profile=custom-api', result.stderr)
        self.assertNotIn('GEMINI_API_KEY', self.environment(self.agent_create()))

    def test_account_profile_never_receives_the_api_key(self):
        result = self.run_provider('-p', 'x', profile='google-account', HULL_COBALT_ENV_VARS='GEMINI_API_KEY')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('GEMINI_API_KEY', self.environment(self.agent_create()))
        self.assertIn('GEMINI_API_KEY', result.stderr)

    def test_restricted_shell_receives_no_agent_arguments(self):
        for run, relay_mode in self.restricted_modes():
            with self.subTest(mode=run.__name__):
                result = run('--hull-shell', '-c', 'echo ok', HULL_COBALT_YOLO='1')
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.agent_create()
                self.assertEqual(self.tail(create, relay_mode), ['/bin/bash', '-c', 'echo ok'])
                self.assertNotIn(BYPASS, create)

    def test_qualification_probe_receives_no_agent_arguments(self):
        # The offline probe only accepts the qualification gate's scratch layout.
        installation = self.wrapper.parent
        for name in ('qualification_probe.py', 'qualification_runtime.py'):
            shutil.copyfile(ROOT / 'network' / name, installation / 'network' / name)
        phase = installation.parent / ('.hull-cobalt-qualification-' + 'e' * 32 + '-test') / 'isolated'
        self.project, home = phase / 'project', phase / 'home'
        for path in (phase.parent, phase, self.project, home):
            path.mkdir(mode=0o700)
        input_file = phase / 'input.json'
        input_file.write_text('{}')
        input_file.chmod(0o600)
        # The gate keeps the probe's guest cache and scratch below its fixture home, as in the reference.
        result = self.run_offline('--hull-qualify-probe', HULL_COBALT_YOLO='1', HOME=str(home),
                                  XDG_CACHE_HOME='', XDG_STATE_HOME='',
                                  HULL_COBALT_STATE_DIR=str(phase / 'state'),
                                  HULL_COBALT_QUALIFICATION_INPUT=str(input_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.agent_create()
        self.assertEqual(self.tail(create), ['/usr/bin/python3', '-I', '/opt/hull-egress/qualification_probe.py',
                                             'probe'])
        for argument in (BYPASS, EXEC):
            self.assertNotIn(argument, create)

    # The unrestricted cases of the parent class run once, there.
    test_help_documents_the_agent_variables_and_the_provider_hosts = None
    test_approval_bypass_keeps_session_hardening = None
    test_yolo_values_and_shell_mode = None
    test_unrestricted_sessions_use_the_image_entrypoint = None
    test_fixed_settings_win_over_toolchain_and_forwarded_variables = None
    test_unrestricted_api_key_only_by_explicit_name = None
    test_unrestricted_godebug_is_only_forwarded_by_name = None

    def test_restricted_sessions_pass_godebug_without_grease_ech(self):
        cases = ((self.run_offline, {}, 'offline'), (self.run_mirror, {}, 'mirror'),
                 (self.run_provider, {'profile': 'google-account'}, 'provider-google-account'),
                 (self.run_provider, {'profile': 'gemini-api'}, 'provider-gemini-api'))
        sentinel = 'host-only-tlsechgrease=1'
        for run, options, label in cases:
            for shell in (False, True):
                with self.subTest(mode=label, shell=shell):
                    args = ('--hull-shell', '-c', 'true') if shell else ('-p', 'x')
                    result = run(*args, **(options | {'GODEBUG': sentinel}))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    create = self.agent_create()
                    environment = self.environment(create)
                    self.assertEqual([e for e in environment if e == 'GODEBUG' or e.startswith('GODEBUG=')],
                                     ['GODEBUG=tlsechgrease=0'])
                    self.assertNotIn(sentinel, ' '.join(create))

    def test_restricted_godebug_wins_over_toolchain_and_forwarding(self):
        self.toolchain_index([{'name': 'go', 'path': ['/toolchains/go/bin'],
                               'env': {'GODEBUG': 'tlsechgrease=1'}}])
        for run, _ in self.restricted_modes():
            with self.subTest(mode=run.__name__):
                result = run('-p', 'x', GODEBUG='host-only-tlsechgrease=1', HULL_COBALT_ENV_VARS='GODEBUG')
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.agent_create()
                environment = self.environment(create)
                values = [e for e in environment if e.startswith('GODEBUG=')]
                self.assertIn('GODEBUG=tlsechgrease=1', values)
                self.assertEqual(values[-1], 'GODEBUG=tlsechgrease=0')
                self.assertNotIn('GODEBUG', environment)
                self.assertNotIn('host-only-tlsechgrease=1', ' '.join(create))
                self.assertIn('HULL_COBALT_ENV_VARS: skipping GODEBUG', result.stderr)


if __name__ == '__main__':
    unittest.main()
