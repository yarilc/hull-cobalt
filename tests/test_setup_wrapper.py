"""Per-agent setup checks through this checkout's own wrapper.

These tests launch the wrapper or its managed launcher, so they use the
checkout's real profile and variable names. Wrappers differ in how they admit a
missing network mode (this wrapper defaults to provider and needs the saved
provider settings), so this file is per-agent and not part of the shared set;
module-level setup checks live in the shared tests/test_setup.py.
"""
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import REAL_PROFILE as PROFILE, REAL_ROOT as ROOT, REAL_WRAPPER as WRAPPER, \
    real_env as name, test_setting
from test_setup import FAKE_PODMAN_TEMPLATE, install_fake_systemctl, pty_run

COMMAND = PROFILE.name
CONFIG_HOME = PROFILE.config_home
PROVIDER_METHOD = next(iter(PROFILE.auth), 'none')
FAKE_PODMAN = FAKE_PODMAN_TEMPLATE.replace('@MAINTENANCE@', name('MAINTENANCE'))
# Ctrl+D ends an input prompt without racing signal delivery to the reader.
PTY_EOF = '\x04'
# The checkout's own setup modules run in a separate process: this test process
# has already imported the shared modules of the fixture profile.
HARNESS = r'''
import importlib.util, json, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'setup'))
import common
spec = importlib.util.spec_from_file_location('sandbox_setup', root / 'setup/setup.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
request = json.loads(sys.argv[2])
if request['op'] == 'defaults':
    print(json.dumps(common.defaults(Path(request['installation']))))
elif request['op'] == 'basic':
    # Keep the questionnaire and release transaction while stubbing engine work.
    setup.verify_socket = lambda *args: None
    setup.verify_engine = lambda *args: None
    setup.reverify_toolchains = lambda *args: None
    if 'source' in request:
        setup.SOURCE = Path(request['source'])
    if 'ca_bundle' in request:
        setup.system_ca_bundle = lambda: request['ca_bundle']
    def prepare(value, previous, release, env, images, refresh, *args, **kwargs):
        assert refresh and images['runtime']
        if request.get('fail_refresh'):
            assert previous
            print('Injected refresh failure after selecting a candidate')
            raise SystemExit(19)
        value['proxy_image'] = 'a' * 64
    def smoke(value, release, selinux):
        assert common.load(release / 'setup.json') == value
        if request.get('fail_smoke'):
            raise setup.SetupError('synthetic candidate smoke failure')
    setup.prepare_artifacts = prepare
    setup.smoke = smoke
    setup.main(advanced=False)
elif request['op'] == 'basic-authenticate':
    def refuse(*args, **kwargs):
        raise AssertionError('basic setup asked a question or started a session')
    setup.yes = refuse
    setup.run = refuse
    print('STATUS=' + setup.authenticate(request['value'], Path(request['release']), offer_login=False))
else:
    value = request['value']
    install = Path(value['installation'])
    (install / 'releases').mkdir(mode=0o700, parents=True, exist_ok=True)
    release = install / 'releases' / request['name']
    release.mkdir(mode=0o700)
    setup.copy_inputs(release)
    common.save(release / 'setup.json', value)
    setup.activate(install, release, Path(value['command']))
    print(json.dumps(str(release)))
'''


