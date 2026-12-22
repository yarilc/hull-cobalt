"""Opt-in real WSL setup acceptance; no credentials or user-service mutations."""
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
import uuid

from sandbox_profile import REAL_PROFILE
from test_setup import pty_run


def raw_pty_run(command, env, cwd, steps, timeout):
    """Like pty_run, but each step writes exact bytes after an optional pause.

    The interactive agent reads keys in raw mode, where pty_run's trailing
    newline would select a menu entry instead of letting Ctrl+C quit.
    """
    import pty, select, signal, time
    master, slave = pty.openpty()
    proc = subprocess.Popen(command, env=env, cwd=cwd, stdin=slave, stdout=slave, stderr=slave,
                            start_new_session=True)
    os.close(slave)
    output = b''
    offset = 0
    deadline = time.monotonic() + timeout

    def pump(until):
        nonlocal output
        while time.monotonic() < until:
            ready, _, _ = select.select([master], [], [], 0.1)
            if not ready:
                if proc.poll() is not None:
                    return False
                continue
            try:
                chunk = os.read(master, 65536)
            except OSError:
                chunk = b''
            if not chunk:
                return False
            output += chunk
        return True

    try:
        for prompt, data, pause in steps:
            while prompt.encode() not in output[offset:]:
                if time.monotonic() >= deadline or not pump(time.monotonic() + 0.2) and prompt.encode() not in output[offset:]:
                    raise AssertionError('PTY prompt timeout: ' + prompt + '\n' + output.decode(errors='replace'))
            offset = len(output)
            pump(time.monotonic() + pause)
            os.write(master, data)
        while pump(min(deadline, time.monotonic() + 1)):
            if time.monotonic() >= deadline:
                raise AssertionError('PTY completion timeout\n' + output.decode(errors='replace'))
        return proc.wait(timeout=max(1, deadline - time.monotonic())), output.decode(errors='replace')
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        os.close(master)

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^ARG AGY_VERSION=(\S+)$', (ROOT / 'Containerfile').read_text(), re.M).group(1)