class SetupWrapperTests(unittest.TestCase):
    def setUp(self):
        parent = test_setting('TEST_TMPDIR') or test_setting('TEST_STATE_ROOT')
        if not parent:
            parent = '/home/node' if Path('/home/node').is_dir() else str(Path.home())
        self.tmp = tempfile.TemporaryDirectory(prefix='sandbox-setup-wrapper-', dir=parent)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / 'home'
        self.home.mkdir(mode=0o700)
        self.workspace = self.base / 'workspace with spaces'
        self.workspace.mkdir()
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.log = self.base / 'calls.jsonl'
        runtime = self.base / 'runtime'
        runtime.mkdir(mode=0o700)
        self.env = {'PATH': str(self.bin) + ':' + os.environ['PATH'], 'HOME': str(self.home),
                    'SETUP_TEST_LOG': str(self.log), 'XDG_RUNTIME_DIR': str(runtime)}
        fake = self.bin / 'podman'
        fake.write_text(FAKE_PODMAN)
        fake.chmod(0o700)
        install_fake_systemctl(self.bin)
        self.value = self.harness(op='defaults', installation=str(self.base / 'installed'))
        self.value.update(network='unrestricted', auth=PROVIDER_METHOD, endpoint='local',
                          command=str(self.bin / COMMAND))

    def harness(self, **request):
        result = subprocess.run([sys.executable, '-I', '-c', HARNESS, str(ROOT), json.dumps(request)],
                                env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def release(self, name='first'):
        """Install and activate a release of this checkout with the current preferences."""
        return Path(self.harness(op='release', name=name, value=self.value))

    def answers(self, **changes):
        value = self.value | changes
        result = [('Protected native installation directory', value['installation']),
                  ('Network mode', value['network'])]
        if value['network'] == 'provider':
            result += [('Acknowledge that allowed provider hosts', 'yes')]
        elif value['network'] == 'mirror':
            result += [('Acknowledge that approved mirror upstreams', 'yes')]
        if value['network'] in ('provider', 'unrestricted') and PROFILE.auth:
            result += [('Authentication method', value['auth'])]
        result += [('State mode', 'isolated'), ('Private isolated state directory', str(self.base / 'state'))]
        if PROFILE.approval_bypass_env:
            result += [('Enable ' + PROFILE.display_name + ' permission bypass', 'no')]
        result += [('Use parent-directory worktree scope', 'no'), ('Agent memory limit', ''),
                   ('Agent CPU limit', ''), ('Agent process limit', ''), ('Session lifetime in seconds', ''),
                   ('Trust a host CA bundle', 'no'),
                   ('Managed launch command path', value['command']), ('Podman launch endpoint', value['endpoint'])]
        if value['network'] in ('mirror', 'provider'):
            result += [('Private native egress runtime directory', str(self.base / 'egress'))]
        return result

    def test_setup_entry_rejects_pipes_and_mixed_arguments_but_help_is_independent(self):
        for args in (['--container-setup'], ['--container-setup', '--version'],
                     ['--container-shell', '--container-setup'], ['--container-advanced-setup'],
                     ['--container-advanced-setup', '--version'], ['--container-shell', '--container-advanced-setup'],
                     ['--container-setup', '--container-advanced-setup']):
            with self.subTest(args=args):
                result = subprocess.run(['bash', str(WRAPPER), *args],
                                        env=self.env, capture_output=True, text=True, cwd=self.workspace)
                self.assertNotEqual(result.returncode, 0)
        for args in (['--container-setup', '--container-help'], ['--container-help', '--container-setup'],
                     ['--container-advanced-setup', '--container-help'],
                     ['--container-help', '--container-advanced-setup']):
            with self.subTest(args=args):
                result = subprocess.run(['bash', str(WRAPPER), *args], env=self.env | {
                    name('NETWORK'): 'invalid'}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0)
                self.assertIn('--container-setup', result.stdout)
                self.assertIn('--container-advanced-setup', result.stdout)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_missing_mode_keeps_help_setup_and_fixed_qualification_dispatch(self):
        cases = (
            (['--container-setup'], 'requires an interactive terminal'),
            (['--container-setup', '--version'], 'must be used alone'),
            (['--container-advanced-setup'], 'requires an interactive terminal'),
            (['--container-advanced-setup', '--version'], 'must be used alone'),
            (['--container-setup', '--container-advanced-setup'], 'must be used alone'),
            (['--container-qualify'], 'qualification requires an explicit same-host Unix endpoint'),
            (['--container-qualify', 'application'], 'must be used alone'),
            (['--container-qualify-probe', 'application'], 'must be used alone'),
            (['--container-qualify-probe'], 'setup required:'),
        )
        for mode in (None, ''):
            env = self.env.copy()
            if mode is not None:
                env[name('NETWORK')] = mode
            for args, message in cases:
                with self.subTest(mode=mode, args=args):
                    result = subprocess.run(['/bin/bash', str(WRAPPER), *args],
                                            cwd=self.workspace, env=env, text=True,
                                            capture_output=True, timeout=10)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(result.stdout, '')
                    if args != ['--container-qualify-probe']:
                        self.assertNotIn('setup required:', result.stderr)
            result = subprocess.run(['/bin/bash', str(WRAPPER), '--container-setup', '--container-advanced-setup',
                                     '--container-qualify', '--container-help'],
                                    cwd=self.workspace, env=env | {PROFILE.approval_bypass_env: 'invalid'},
                                    text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Container options:', result.stdout)
            self.assertIn('--container-advanced-setup', result.stdout)
            code, output = pty_run(['/bin/bash', str(WRAPPER)],
                                   env, self.workspace, [])
            self.assertEqual(code, 1, output)
            self.assertIn('setup required:', output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    BASIC_QUESTIONS = [('Agent memory limit', ''), ('Agent CPU limit', ''),
                       ('Agent process limit', ''), ('Trust a host CA bundle', '')]
    PROVIDER_NOTICE = 'Acknowledge that allowed provider hosts'

    def basic_run(self, release, answers):
        request = {'op': 'basic', 'source': str(release), 'fail_refresh': True}
        return pty_run([sys.executable, '-I', '-c', HARNESS, str(ROOT), json.dumps(request)],
                       self.env, self.workspace, answers)

    def test_basic_pty_reuses_acknowledgement_after_failed_refresh(self):
        # The saved release is unrestricted; basic setup still selects Antigravity's provider defaults.
        release = self.release()
        record = Path(self.value['installation']) / 'network-acknowledgements.json'
        for first in (True, False):
            with self.subTest(first=first):
                answers = ([(self.PROVIDER_NOTICE, 'yes')] if first else []) + self.BASIC_QUESTIONS
                code, output = self.basic_run(release, answers)
                self.assertEqual(code, 19, output)
                self.assertEqual(self.PROVIDER_NOTICE in output, first, output)
                for line in ('network: provider', 'auth: account', 'protected profile: google-account',
                             'yolo: True', 'config_dir: ' + str(self.home / CONFIG_HOME),
                             'memory_limit: 6g', 'cpu_limit: 4', 'pids_limit: 1024', 'trust_ca: False',
                             'Injected refresh failure after selecting a candidate'):
                    self.assertIn(line, output)
                for prompt in ('Protected native installation directory', 'Network mode', 'Authentication method',
                               'State mode', 'Enable ' + PROFILE.display_name + ' permission bypass',
                               'Use parent-directory worktree scope', 'Session lifetime in seconds', 'CA bundle file',
                               'Managed launch command path', 'Podman launch endpoint',
                               'Private native egress runtime directory', 'instead of reusing valid artifacts',
                               'Apply this installation and authorize', 'sign-in now?'):
                    self.assertNotIn(prompt, output)
                self.assertEqual(json.loads(record.read_text()), ['provider'])
                self.assertEqual((release.parent.parent / 'current').resolve(), release)
                self.assertEqual(list(release.parent.iterdir()), [release])

    def test_basic_requires_a_verified_service_without_asking_or_mutating(self):
        result, output = pty_run(['bash', str(WRAPPER), '--container-setup'],
                                 self.env, self.workspace, [])
        self.assertEqual(result, 1, output)
        self.assertIn('No verified same-host Podman launch service', output)
        self.assertIn('--container-advanced-setup', output)
        self.assertNotIn('Continue with unrestricted networking', output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_basic_rerun_keeps_saved_gemini_method(self):
        self.value['auth'] = 'gemini'
        release = self.release()
        code, output = self.basic_run(release, [(self.PROVIDER_NOTICE, 'yes')] + self.BASIC_QUESTIONS)
        self.assertEqual(code, 19, output)
        for line in ('network: provider', 'auth: gemini', 'protected profile: gemini-api'):
            self.assertIn(line, output)
        self.assertNotIn('Authentication method', output)

    def test_podman_machine_basic_setup_restores_gemini_preferences_and_keeps_them_on_failed_smoke(self):
        installation = self.home / '.local/lib' / PROFILE.name
        project = self.workspace / 'worktree'
        project.mkdir()
        host_root = self.base / 'sandboxes'
        wrapper_data = host_root / PROFILE.name
        host_root.mkdir(mode=0o700)
        wrapper_data.mkdir(mode=0o700)
        preferences = wrapper_data / 'preferences.json'
        preferences.write_text(json.dumps({
            'schema_version': 1, 'wrapper': PROFILE.name, 'network': 'provider', 'auth': 'gemini',
            'state_mode': 'isolated', 'yolo': False, 'worktree': True, 'trust_ca': False,
            'memory_limit': '8g', 'cpu_limit': '3', 'pids_limit': '1024', 'run_timeout': '30',
        }))
        preferences.chmod(0o600)
        bundle = self.base / 'guest-ca.crt'
        bundle.write_text('synthetic guest CA bundle')
        env = self.env | {'WRAPPER_HOST_SANDBOX_DIR': str(host_root), 'WRAPPER_HOST_CA_TRUST': '1'}
        questions = self.BASIC_QUESTIONS[:-1]
        command = [sys.executable, '-I', '-c', HARNESS, str(ROOT)]
        request = {'op': 'basic', 'ca_bundle': str(bundle)}

        code, output = pty_run(command + [json.dumps(request)], env, project,
                               [(self.PROVIDER_NOTICE, 'yes'), *questions])
        self.assertEqual(code, 0, output)
        for line in ('Loaded portable wrapper preferences', 'protected profile: gemini-api',
                     'Host CA trust (from Podman Machine setup): enabled.',
                     'enforced agent budgets: cpu, memory, pids', 'Sandbox: ready'):
            self.assertIn(line, output)
        for prompt in ('Authentication method', 'Trust a host CA bundle?', 'CA bundle file'):
            self.assertNotIn(prompt, output)
        current = (installation / 'current').resolve(strict=True)
        setup_json = current / 'setup.json'
        settings = setup_json.read_bytes()
        value = json.loads(settings)
        self.assertEqual((value['network'], value['auth']), ('provider', 'gemini'))
        self.assertEqual(value['state_dir'], str(wrapper_data / 'state'))
        self.assertTrue(value['worktree'])
        self.assertTrue(value['yolo'])
        self.assertEqual(value['run_timeout'], '30')
        self.assertEqual((value['memory_limit'], value['cpu_limit'], value['pids_limit']), ('6g', '4', '1024'))
        self.assertEqual((value['trust_ca'], value['ca_bundle']), (True, str(bundle)))
        saved = preferences.read_bytes()
        self.assertEqual(json.loads(saved)['auth'], 'gemini')
        self.assertNotIn('ca_bundle', json.loads(saved))
        releases = set(current.parent.iterdir())
        record = installation / 'network-acknowledgements.json'
        self.assertEqual(json.loads(record.read_text()), ['provider'])

        changed_budgets = [('Agent memory limit', '7g'), ('Agent CPU limit', '1'), ('Agent process limit', '256')]
        code, output = pty_run(command + [json.dumps(request | {'fail_smoke': True})],
                               env, project, changed_budgets)
        self.assertEqual(code, 1, output)
        for line in ('memory_limit: 7g', 'cpu_limit: 1', 'pids_limit: 256', 'synthetic candidate smoke failure'):
            self.assertIn(line, output)
        self.assertNotIn(self.PROVIDER_NOTICE, output)
        self.assertEqual((installation / 'current').resolve(strict=True), current)
        self.assertEqual(set(current.parent.iterdir()), releases)
        self.assertEqual(setup_json.read_bytes(), settings)
        self.assertEqual(preferences.read_bytes(), saved)

    def test_basic_account_sign_in_is_named_without_a_prompt(self):
        # Antigravity's account method has no login command: sign-in happens in interactive agy.
        self.assertEqual(PROFILE.auth['account']['login_args'], [])
        release = self.release()
        value = self.value | {'network': 'provider', 'auth': 'account'}
        request = {'op': 'basic-authenticate', 'value': value, 'release': str(release)}
        for windows in (False, True):
            with self.subTest(windows=windows):
                env = self.env | ({'WRAPPER_WINDOWS_SETUP': '1'} if windows else {})
                result = subprocess.run([sys.executable, '-I', '-c', HARNESS, str(ROOT), json.dumps(request)],
                                        env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('STATUS=pending', result.stdout)
                self.assertNotIn('sign-in now?', result.stdout)
                self.assertIn('Existing shared account credentials may already be usable', result.stdout)
                command = COMMAND + '.ps1' if windows else shlex.quote(value['command'])
                self.assertIn('Next authentication action: ' + command
                              + ' (sign in inside the interactive session', result.stdout)
        self.assertFalse(self.calls())

    def test_pty_questionnaire_before_invalid_provider_runtime_and_missing_image(self):
        env = self.env | {name('NETWORK'): 'provider', 'SETUP_TEST_MISSING': '1',
                          'SETUP_TEST_ENGINE': 'true linux false'}
        answers = self.answers() + [('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
        code, output = pty_run(['bash', str(WRAPPER), '--container-advanced-setup'], env,
                               self.workspace, answers)
        self.assertEqual(code, 1, output)
        self.assertIn('prepare/build missing image', output)
        self.assertIn('cancelled before', output)
        self.assertFalse(Path(self.value['installation']).exists())
        self.assertFalse(any(c['args'][0] in ('build', 'pull', 'tag') for c in self.calls()))

    def test_setup_plan_names_unenforced_budgets_without_a_question(self):
        rlimit = ('agent process budget enforced through the process rlimit (1024 tasks of the session user, '
                  'threads included): cgroup controller pids is not delegated')
        for controllers, kernel, notices in (
                ('[memory pids]', None, ['agent CPU budget not enforced: cgroup controller cpu']),
                ('[cpu pids]', None, ['agent memory budget not enforced: cgroup controller memory']),
                ('[cpu memory]', None, [rlimit]),
                ('[cpu memory]', '5.10.0-28-amd64', ['agent process budget not enforced: cgroup controller pids',
                                                     'kernel 5.10.0-28-amd64 counts the process rlimit per user']),
                ('[cpu memory pids]', None, []),
                ('[cpuset cpu io memory hugetlb pids rdma]', 'cgroupfs',
                 ['enforced agent budgets: none',
                  'agent memory budget not enforced: the rootless engine uses the cgroupfs cgroup manager',
                  'agent CPU budget not enforced: the rootless engine uses the cgroupfs cgroup manager',
                  'agent process budget enforced through the process rlimit (1024 tasks of the session user, '
                  'threads included): the rootless engine uses the cgroupfs cgroup manager'])):
            with self.subTest(controllers=controllers, kernel=kernel):
                env = self.env | {name('NETWORK'): 'provider', 'SETUP_TEST_MISSING': '1',
                                  'SETUP_TEST_ENGINE': 'true linux false', 'SETUP_TEST_CONTROLLERS': controllers}
                if kernel == 'cgroupfs':
                    env['SETUP_TEST_CGROUP_MANAGER'] = kernel
                elif kernel:
                    env['SETUP_TEST_KERNEL'] = kernel
                answers = self.answers() + [('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
                code, output = pty_run(['bash', str(WRAPPER), '--container-advanced-setup'], env,
                                       self.workspace, answers)
                self.assertEqual(code, 1, output)
                if kernel != 'cgroupfs':
                    self.assertIn('enforced agent budgets: ' + ', '.join(controllers[1:-1].split()), output)
                for notice in notices:
                    self.assertIn(notice, output)
                if not notices:
                    self.assertNotIn('budget not enforced', output)
                    self.assertNotIn('process rlimit', output)
                # This questionnaire selects unrestricted mode, which has no proxy.
                self.assertNotIn('proxy memory budget', output)
                self.assertNotIn('proxy process budget', output)
                self.assertIn('cancelled before', output)

    def test_setup_without_a_launch_service_offers_only_unrestricted_networking(self):
        # As in a Podman machine distribution: no socket and a failing user manager.
        (self.bin / 'systemctl').write_text('#!/bin/sh\nexit 1\n')
        runtime = str(self.base / 'wslg-runtime-dir')
        env = self.env | {'XDG_RUNTIME_DIR': runtime, 'SETUP_TEST_MISSING': '1'}
        answers = [('Protected native installation directory', self.value['installation']),
                   ('Continue with unrestricted networking', 'yes')]
        if PROFILE.auth:
            answers += [('Authentication method', PROVIDER_METHOD)]
        answers += [('State mode', 'isolated'), ('Private isolated state directory', str(self.base / 'state'))]
        if PROFILE.approval_bypass_env:
            answers += [('Enable ' + PROFILE.display_name + ' permission bypass', 'no')]
        answers += [('Use parent-directory worktree scope', 'no'), ('Agent memory limit', ''),
                    ('Agent CPU limit', ''), ('Agent process limit', ''), ('Session lifetime in seconds', ''),
                    ('Trust a host CA bundle', 'no'), ('Managed launch command path', self.value['command']),
                    ('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
        code, output = pty_run(['bash', str(WRAPPER), '--container-advanced-setup'], env, self.workspace, answers)
        self.assertEqual(code, 1, output)
        for text in ('No same-host Podman launch service answers', 'network: unrestricted', 'endpoint: local',
                     'cancelled before'):
            self.assertIn(text, output)
        for text in ('Network mode [', 'Delegate the host Podman API', 'Podman launch endpoint', runtime):
            self.assertNotIn(text, output)
        self.assertFalse(Path(self.value['installation']).exists())
        # Declining ends setup before any engine query or installation change.
        self.log.unlink(missing_ok=True)
        code, output = pty_run(['bash', str(WRAPPER), '--container-advanced-setup'], env, self.workspace,
                               answers[:1] + [('Continue with unrestricted networking', 'no')])
        self.assertEqual(code, 1, output)
        self.assertIn('Unrestricted networking not confirmed', output)
        self.assertIn('CONTAINER_HOST', output)
        self.assertFalse(self.calls())
        self.assertFalse(Path(self.value['installation']).exists())

    def test_questionnaire_cancellation_has_no_mutation(self):
        code, output = pty_run(['bash', str(WRAPPER), '--container-advanced-setup'],
                               self.env, self.workspace, [('Protected native installation directory', None)])
        self.assertEqual(code, 130, output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication(self):
        socket_path = str(self.base / 'podman.sock')
        service = socket.socket(socket.AF_UNIX)
        self.addCleanup(service.close)
        service.bind(socket_path)
        endpoint = 'unix://' + socket_path
        env = self.env | {'SETUP_TEST_MISSING': '1', 'SETUP_TEST_SOCKET': socket_path, 'CONTAINER_HOST': endpoint}
        command = ['bash', str(WRAPPER), '--container-advanced-setup']
        answers = self.answers(network='mirror', endpoint=endpoint)
        installation = Path(self.value['installation'])
        record = installation / 'network-acknowledgements.json'
        # Declining on a fresh installation records nothing and changes nothing.
        code, output = pty_run(command, env, self.workspace, answers[:2] + [
            ('Acknowledge that approved mirror upstreams', 'no'), ('Network mode', PTY_EOF),
        ])
        self.assertEqual(code, 130, output)
        self.assertIn('Mirror mode not acknowledged; choose the network mode again.', output)
        self.assertNotIn('Private native egress runtime directory', output)
        self.assertNotIn('Authentication method', output)
        self.assertFalse(installation.exists())

        # Accepting records mirror alone at once; the next question is state, not authentication.
        code, output = pty_run(command, env, self.workspace, answers[:3] + [('State mode', PTY_EOF)])
        self.assertEqual(code, 130, output)
        self.assertIn('Approved dependency upstreams can see the request paths and timing', output)
        self.assertNotIn('Authentication method', output)
        self.assertEqual(json.loads(record.read_text()), ['mirror'])
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.assertFalse((installation / 'current').exists())
        self.assertFalse((installation / 'releases').exists())

        # The mirror acceptance does not cover provider.
        code, output = pty_run(command, env, self.workspace, answers[:1] + [
            ('Network mode', 'provider'), ('Acknowledge that allowed provider hosts', 'no'), ('Network mode', PTY_EOF),
        ])
        self.assertEqual(code, 130, output)
        self.assertIn('Provider mode not acknowledged; choose the network mode again.', output)
        self.assertEqual(json.loads(record.read_text()), ['mirror'])

        # A later mirror run skips the recorded notice and reaches the plan without authentication.
        code, output = pty_run(command, env, self.workspace, [
            answer for answer in answers if not answer[0].startswith('Acknowledge')
        ] + [('Refresh prepared images', 'no'), ('Apply this installation', 'no')])
        self.assertEqual(code, 1, output)
        self.assertNotIn('Approved dependency upstreams can see the request paths and timing', output)
        self.assertNotIn('Acknowledge that approved mirror upstreams', output)
        self.assertIn('network: mirror', output)
        self.assertIn('Private native egress runtime directory', output)
        self.assertIn('cancelled before', output)
        self.assertNotIn('Authentication method', output)
        self.assertFalse((installation / 'current').exists())
        self.assertFalse((self.base / 'state').exists())
        self.assertFalse(any(c['args'][0] in ('build', 'pull', 'tag') for c in self.calls()))

    def test_managed_real_wrapper_admits_saved_modes_and_preserves_network_overrides(self):
        release = self.release()
        command = Path(self.value['command'])
        # Only the presence of the guard manifest is checked before the engine;
        # the shared helper validates the installation later.
        (release / 'network/bin').mkdir(mode=0o700, exist_ok=True)
        (release / 'network/bin/guard.sha256').write_text('c' * 64 + '\n')
        for mode in ('offline', 'mirror', 'provider', 'unrestricted'):
            saved = self.value | {'network': mode, 'auth': 'none' if mode in ('offline', 'mirror') else PROVIDER_METHOD,
                                 'endpoint': 'default' if mode != 'unrestricted' else 'local',
                                 'state_dir': str(self.base / 'state'),
                                 'runtime_dir': str(self.base / 'egress'),
                                 'proxy_image': 'sha256:' + 'b' * 64}
            (release / 'setup.json').write_text(json.dumps(saved))
            for override in (None, '', 'unrestricted', 'invalid'):
                with self.subTest(saved_mode=mode, override=override):
                    self.log.unlink(missing_ok=True)
                    env = self.env | {'SETUP_TEST_FAIL': 'query'}
                    if override is not None:
                        env[name('NETWORK')] = override
                    result = subprocess.run([str(command), '--version'], cwd=self.workspace,
                                            env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertEqual(result.stdout, '')
                    # The empty override selects the provider default, never the saved mode;
                    # Saved offline and mirror modes have no provider settings.
                    if override == '' and mode in ('offline', 'mirror'):
                        self.assertIn('setup required: provider sessions', result.stderr)
                        self.assertFalse(self.calls())
                    elif override == 'invalid':
                        self.assertIn('must be offline, mirror, provider, or unrestricted', result.stderr)
                        self.assertFalse(self.calls())
                    else:
                        # Deliberately fail the first engine query: reaching it
                        # proves admission without faking restricted readiness.
                        self.assertIn('cannot query Podman', result.stderr)
                        self.assertEqual(len(self.calls()), 1)
                        self.assertEqual(self.calls()[0]['args'][0], 'info')
                        endpoint = self.calls()[0]['endpoint']
                        self.assertEqual(bool(endpoint), mode != 'unrestricted')
                    self.assertFalse((self.base / 'state').exists())
                    self.assertFalse((self.home / CONFIG_HOME).exists())
        # Without the guard manifest the provider default gives setup guidance.
        (release / 'network/bin/guard.sha256').unlink()
        self.log.unlink(missing_ok=True)
        result = subprocess.run([str(command), '--version'], cwd=self.workspace, env=self.env | {name('NETWORK'): ''},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn('setup required: provider sessions need a protected installation', result.stderr)
        self.assertFalse(self.calls())

    def test_managed_help_bypasses_corrupt_json_python_and_podman(self):
        release = self.release()
        command = Path(self.value['command'])
        (release / 'setup.json').write_text('invalid preferences')
        help_bin = self.base / 'help-bin'
        help_bin.mkdir()
        (help_bin / 'cat').symlink_to(shutil.which('cat'))
        for option in ('--container-setup', '--container-advanced-setup'):
            with self.subTest(option=option):
                result = subprocess.run(['/bin/bash', str(command), option, '--container-help'],
                                        env={'PATH': str(help_bin), 'HOME': str(self.home)},
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('--container-setup', result.stdout)
                self.assertIn('--container-advanced-setup', result.stdout)
        self.assertFalse(self.calls())

    def test_managed_rerun_reviews_saved_defaults_without_inheriting_launch_values(self):
        release = self.release()
        command = Path(self.value['command'])
        for mode in ('unrestricted', 'offline'):
            with self.subTest(mode=mode):
                saved = self.value | {'network': mode, 'auth': 'none' if mode == 'offline' else PROVIDER_METHOD,
                                      'endpoint': 'default' if mode == 'offline' else 'local'}
                (release / 'setup.json').write_text(json.dumps(saved))
                code, output = pty_run([str(command), '--container-advanced-setup'],
                                       self.env | {name('NETWORK'): 'invalid'}, self.workspace,
                                       [('Protected native installation directory', ''), ('Network mode', PTY_EOF)])
                self.assertEqual(code, 130, output)
                self.assertIn('Network mode [' + mode + ']', output)
        self.assertFalse(self.calls())


if __name__ == '__main__':
    unittest.main()