@unittest.skipUnless(os.environ.get('HULL_RUNTIME_TESTS') == '1', 'requires real rootless WSL engine')
class SetupRuntime(unittest.TestCase):
    def assert_qualification_unchanged(self, original, path):
        saved = json.loads(original)
        current_bytes = path.read_bytes()
        if saved['reusable']:
            self.assertEqual(current_bytes, original)
            return
        current = json.loads(current_bytes)
        for field in ('schema', 'identity', 'fingerprint', 'checks', 'reusable'):
            self.assertEqual(current[field], saved[field], field)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='setup-acceptance-', dir=os.environ['HULL_TEST_STATE_ROOT'])
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / 'home'
        self.home.mkdir(mode=0o700)
        self.workspace = self.base / 'workspace with spaces'
        self.workspace.mkdir()
        self.root = self.base / 'installation'
        self.command = self.base / 'bin/hull-cobalt'
        self.env = {'PATH': os.environ['PATH'], 'HOME': str(self.home),
                    'CONTAINER_HOST': os.environ['CONTAINER_HOST']}
        self.tags = set()
        self.addCleanup(self.clean_tags)
        self.real_podman = shutil.which('podman')
        self.proxy_selection = self.base / 'test-proxy-image'
        self.proxy_selection.write_text(self.build_proxy(ROOT / 'network'))
        prepared_proxy = self.proxy_selection.read_text()
        prepared_runtime = subprocess.check_output([self.real_podman, 'image', 'inspect',
            '--format', '{{.Id}}', os.environ.get('HULL_COBALT_IMAGE', 'localhost/hull-cobalt:latest')],
            env=self.env, text=True).strip()
        # Route prepared lookups to the requested runtime and disposable proxy.
        # Do not retag or replace any operator-owned image.
        shim_dir = self.base / 'test-engine'
        shim_dir.mkdir()
        shim = shim_dir / 'podman'
        self.reject_qualification = self.base / 'reject-qualification'
        shim.write_text('#!/usr/bin/env python3\nimport os,sys\nfrom pathlib import Path\n'
            + 'args=sys.argv[1:]\n'
            + "if args[:2] == ['network','create'] and args[-1].startswith("
            + repr(REAL_PROFILE.name + '-qualification-') + '):\n'
            + ' if Path(' + repr(str(self.reject_qualification)) + ').exists():\n'
            + "  print('synthetic qualification network refusal', file=sys.stderr); sys.exit(23)\n"
            + "if args[:2] == ['image','exists'] and args[-1] in " + repr(('localhost/hull-cobalt:latest', prepared_runtime)) + ":\n"
            + ' sys.exit(1 if Path(' + repr(str(self.base / 'withhold-runtime')) + ').exists() else 0)\n'
            + "if args[:2] == ['image','inspect'] and '{{.Id}}' in args and args[-1] in " + repr(('localhost/hull-cobalt:latest', prepared_runtime)) + ":\n"
            + ' print(' + repr(prepared_runtime) + '); sys.exit(0)\n'
            + "if args[:2] == ['image','exists'] and args[-1] in " + repr(('localhost/hull-cobalt-egress:local', prepared_proxy)) + ": sys.exit(0)\n"
            + "if args[:2] == ['image','inspect'] and '{{.Id}}' in args and args[-1] in " + repr(('localhost/hull-cobalt-egress:local', prepared_proxy)) + ":\n"
            + ' print(Path(' + repr(str(self.proxy_selection)) + ').read_text().strip()); sys.exit(0)\n'
            + 'os.execv(' + repr(self.real_podman) + ',[' + repr(self.real_podman) + ',*args])\n')
        shim.chmod(0o700)
        self.env['PATH'] = str(shim_dir) + ':' + self.env['PATH']

    def build_proxy(self, context):
        tag = 'localhost/antigravity-setup-tls-test:' + uuid.uuid4().hex
        self.tags.add(tag)
        result = subprocess.run([self.real_podman, 'build', '--pull=never', '--tag', tag,
                                 '--file', str(context / 'Containerfile'), str(context)],
                                env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return subprocess.check_output([self.real_podman, 'image', 'inspect', '--format', '{{.Id}}', tag],
                                       env=self.env, text=True).strip()

    def clean_tags(self):
        for path in self.root.glob('releases/*/setup.json'):
            self.tags.add(json.loads(path.read_text())['image'])
            for kind in ('engine', 'toolchain', 'proxy'):
                self.tags.add(REAL_PROFILE.image(kind, 'setup-' + path.parent.name))
        for tag in self.tags:
            subprocess.run(['podman', 'image', 'rm', tag], capture_output=True, timeout=30)

    def acknowledged(self):
        """Modes whose acknowledgement this installation has recorded; setup asks only for the others."""
        record = self.root / 'network-acknowledgements.json'
        return set(json.loads(record.read_text())) if record.exists() else set()

    def answers(self, mode, ca=False, method='gemini', state='isolated', signin=()):
        answers = [('Protected native installation directory', str(self.root)), ('Network mode', mode)]
        if mode == 'mirror' and mode not in self.acknowledged():
            answers += [('Acknowledge that approved mirror upstreams', 'yes')]
        if mode in ('provider', 'unrestricted'):
            answers += [('Authentication method', method)]
        if state == 'isolated':
            answers += [('State mode', 'isolated'), ('Private isolated state directory', str(self.base / 'state'))]
        else:
            answers += [('State mode', 'shared'), ('Shared Antigravity configuration directory', '')]
        answers += [
                    ('Enable Antigravity permission bypass', 'no'),
                    ('Use parent-directory worktree scope', 'no'), ('Agent memory limit', ''),
                    ('Agent CPU limit', ''), ('Agent process limit', ''), ('Session lifetime in seconds', ''),
                    ('Trust a host CA bundle', 'yes' if ca else 'no')]
        if ca:
            # The engine and the runner both see the bundle at this native path.
            bundle = self.base / 'ca-bundle.pem'
            shutil.copyfile('/etc/ssl/certs/ca-certificates.crt', bundle)
            answers += [('CA bundle file', str(bundle))]
        answers += [('Managed launch command path', str(self.command)),
                    ('Podman launch endpoint', self.env['CONTAINER_HOST'])]
        if mode in ('mirror', 'provider'):
            answers += [('Private native egress runtime directory', str(self.base / 'egress'))]
        answers += [('Refresh prepared images', 'no'), ('Apply this installation', 'yes')]
        return answers + list(signin)

    def setup_run(self, mode, source=ROOT, ca=False, method='gemini', state='isolated', signin=None):
        if signin is None:
            # The account method ends with the interactive sign-in offer; decline it.
            signin = [('account sign-in now?', 'no')] if mode in ('provider', 'unrestricted') and method == 'account' else []
        answers = self.answers(mode, ca=ca, method=method, state=state, signin=signin)
        # The full questionnaire with explicit refresh and apply answers is advanced setup.
        return pty_run(['bash', str(source / 'hull-cobalt.sh'), '--hull-advanced-setup'],
                       self.env, self.workspace, answers, timeout=240)

    def check_managed_account_bootstrap(self, release, launch_env):
        profile = REAL_PROFILE.policy_profile('account')
        env = launch_env | {REAL_PROFILE.env('NETWORK_PROFILE'): profile}
        marker = 'ANTIGRAVITY_BOOTSTRAP_INPUT_OK'
        report_dir = release / 'qualification'
        before = set(report_dir.glob('*.json'))
        self.assertEqual(len(before), 1)

        def launch():
            return subprocess.run([str(self.command), '--hull-shell'], cwd=self.workspace,
                                  env=env, input='printf ' + marker + '\n',
                                  capture_output=True, text=True, timeout=360)

        self.reject_qualification.touch()
        try:
            refused = launch()
        finally:
            self.reject_qualification.unlink()
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn('status=qualification-required', refused.stderr)
        self.assertIn('synthetic qualification network refusal', refused.stderr)
        self.assertNotIn(marker, refused.stdout)
        self.assertEqual(set(report_dir.glob('*.json')), before)

        qualified = launch()
        self.assertEqual(qualified.returncode, 0, qualified.stdout + qualified.stderr)
        progress = 'running local qualification before starting the session'
        self.assertIn(progress, qualified.stderr)
        self.assertIn(marker, qualified.stdout)
        reports = set(report_dir.glob('*.json')) - before
        self.assertEqual(len(reports), 1)
        report = reports.pop()
        original_evidence = report.read_bytes()
        evidence = json.loads(original_evidence)
        self.assertEqual((evidence['identity']['mode'], evidence['identity']['profile']), ('provider', profile))

        repeated = launch()
        self.assertEqual(repeated.returncode, 0, repeated.stdout + repeated.stderr)
        self.assertIn(marker, repeated.stdout)
        if evidence['reusable']:
            self.assertNotIn(progress, repeated.stderr)
        else:
            self.assertIn(progress, repeated.stderr)
        self.assert_qualification_unchanged(original_evidence, report)

    def test_fresh_provider_new_terminal_rerun_offline_and_failed_update(self):
        # Regression: a caller-owned 0755 root from manual installation is
        # protected but not private. Preserve it without chmod or replacement.
        self.root.mkdir(mode=0o755)
        manual = self.root / 'manual-install-marker'
        manual.write_text('preserve existing installation')
        code, output = self.setup_run('provider', ca=True)
        self.assertEqual(code, 0, output)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o755)
        self.assertEqual(manual.read_text(), 'preserve existing installation')
        self.assertIn('Sandbox: ready', output)
        self.assertIn('Authentication: pending', output)
        self.assertIn('Sandbox qualification: locally-qualified', output)
        self.assertNotIn('Acknowledge that allowed provider hosts', output)
        self.assertEqual(self.acknowledged(), set())
        self.assertFalse((self.root / 'network-acknowledgements.json').exists())
        release = (self.root / 'current').resolve()
        reports = list((release / 'qualification').glob('*.json'))
        self.assertEqual(len(reports), 1)
        report = reports[0]
        identity = json.loads(report.read_bytes())['identity']
        self.assertEqual((identity['mode'], identity['profile']), ('provider', REAL_PROFILE.policy_profile('gemini')))
        self.assertEqual(report.stat().st_mode & 0o777, 0o600)
        first = json.loads((release / 'setup.json').read_text())
        self.tags.add(first['image'])
        self.assertEqual(first['network'], 'provider')
        self.assertEqual(first['schema'], 3)
        self.assertRegex(first['engine_image'], r'^sha256:[0-9a-f]{64}$')
        self.assertNotIn('podman', first)
        self.assertNotIn('podman_socket', first)
        guard = (release / 'network/bin/hull-egress-guard').read_bytes()
        # No exported wrapper/network settings in this fresh launch environment.
        launch_env = {'PATH': self.env['PATH'], 'HOME': self.env['HOME']}
        result = subprocess.run([str(self.command), '--version'], cwd=self.workspace,
                                env=launch_env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=360)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(VERSION, result.stdout)
        self.assertIn('enforced revision=abi3-seccomp-mux-v2', result.stderr)
        self.assertRegex(result.stderr, r'(INFO\[\d+\] Should restart: false|level=info msg="Should restart: false")')
        self.assertNotRegex(result.stderr, r'ERRO\[\d+\] Should restart: false')
        self.assertNotIn('level=error msg="Should restart: false"', result.stderr)
        self.check_managed_account_bootstrap(release, launch_env)
        original_report = report.read_bytes()
        # An otherwise complete candidate with historical proxy readiness must
        # fail smoke before changing the managed current release.
        old_source = self.base / 'old-proxy-source'
        shutil.copytree(release, old_source)
        proxy_source = old_source / 'network/proxy.py'
        current_source = proxy_source.read_text()
        outdated_source = current_source.replace(' tls={ENFORCEMENT}', '')
        self.assertNotEqual(outdated_source, current_source)
        proxy_source.write_text(outdated_source)
        current_proxy = self.proxy_selection.read_text()
        self.proxy_selection.write_text(self.build_proxy(old_source / 'network'))
        old_candidates = set(self.root.joinpath('releases').iterdir())
        code, output = self.setup_run('provider', source=old_source)
        self.assertNotEqual(code, 0, output)
        self.assertIn('setup incomplete', output)
        self.assertEqual((self.root / 'current').resolve(), release)
        self.assert_qualification_unchanged(original_report, report)
        self.assertEqual(set(self.root.joinpath('releases').iterdir()), old_candidates)
        # Provider selection does not create an acknowledgement, including after a failed candidate.
        self.assertNotIn('Acknowledge that allowed provider hosts', output)
        self.assertEqual(self.acknowledged(), set())
        self.proxy_selection.write_text(current_proxy)
        for line in output.splitlines():
            if 'Prepared runtime image tag: ' in line:
                self.tags.add(line.split('Prepared runtime image tag: ', 1)[1].strip())
        code, output = self.setup_run('provider')
        self.assertEqual(code, 0, output)
        self.assertNotIn('Acknowledge that allowed provider hosts', output)
        second = (self.root / 'current').resolve()
        self.assertNotEqual(release, second)
        self.assertEqual((second / 'network/bin/hull-egress-guard').read_bytes(), guard)
        self.assertNotIn('Packaged guard', output)
        self.assertTrue(release.exists())
        self.assert_qualification_unchanged(original_report, report)
        self.assertTrue(list((second / 'qualification').glob('*.json')))
        code, output = self.setup_run('offline')
        self.assertEqual(code, 0, output)
        self.assertIn('Authentication: not applicable', output)
        active = (self.root / 'current').resolve()
        offline_reports = list((active / 'qualification').glob('*.json'))
        self.assertEqual(len(offline_reports), 1)
        offline_report = offline_reports[0].read_bytes()
        self.assertEqual(json.loads(offline_report)['identity']['mode'], 'offline')
        self.assertEqual((active / 'network/bin/hull-egress-guard').read_bytes(), guard)
        # A reviewed update with an intentionally failing smoke must not activate.
        source = self.base / 'failed-source'
        shutil.copytree(active, source)
        (source / 'setup/smoke.py').write_text('import sys\nsys.exit(42)\n')
        before = set(self.root.joinpath('releases').iterdir())
        code, output = self.setup_run('offline', source=source)
        self.assertNotEqual(code, 0, output)
        self.assertEqual((self.root / 'current').resolve(), active)
        self.assert_qualification_unchanged(offline_report, offline_reports[0])
        self.assertEqual(set(self.root.joinpath('releases').iterdir()), before)
        self.assertFalse((self.root / '.setup.lock').exists())
        # Capture only setup-owned tags from failure reporting for cleanup.
        for line in output.splitlines():
            if 'Prepared runtime image tag: ' in line:
                self.tags.add(line.split('Prepared runtime image tag: ', 1)[1].strip())

    def test_unrestricted_fresh_setup_and_shell(self):
        code, output = self.setup_run('unrestricted')
        self.assertEqual(code, 0, output)
        release = (self.root / 'current').resolve()
        self.assertFalse((release / 'network/bin').exists())
        result = subprocess.run([str(self.command), '--hull-shell'], cwd=self.workspace,
                                env={'PATH': self.env['PATH'], 'HOME': self.env['HOME']},
                                input='printf SETUP_SHELL_OK\n', capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SETUP_SHELL_OK', result.stdout)
        # Move the managed command through the actual wizard, then verify that
        # no obsolete host entry point is left behind in the former workspace.
        previous_command = self.command
        self.command = self.base / 'relocated-bin/hull-cobalt'
        code, output = self.setup_run('unrestricted')
        self.assertEqual(code, 0, output)
        self.assertFalse(previous_command.exists())
        result = subprocess.run([str(self.command), '--version'], cwd=previous_command.parent,
                                env={'PATH': self.env['PATH'], 'HOME': self.env['HOME']},
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(VERSION, result.stdout)

    def launch_version(self):
        return subprocess.run([str(self.command), '--version'], cwd=self.workspace,
                              env={'PATH': self.env['PATH'], 'HOME': self.env['HOME']},
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    def saved(self):
        saved = json.loads(((self.root / 'current').resolve() / 'setup.json').read_text())
        self.tags.add(saved['image'])
        return saved

    def test_shared_state_choice_launches_with_host_gemini(self):
        code, output = self.setup_run('unrestricted', state='shared')
        self.assertEqual(code, 0, output)
        saved = self.saved()
        self.assertEqual(saved['state_dir'], '')
        self.assertEqual(saved['config_dir'], str(self.home / '.gemini'))
        result = subprocess.run([str(self.command), '--hull-shell'], cwd=self.workspace,
                                env={'PATH': self.env['PATH'], 'HOME': self.env['HOME']},
                                input='test "$HULL_COBALT_CONFIG_DIR" = "$HOME/.gemini"\n'
                                      'touch "$HOME/.gemini/shared-marker"\nprintf SHARED_OK\n',
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SHARED_OK', result.stdout)
        self.assertTrue((self.home / '.gemini/shared-marker').exists())
        self.assertEqual((self.home / '.gemini').stat().st_mode & 0o777, 0o700)

    def test_provider_gemini_transcript(self):
        # Operator-style provider run with the gemini method and no key set.
        code, output = self.setup_run('provider', method='gemini')
        self.assertEqual(code, 0, output)
        for host in ('oauth2.googleapis.com', 'cloudcode-pa.googleapis.com', 'daily-cloudcode-pa.googleapis.com',
                     'www.googleapis.com', 'aicode.googleapis.com', 'www.gstatic.com', 'play.googleapis.com',
                     'generativelanguage.googleapis.com'):
            self.assertIn(host, output)
        self.assertNotIn('Acknowledge that allowed provider hosts', output)
        self.assertIn('maintenance', output)
        self.assertIn('Sandbox: ready', output)
        self.assertIn('Authentication: pending', output)
        self.assertIn('Authentication pending. Supply GEMINI_API_KEY', output)
        saved = self.saved()
        self.assertEqual((saved['network'], saved['auth']), ('provider', 'gemini'))
        result = self.launch_version()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(VERSION, result.stdout)
        (ROOT / '.test-state').mkdir(exist_ok=True)
        (ROOT / '.test-state/setup-gemini-transcript.txt').write_text(output)

    def test_provider_account_sign_in_declined_and_accepted(self):
        code, output = self.setup_run('provider', method='account')
        self.assertEqual(code, 0, output)
        self.assertIn('Run Antigravity account sign-in now? It opens Antigravity interactively', output)
        self.assertIn('Next authentication action: ' + str(self.command), output)
        self.assertIn('sign in inside the interactive session', output)
        self.assertIn('Authentication: pending', output)
        self.assertEqual(self.saved()['auth'], 'account')
        (ROOT / '.test-state').mkdir(exist_ok=True)
        (ROOT / '.test-state/setup-account-declined-transcript.txt').write_text(output)
        # Accepting starts agy itself through the installed wrapper; quit it
        # from the sign-in screen with two Ctrl+C. No account is used.
        steps = [(prompt, (answer + '\n').encode(), 0)
                 for prompt, answer in self.answers('provider', method='account')]
        steps += [('account sign-in now?', b'yes\n', 0), ('currently not signed in', b'\x03', 3),
                  ('again to exit', b'\x03', 1)]
        code, output = raw_pty_run(['bash', str(ROOT / 'hull-cobalt.sh'), '--hull-advanced-setup'],
                                   self.env, self.workspace, steps, timeout=240)
        (ROOT / '.test-state/setup-account-accepted-transcript.txt').write_text(output)
        self.assertEqual(code, 0, output)
        self.assertIn('network mode=provider', output)
        self.assertIn('enforced revision=abi3-seccomp-mux-v2', output)
        self.assertRegex(output, 'interactive sign-in session exited successfully|Login did not complete')
        self.assertEqual(self.saved()['auth'], 'account')
