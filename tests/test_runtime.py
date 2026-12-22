"""Opt-in checks against real rootless Podman; never uses real Google credentials."""
import errno
import signal
import json
import os
from pathlib import Path
import platform
import pty
import select
import shutil
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'network'))
import agent_budgets  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-cobalt.sh'
IMAGE = os.environ.get('HULL_COBALT_IMAGE', 'localhost/hull-cobalt:latest')
ENGINE_IMAGE = os.environ.get('HULL_COBALT_ENGINE_IMAGE', 'localhost/hull-cobalt-engine:latest')
# A small local image the library copies into its store (pinned, already in the engine).
DEFAULT_SAMPLES = {
    'x86_64': 'docker.io/library/alpine@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1',
    'aarch64': 'docker.io/library/alpine@sha256:b5ac4df5e99669dffdfe70f57cf3002dc86c84de66424814811c8c035428ed4a',
    'arm64': 'docker.io/library/alpine@sha256:b5ac4df5e99669dffdfe70f57cf3002dc86c84de66424814811c8c035428ed4a',
}
SAMPLE = os.environ.get('HULL_TEST_ENGINE_SAMPLE',
                        DEFAULT_SAMPLES.get(platform.machine(), DEFAULT_SAMPLES['x86_64']))
ENABLED = os.environ.get('HULL_RUNTIME_TESTS') == '1'


def engine_budgets(env):
    """Delegated controllers and process mechanism of the engine, by the launcher's rule."""
    def info(template):
        return subprocess.run(['podman', 'info', '--format', template], env=env, check=True,
                              capture_output=True, text=True, timeout=60).stdout.strip()
    delegated = agent_budgets.delegated(info('{{.Host.CgroupControllers}}'), info('{{.Host.CgroupManager}}'))
    return delegated, agent_budgets.process_mechanism(delegated, info('{{.Host.Kernel}}'))



def start_crowd(test, env, count):
    """A container of the caller holding count sleeping processes, removed at cleanup."""
    name = 'antigravity-test-crowd-' + uuid.uuid4().hex[:12]
    test.addCleanup(subprocess.run, ['podman', 'rm', '--force', '--time', '0', '--ignore', name],
                    env=env, capture_output=True, timeout=60)
    subprocess.run(['podman', 'run', '--detach', '--rm', '--name', name, '--userns=keep-id',
                    '--user', f'{os.getuid()}:{os.getgid()}', '--network=none', '--entrypoint', '/bin/sh', IMAGE,
                    '-c', f'i=0; while [ $i -lt {count} ]; do sleep 600 & i=$((i + 1)); done; wait'],
                   env=env, check=True, capture_output=True, text=True, timeout=60)
    deadline = time.monotonic() + 60
    while True:
        top = subprocess.run(['podman', 'top', name, 'pid'], env=env, capture_output=True, text=True, timeout=30)
        # The header line, the shell and its sleeping children.
        if len(top.stdout.splitlines()) >= count + 2 or time.monotonic() > deadline:
            break
        time.sleep(0.5)
    test.assertGreaterEqual(len(top.stdout.splitlines()), count + 2, top.stdout + top.stderr)
    return name

def terminal_run(command, answers, timeout=40):
    """Drive a command through a terminal, answering prompts with dummy input."""
    master, slave = pty.openpty()
    proc = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    output = b''
    answered = 0
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            if select.select([master], [], [], 0.1)[0]:
                try:
                    data = os.read(master, 65536)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not data:
                    break
                output += data
            if answered < len(answers):
                prompt, answer = answers[answered]
                if prompt.encode() in output:
                    os.write(master, answer.encode() + b'\n')
                    answered += 1
            if proc.poll() is not None:
                # Drain any last terminal output before EOF.
                if not select.select([master], [], [], 0)[0]:
                    break
        else:
            proc.terminate()
            raise AssertionError('terminal command timed out: ' + output.decode(errors='replace'))
        return proc.wait(timeout=5), output.decode(errors='replace')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)


@unittest.skipUnless(ENABLED, 'set HULL_RUNTIME_TESTS=1 to use the local Podman service')
class RuntimeTests(unittest.TestCase):
    def setUp(self):
        base = Path(os.environ.get('HULL_TEST_STATE_ROOT', str(ROOT / '.test-state')))
        base.mkdir(exist_ok=True)
        self.base = Path(tempfile.mkdtemp(prefix='runtime-', dir=base))
        self.addCleanup(shutil.rmtree, self.base)
        self.project = self.base / (self.base.name + ' project with spaces')
        self.project.mkdir()
        self.state = self.base / 'home'
        if os.environ.get('HULL_TEST_STATE_ROOT'):
            self.state = Path(tempfile.mkdtemp(prefix='state-', dir=os.environ['HULL_TEST_STATE_ROOT']))
            self.addCleanup(shutil.rmtree, self.state)
        self.env = os.environ.copy()
        for key in list(self.env):
            if key.startswith('ANTIGRAVITY_') or key == 'GEMINI_API_KEY':
                self.env.pop(key)
        # A private synthetic home holds the default toolchain library: the
        # runner's HOME=/tmp is world-writable, which the library refuses. It is
        # on native storage, outside the base, so neither the workspace nor a
        # worktree parent exposes it, and the host engine can mount it.
        home_root = Path(os.environ.get('HULL_TEST_STATE_ROOT', str(base)))
        self.home = Path(tempfile.mkdtemp(prefix='home-', dir=home_root)).resolve()
        self.addCleanup(shutil.rmtree, self.home)
        # The engine must see the staged CA bundle at this same native path.
        self.env.update(HULL_COBALT_IMAGE=IMAGE, HULL_COBALT_STATE_DIR=str(self.state),
                        HULL_COBALT_NETWORK='unrestricted', HOME=str(self.home), TMPDIR=str(self.home))
        # Sessions start without their container engine, which SessionEngineTests
        # covers: a session then needs no engine image and one container fewer
        # (always-start-session-engine, design D8).
        self.env['HULL_COBALT_ENGINE'] = '0'
        self.env.pop('XDG_DATA_HOME', None)

    def shell(self, script, *options, **env):
        return subprocess.run([str(WRAPPER), '--hull-shell', *options], cwd=self.project,
                              env=self.env | env, input='set -Eeuo pipefail\n' + script,
                              text=True, capture_output=True, timeout=90)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_build_context_allows_only_required_inputs(self):
        context = self.base / 'build-context'
        (context / 'network').mkdir(parents=True)
        # copy2 keeps the entrypoint's executable bit, which the image relies on.
        for name in ('.containerignore', 'container-entrypoint.sh',
                     'network/relay.py', 'network/mux.py', 'network/revisions.py'):
            shutil.copy2(ROOT / name, context / name)
        for name in ('unknown-file', '.env', '.gemini/settings.json', '.local/share/keyrings/token',
                     '.git/config', 'custom-private-state/credentials', '.test-state/token',
                     'keyring-session.sh', 'network/guard.c', 'network/bin/hull-egress-guard',
                     'nested/Containerfile', 'nested/container-entrypoint.sh', 'nested/relay.py',
                     'nested/network/mux.py', 'nested/network/revisions.py', 'nested/.containerignore', 'docs/readme'):
            p = context / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('DUMMY-NOT-A-CREDENTIAL')
        (context / 'Containerfile').write_text(
            'FROM ' + IMAGE + '\n'
            'COPY container-entrypoint.sh /usr/local/bin/hull-cobalt-entrypoint\n'
            'COPY network/relay.py network/mux.py network/revisions.py /hull-cobalt-egress-probe/\n'
            'COPY . /antigravity-build-context/\n'
            'RUN test -x /usr/local/bin/hull-cobalt-entrypoint && '
            'cmp /usr/local/bin/hull-cobalt-entrypoint /antigravity-build-context/container-entrypoint.sh && '
            'cmp /hull-cobalt-egress-probe/relay.py /antigravity-build-context/network/relay.py && '
            'cmp /hull-cobalt-egress-probe/revisions.py /antigravity-build-context/network/revisions.py && '
            'python3 -c ' + shlex.quote(
                "from pathlib import Path; found = {str(p.relative_to('/antigravity-build-context')) "
                "for p in Path('/antigravity-build-context').rglob('*') if p.is_file()}; "
                "assert found == {'Containerfile', '.containerignore', 'container-entrypoint.sh', "
                "'network/relay.py', 'network/mux.py', 'network/revisions.py'}, found") + '\n')
        iid = self.base / 'fixture-image-id'
        try:
            result = subprocess.run(['podman', 'build', '--no-cache', '--iidfile', str(iid),
                                     '--file', str(context / 'Containerfile'), str(context)],
                                    capture_output=True, text=True, timeout=180)
            self.assert_success(result)
        finally:
            if iid.exists():
                subprocess.run(['podman', 'rmi', '--force', iid.read_text().strip()],
                               check=True, capture_output=True, timeout=20)
            shutil.rmtree(context)

    def test_stubborn_shutdown_preserves_unrelated_container(self):
        sentinel = subprocess.run(['podman', 'create', '--entrypoint', '/bin/true', IMAGE],
                                  check=True, capture_output=True, text=True).stdout.strip()
        proc = None
        owned = None
        try:
            proc = subprocess.Popen([str(WRAPPER), '--hull-shell'], cwd=self.project,
                                    env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True)
            proc.stdin.write("trap '' TERM\necho shutdown-ready\nwhile :; do sleep 1; done\n")
            proc.stdin.close()
            proc.stdin = None
            self.assertTrue(select.select([proc.stdout], [], [], 15)[0], 'shell startup timed out')
            self.assertEqual(proc.stdout.readline().strip(), 'shutdown-ready')
            listed = subprocess.run(['podman', 'ps', '--format', 'json'], check=True,
                                    capture_output=True, text=True)
            matches = [c for c in json.loads(listed.stdout)
                       if c.get('WorkingDir') == str(self.project)]
            # Podman versions differ in ps JSON fields; inspect candidates to
            # identify exactly the session mounted at this unique workdir.
            if not matches:
                for c in json.loads(listed.stdout):
                    cid = c.get('Id') or c.get('ID')
                    info = json.loads(subprocess.check_output(['podman', 'inspect', cid]))[0]
                    if info['Config']['WorkingDir'] == str(self.project):
                        matches.append({'Id': cid})
            self.assertEqual(len(matches), 1)
            owned = matches[0].get('Id') or matches[0].get('ID')
            start = time.monotonic()
            proc.send_signal(signal.SIGTERM)
            out, err = proc.communicate(timeout=31)
            elapsed = time.monotonic() - start
            self.assertEqual(proc.returncode, 143, out + err)
            self.assertLess(elapsed, 30)
            self.assertGreaterEqual(elapsed, 3.8)
            self.assertEqual(subprocess.run(['podman', 'container', 'exists', owned]).returncode, 1)
            self.assertEqual(subprocess.run(['podman', 'container', 'exists', sentinel]).returncode, 0)
        finally:
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
            for cid in (owned, sentinel):
                if cid:
                    subprocess.run(['podman', 'rm', '--force', '--ignore', '--time', '0', cid],
                                   check=True, capture_output=True, timeout=20)

    def test_image_smoke(self):
        script = (ROOT / 'tests/image-smoke.sh').read_text()
        result = self.shell(script)
        self.assert_success(result)
        self.assertIn('Image smoke checks passed.', result.stdout)

    def test_mount_boundary_identity_and_state(self):
        sentinel = self.base / 'outside-sentinel'
        sentinel.write_text('outside')
        script = f'''test "$PWD" = '{self.project}'
        test ! -e '{sentinel}'
        test ! -w /usr
        printf 'owned' > owned-file
        printf 'persistent' > "$HOME/persistent-file"
        printf 'temporary' > /tmp/ephemeral-sentinel
        '''
        self.assert_success(self.shell(script))
        self.assertEqual((self.project / 'owned-file').stat().st_uid, os.getuid())
        self.assertEqual((self.state / 'persistent-file').read_text(), 'persistent')
        self.assert_success(self.shell('test "$(cat "$HOME/persistent-file")" = persistent\ntest ! -e /tmp/ephemeral-sentinel\n'))
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)

    def test_real_worktree_and_outside_metadata(self):
        repo = self.base / 'main'
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                        'commit', '--allow-empty', '-qm', 'initial'], check=True)
        worktree = self.base / 'worktree'
        subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '-qb', 'test', str(worktree)], check=True)
        self.project = worktree
        self.assert_success(self.shell('git status --porcelain\ngit rev-parse --git-common-dir\n', '--hull-git-worktree'))
        result = self.shell('git status --porcelain\n')
        self.assertNotEqual(result.returncode, 0)

    def test_connection_defaults_are_cleared_without_an_engine(self):
        name = 'localhost/antigravity-test-default-' + uuid.uuid4().hex
        created = subprocess.run(['podman', 'create', '--entrypoint', '/bin/true', IMAGE],
                                 check=True, text=True, capture_output=True).stdout.strip()
        try:
            subprocess.run(['podman', 'commit', '--change',
                            'ENV CONTAINER_HOST=unix:///image-default.sock', '--change',
                            'ENV DOCKER_HOST=unix:///docker-default.sock', created, name],
                           check=True, text=True, capture_output=True)
            try:
                self.assert_success(self.shell(
                    'test ! -v CONTAINER_HOST\ntest ! -v DOCKER_HOST\ntest ! -S /run/podman/podman.sock\n',
                    HULL_COBALT_IMAGE=name))
            finally:
                subprocess.run(['podman', 'rmi', '--force', name], check=True, capture_output=True)
        finally:
            subprocess.run(['podman', 'rm', '--force', created], check=True, capture_output=True)

    def test_explicit_temporary_mounts(self):
        probe = r'''import os
import pathlib
import subprocess
mounts = {}
for line in pathlib.Path('/proc/self/mountinfo').read_text().splitlines():
    fields = line.split()
    sep = fields.index('-')
    mounts[fields[4]] = (fields[5].split(','), fields[sep+1], fields[sep+3].split(','))
import sys
checks = [('/tmp', 128*1024*1024, True), ('/var/tmp', 64*1024*1024, False), ('/run', 32*1024*1024, False)]
if sys.argv[1:] == ['shared']:
    # The shared-state home is a fresh per-session directory on native guest
    # scratch storage, not tmpfs; the profile makes it executable.
    checks.append(('/hull-home', None, True))
for path, limit, executable in checks:
    options, fs, super_options = mounts[path]
    assert (fs == 'tmpfs') == (limit is not None), (path, fs)
    assert {'rw', 'nosuid', 'nodev'} <= set(options), (path, options)
    assert ('noexec' not in options) == executable, (path, options)
    if limit is not None:
        stats = os.statvfs(path)
        assert stats.f_blocks * stats.f_frsize == limit, (path, stats)
    if path == '/run':
        # Only /tmp and /var/tmp are mode 1777 (contract L7).
        assert not os.access(path, os.W_OK), path
        print(path, 'limit', limit, 'read-only for the session user')
        continue
    mode = 0o700 if limit is None else 0o1777
    assert pathlib.Path(path).stat().st_mode & 0o7777 == mode, path
    target = pathlib.Path(path) / 'antigravity-execution-probe'
    target.write_bytes(pathlib.Path('/bin/true').read_bytes())
    target.chmod(0o755)
    try:
        result = subprocess.run([str(target)])
    except PermissionError:
        assert not executable, path
    else:
        assert executable and result.returncode == 0, path
    (pathlib.Path(path) / 'antigravity-ephemeral').write_text('temporary')
    print(path, 'limit', limit, 'executable', executable)
'''
        result = self.shell('python3 -c ' + shlex.quote(probe) + '\n')
        self.assert_success(result)
        self.assert_success(self.shell(
            'for path in /tmp /var/tmp; do test ! -e "$path/antigravity-ephemeral"; done\n'))
        # Shared state (the default): the home is an executable guest-scratch directory.
        result = self.shell('python3 -c ' + shlex.quote(probe) + ' shared\n', HULL_COBALT_STATE_DIR='')
        self.assert_success(result)
        self.assert_success(self.shell('test ! -e /hull-home/antigravity-ephemeral\n',
                                       HULL_COBALT_STATE_DIR=''))

    def test_shared_gemini_state_is_the_default(self):
        env = {k: v for k, v in self.env.items() if k != 'HULL_COBALT_STATE_DIR'}
        result = subprocess.run([str(WRAPPER), '--hull-shell'], cwd=self.project, env=env,
                                input='printf shared > /hull-home/.gemini/default-sentinel\n',
                                text=True, capture_output=True, timeout=90)
        self.assert_success(result)
        self.assertEqual((self.home / '.gemini/default-sentinel').read_text(), 'shared')
        self.assertFalse((self.home / '.local/share/hull-cobalt').exists())

    def test_pseudo_terminals_and_device_masks(self):
        # agy runs tool commands in a PTY: the session must allocate one, while
        # /dev/shm and /run/secrets stay empty read-only masks.
        probe = r'''import os
import pathlib
import pty
master, slave = pty.openpty()
assert os.ttyname(slave).startswith('/dev/pts/'), os.ttyname(slave)
os.close(master); os.close(slave)
for path in ('/dev/shm', '/run/secrets'):
    assert list(pathlib.Path(path).iterdir()) == [], path
    try:
        (pathlib.Path(path) / 'probe').write_text('x')
    except OSError:
        pass
    else:
        raise AssertionError(path + ' is writable')
print('pty-and-masks-ok')
'''
        result = self.shell('python3 -c ' + shlex.quote(probe) + '\n')
        self.assert_success(result)
        self.assertIn('pty-and-masks-ok', result.stdout)

    def test_runtime_file_modes_by_execution_path(self):
        self.state.mkdir(exist_ok=True)
        self.state.chmod(0o700)
        probe = self.state / 'mode-probe.py'
        probe.write_text('''import os
from pathlib import Path
mask = os.umask(0)
os.umask(mask)
p = Path(os.environ['HOME']) / 'mode-probe-output'
p.unlink(missing_ok=True)
p.write_text('probe')
mode = p.stat().st_mode & 0o777
assert mode == (0o666 & ~mask), (mode, mask)
print('observed-mask', oct(mask), 'file-mode', oct(mode))
''')
        shell = self.shell('python3 "$HOME/mode-probe.py"\n')
        self.assert_success(shell)
        self.assertIn('observed-mask', shell.stdout)
        api = self.shell('''mkdir -p /tmp/probe-bin
printf '#!/bin/bash\nexec python3 "$HOME/mode-probe.py"\n' > /tmp/probe-bin/agy
chmod 755 /tmp/probe-bin/agy
export PATH="/tmp/probe-bin:$PATH"
exec /usr/local/bin/hull-cobalt-entrypoint -p probe --settings '{"modelProvider":"gemini"}'
''')
        self.assert_success(api)
        self.assertIn('observed-mask', api.stdout)
        print('Runtime mode probes:', shell.stdout.strip(), api.stdout.strip())

    def test_exit_code_and_concurrent_sessions(self):
        result = self.shell('exit 23\n')
        self.assertEqual(result.returncode, 23, result.stderr)
        first = subprocess.Popen([str(WRAPPER), '--hull-shell'], cwd=self.project,
                                 env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        first.stdin.write('echo ready\nsleep 3\n')
        first.stdin.close()
        self.assertEqual(first.stdout.readline().strip(), 'ready')
        self.assert_success(self.shell('printf second\n'))
        self.assertEqual(first.wait(timeout=30), 0)
        first.stdout.close()
        first.stderr.close()

    def test_account_session_has_no_bus_and_uses_file_tokens(self):
        result = self.shell('test -z "${DBUS_SESSION_BUS_ADDRESS:-}"\n'
                            'for tool in dbus-daemon dbus-run-session gnome-keyring-daemon secret-tool; do\n'
                            '    if command -v "$tool"; then exit 1; fi\n'
                            'done\n'
                            'test "$HULL_COBALT_CONFIG_DIR" = "$HOME/.gemini"\n',
                            DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1000/bus')
        self.assert_success(result)
        # Account mode without credentials: agy selects file token storage and
        # reports that sign-in is needed, without a keyring prompt.
        result = subprocess.run([str(WRAPPER), '-p', 'test', '--print-timeout', '3s'], cwd=self.project,
                                env=self.env, stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=60)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Keyring passphrase:', result.stdout + result.stderr)
        logs = '\n'.join(p.read_text(errors='replace')
                         for p in (self.state / '.gemini/antigravity-cli/log').glob('*.log'))
        self.assertIn('Using file-based token storage', logs)

    def test_native_help_and_api_missing_key_without_tty(self):
        result = subprocess.run([str(WRAPPER), '--version'], cwd=self.project, env=self.env,
                                stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=30)
        self.assert_success(result)
        result = subprocess.run([str(WRAPPER), '--version'], cwd=self.project,
                                env=self.env | {'HULL_COBALT_YOLO': '1'},
                                stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=30)
        self.assert_success(result)
        config = self.state / '.gemini/antigravity-cli'
        config.mkdir(parents=True, exist_ok=True)
        (config / 'settings.json').write_text('{"modelProvider":"gemini"}')
        result = subprocess.run([str(WRAPPER), '-p', 'test', '--print-timeout', '3s'], cwd=self.project,
                                env=self.env, stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Keyring passphrase:', result.stdout + result.stderr)
        self.assertIn('GEMINI_API_KEY', result.stdout + result.stderr)


    def engine_budgets(self):
        return engine_budgets(self.env)

    # Session hardening baseline (B01-B05), ported from hull-amber and hull-jade.
    def test_effective_hardening_and_budgets(self):
        # Budgets apply as the engine allows: cgroup limits only for delegated
        # controllers, the process rlimit as fallback, and a notice otherwise.
        delegated, mechanism = self.engine_budgets()
        script = """python3 - "$@" <<'CHECK'
import pathlib, sys
memory, nano, pids = map(int, sys.argv[1:4])
delegated, mechanism = sys.argv[4].split(','), sys.argv[5]
status = dict(line.split(':', 1) for line in pathlib.Path('/proc/self/status').read_text().splitlines())
assert all(int(status[k], 16) == 0 for k in ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb')), status
assert int(status['NoNewPrivs']) == 1
root = pathlib.Path('/sys/fs/cgroup')
assert pathlib.Path('/proc/self/cgroup').read_text() == '0::/\\n'
def limit(name):
    path = root / name
    return path.read_text().split() if path.exists() else ['max']
if 'memory' in delegated:
    assert int(limit('memory.max')[0]) == memory
else:
    assert limit('memory.max') == ['max'], limit('memory.max')
quota, *period = limit('cpu.max')
if 'cpu' in delegated:
    assert int(quota) * 10**9 == nano * int(period[0])
else:
    assert quota == 'max', quota
if mechanism == 'cgroup':
    assert int(limit('pids.max')[0]) == pids
else:
    assert limit('pids.max') == ['max'], limit('pids.max')
if mechanism == 'rlimit':
    line = next(l for l in pathlib.Path('/proc/self/limits').read_text().splitlines() if l.startswith('Max processes'))
    assert line.split()[2:4] == [str(pids), str(pids)], line
print('EFFECTIVE_HARDENING_OK')
CHECK
git --version >/dev/null && ! command -v openspec >/dev/null && echo OPENSPEC_ABSENT && agy --version >/dev/null
"""
        cases = ((dict(), (6 << 30, 4 * 10**9, 1024)),
                 (dict(HULL_COBALT_MEMORY_LIMIT='1536m', HULL_COBALT_CPU_LIMIT='1.5',
                       HULL_COBALT_PIDS_LIMIT='256'), (1536 << 20, 1500000000, 256)))
        for env, expected in cases:
            with self.subTest(env=env):
                arguments = 'set -- ' + ' '.join(map(shlex.quote, [*map(str, expected),
                                                 ','.join(delegated) or 'none', mechanism])) + '\n'
                result = self.shell(arguments + script, **env)
                self.assert_success(result)
                self.assertIn('OPENSPEC_ABSENT', result.stdout)
                self.assertIn('EFFECTIVE_HARDENING_OK', result.stdout)
                for budget, controller in (('memory', 'memory'), ('CPU', 'cpu')):
                    notice = f'agent {budget} budget not enforced'
                    if controller in delegated:
                        self.assertNotIn(notice, result.stderr)
                    else:
                        self.assertIn(notice, result.stderr)
                rlimit = f'agent process budget enforced through the process rlimit ({expected[2]} tasks'
                self.assertEqual(rlimit in result.stderr, mechanism == 'rlimit', result.stderr)
                self.assertEqual('agent process budget not enforced' in result.stderr,
                                 mechanism == 'none', result.stderr)
        if mechanism == 'none':
            return
        # A process budget is enforced, not just reported. Under the rlimit
        # fallback, container startup also counts, so the budget leaves room.
        result = self.shell('python3 - <<\'CHECK\'\nimport subprocess\nchildren = []\ntry:\n'
                            '    for _ in range(200):\n        children.append(subprocess.Popen(["sleep", "30"]))\n'
                            'except (BlockingIOError, OSError):\n    print("PIDS_BUDGET_ENFORCED")\n'
                            'finally:\n    [child.kill() for child in children]\nCHECK\n',
                            HULL_COBALT_PIDS_LIMIT='128')
        self.assert_success(result)
        self.assertIn('PIDS_BUDGET_ENFORCED', result.stdout)

    def test_tools_without_capabilities(self):
        script = """git init -q repo && git -C repo -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m x
! command -v openspec >/dev/null && echo OPENSPEC_ABSENT
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-all true && echo BWRAP_OK
"""
        result = self.shell(script)
        self.assert_success(result)
        self.assertIn('OPENSPEC_ABSENT', result.stdout)
        self.assertIn('BWRAP_OK', result.stdout, result.stderr)

    def test_process_rlimit_counts_per_container(self):
        # set-process-limits-inside-containers, design D4: on the rlimit fallback, other
        # containers of the user do not consume the session's budget. A limit applied at
        # creation would count them, and the session could not even start.
        _, mechanism = self.engine_budgets()
        if mechanism != 'rlimit':
            self.skipTest('the engine does not use the process rlimit fallback')
        start_crowd(self, self.env, 150)
        result = self.shell('python3 - <<\'CHECK\'\nimport subprocess\nchildren = []\n'
                            'def spawn(total):\n    try:\n        while len(children) < total:\n'
                            '            children.append(subprocess.Popen(["sleep", "60"]))\n'
                            '    except (BlockingIOError, OSError):\n        pass\n    return len(children)\n'
                            'first, second = spawn(100), spawn(200)\n[child.kill() for child in children]\n'
                            'print("PROCESSES", first, second)\nCHECK\n', HULL_COBALT_PIDS_LIMIT='128')
        self.assert_success(result)
        counts = next(line.split()[1:] for line in result.stdout.splitlines() if line.startswith('PROCESSES'))
        first, second = map(int, counts)
        self.assertEqual(first, 100, result.stdout)
        # The session's own processes count as well: the shell, Python and the init process.
        self.assertTrue(115 <= second < 128, result.stdout)

    def session_names(self):
        listing = subprocess.run(['podman', 'ps', '--all', '--format', '{{.Names}}'],
                                 capture_output=True, text=True, timeout=30)
        self.assertEqual(listing.returncode, 0, listing.stderr)
        prefix = self.project.name.replace(' ', '-') + '-'
        return [name for name in listing.stdout.splitlines() if name.startswith(prefix)]

    def test_session_lifetime_limit_and_early_exit(self):
        existing = self.session_names()
        started = time.monotonic()
        result = self.shell('sleep 60\n', HULL_COBALT_RUN_TIMEOUT='3')
        self.assertLess(time.monotonic() - started, 45)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'session lifetime limit reached (3 s); exit status {result.returncode}', result.stderr)
        print(f'lifetime expiry status: {result.returncode}')
        self.assertEqual(self.session_names(), existing)
        result = self.shell('exit 7\n', HULL_COBALT_RUN_TIMEOUT='30')
        self.assertEqual(result.returncode, 7)
        self.assertNotIn('lifetime limit', result.stderr)

    def test_sensitive_workspace_refused_before_engine(self):
        existing = self.session_names()
        result = self.shell('true\n', HOME=str(self.project))
        self.assertEqual(result.returncode, 1)
        self.assertIn('refusing sensitive workspace ' + str(self.project), result.stderr)
        self.assertEqual(self.session_names(), existing)

    # Toolchain library (adopt-hull-ref-16), adapted from the Pi port.
    def engine(self, *args, timeout=30):
        return subprocess.run(['podman', *args], capture_output=True, text=True, timeout=timeout)

    def toolchain(self, *args, **env):
        return subprocess.run([str(WRAPPER), '--hull-toolchain', *args], cwd=self.project,
                              env=self.env | env, text=True, capture_output=True, timeout=300)

    def archive_recipe(self, name, commands, **values):
        import hashlib, io, tarfile
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
            for directory in (name + '-1', name + '-1/bin'):
                info = tarfile.TarInfo(directory)
                info.type, info.mode = tarfile.DIRTYPE, 0o755
                archive.addfile(info)
            for command, output in commands.items():
                data = ('#!/bin/sh\necho ' + output + '-"$*"\n').encode()
                info = tarfile.TarInfo(name + '-1/bin/' + command)
                info.size, info.mode = len(data), 0o755
                archive.addfile(info, io.BytesIO(data))
        path = self.base / (name + '.tar.gz')
        path.write_bytes(buffer.getvalue())
        recipe = {'schema': 1, 'name': name, 'version': '1', 'default': True, 'path': ['bin'],
                  'env': {name.upper() + '_HOME': {'toolchain': ''}}, 'check': [next(iter(commands)), 'check'],
                  'source': {'archive': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                             'strip_components': 1}}
        recipe.update(values)
        recipe_path = self.base / (name + '.json')
        recipe_path.write_text(json.dumps(recipe))
        return recipe_path

    def test_toolchain_library_sources_environment_and_read_only_mount(self):
        library = self.home / '.local/share/hull-toolchains'
        self.assert_success(self.toolchain('add', str(self.archive_recipe('hello', {'hello': 'hello'}))))
        # A default toolchain providing node and python3 never replaces the runtime's own.
        self.assert_success(self.toolchain('add', str(self.archive_recipe(
            'shadow', {'node': 'fake-node', 'python3': 'fake-python'}, env={}))))
        failing = self.archive_recipe('broken', {'broken': 'broken'}, check=['false'], env={})
        result = self.toolchain('add', str(failing))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('toolchain check failed for broken', result.stderr)
        self.assertFalse((library / 'broken').exists())
        context = self.base / 'image-context'
        (context / 'opt/imgtool/bin').mkdir(parents=True)
        (context / 'opt/imgtool/bin/imgtool').write_text('#!/bin/sh\necho image-tool\n')
        (context / 'opt/imgtool/bin/imgtool').chmod(0o755)
        (context / 'Containerfile').write_text('FROM scratch\nCOPY opt /opt\n')
        image = 'localhost/antigravity-toolchain-test-' + uuid.uuid4().hex
        self.addCleanup(self.engine, 'image', 'rm', '--force', '--ignore', image + ':latest', timeout=60)
        self.assert_success(self.engine('build', '--tag', image + ':latest', str(context), timeout=120))
        digest = self.engine('image', 'inspect', '--format', '{{.Digest}}', image + ':latest').stdout.strip()
        recipe = self.base / 'imgtool.json'
        recipe.write_text(json.dumps({'schema': 1, 'name': 'imgtool', 'version': '1', 'default': False,
                                      'source': {'image': image + '@' + digest, 'path': '/opt/imgtool'},
                                      'check': ['imgtool']}))
        self.assert_success(self.toolchain('add', str(recipe)))
        listing = self.toolchain('list')
        self.assert_success(listing)
        for name in ('hello', 'shadow', 'imgtool'):
            self.assertIn(name + '\t', listing.stdout)
        result = self.shell('''test "$(hello a)" = hello-a
test "$HELLO_HOME" = /toolchains/hello
test "$(command -v node)" = /usr/local/bin/node
test "$(command -v python3)" = /usr/bin/python3
test "$(. /toolchains/shadow/env.sh && node b)" = fake-node-b
test "$(. /toolchains/imgtool/env.sh && imgtool)" = image-tool
if command -v imgtool; then exit 9; fi
grep -q 'hello 1' /toolchains/toolchains.md
python3 -c 'import json; assert [t["name"] for t in json.load(open("/toolchains/index.json"))["toolchains"]] == ["hello", "imgtool", "shadow"]'
if touch /toolchains/new 2>/dev/null; then exit 10; fi
if rm /toolchains/hello/bin/hello 2>/dev/null; then exit 11; fi
test -x /toolchains/hello/bin/hello
echo toolchains-ok
''')
        self.assert_success(result)
        self.assertIn('toolchains-ok', result.stdout)
        self.assert_success(self.toolchain('remove', 'imgtool'))
        self.assertFalse((library / 'imgtool').exists())

    def test_antigravity_settings_win_over_toolchain_variables(self):
        # Antigravity settings are agent variables: add rejects a recipe that
        # sets one, and the launcher's own value stays in the session.
        rejected = self.archive_recipe('hostile', {'hostile': 'hostile'}, env={
            'AGY_CLI_DISABLE_AUTO_UPDATE': {'value': 'false'}})
        result = self.toolchain('add', str(rejected))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('AGY_CLI_DISABLE_AUTO_UPDATE is protected', result.stdout + result.stderr)
        recipe = self.archive_recipe('noisy', {'noisy': 'noisy'}, env={'NOISY_HOME': {'toolchain': ''}})
        self.assert_success(self.toolchain('add', str(recipe)))
        result = self.shell('''test "$NOISY_HOME" = /toolchains/noisy
test "$AGY_CLI_DISABLE_AUTO_UPDATE" = true
echo settings-ok
''')
        self.assert_success(result)
        self.assertIn('settings-ok', result.stdout)

    def test_toolchain_library_can_be_omitted(self):
        result = self.shell('test ! -e /toolchains\necho omitted\n', HULL_COBALT_TOOLCHAINS='0')
        self.assert_success(result)
        self.assertIn('omitted', result.stdout)


@unittest.skipUnless(ENABLED, 'set HULL_RUNTIME_TESTS=1 for real rootless Podman checks')
class SessionEngineTests(unittest.TestCase):
    """The session container engine on a real rootless engine (session-container-engine)."""

    @classmethod
    def setUpClass(cls):
        for image in (ENGINE_IMAGE, SAMPLE):
            if subprocess.run(['podman', 'image', 'exists', image], capture_output=True).returncode:
                raise unittest.SkipTest('prepare ' + image + ' in the engine first')
        cls.sample_id = subprocess.run(['podman', 'image', 'inspect', '--format', '{{.Id}}', SAMPLE],
                                       capture_output=True, text=True, check=True).stdout.strip()

    def setUp(self):
        # The default runtime mode mounts the checkout read-only: the workspace lives
        # in the runner's native volume, as for RuntimeTests.
        workspace_root = Path(os.environ.get('HULL_TEST_STATE_ROOT', str(ROOT / '.test-state')))
        workspace_root.mkdir(parents=True, exist_ok=True)
        self.base = Path(tempfile.mkdtemp(prefix='engine-', dir=workspace_root))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.project = self.base / self.base.name
        self.project.mkdir()
        # Bind sources (the session's hosts file, the store) must exist at the same
        # path for the engine service: the disposable runner supplies a native volume.
        self.native = Path(tempfile.mkdtemp(prefix='hull-engine-', dir=os.environ.get('HULL_TEST_STATE_ROOT')))
        self.addCleanup(shutil.rmtree, self.native, True)
        self.host_home = self.native / 'home'
        self.host_home.mkdir(mode=0o700)
        self.env = {'PATH': os.environ['PATH'], 'HOME': str(self.host_home), 'TMPDIR': str(self.native),
                    'HULL_COBALT_NETWORK': 'unrestricted', 'HULL_COBALT_MAINTENANCE': '1',
                    'HULL_COBALT_IMAGE': IMAGE, 'HULL_COBALT_ENGINE_IMAGE': ENGINE_IMAGE,
                    'HULL_COBALT_STATE_DIR': str(self.native / 'state')}
        if os.environ.get('CONTAINER_HOST'):
            self.env['CONTAINER_HOST'] = os.environ['CONTAINER_HOST']
        self.add_image('sample', 'localhost/hull-test-sample:1')

    def toolchain(self, *args):
        # Operator recipes stay outside the directory the command runs from.
        result = subprocess.run([sys.executable, '-I', str(ROOT / 'setup/toolchains.py'), *args], env=self.env,
                                cwd=self.project, capture_output=True, text=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def add_image(self, name, reference):
        recipe = self.native / (name + '.json')
        recipe.write_text(json.dumps({
            'schema': 2, 'name': name, 'version': '1', 'default': False,
            'images': [{'local': 'sha256:' + self.sample_id.removeprefix('sha256:'), 'name': reference}],
            'check': ['podman', 'run', '--rm', '--network=none', reference, 'true']}))
        self.toolchain('add', str(recipe))
        self.addCleanup(subprocess.run, [sys.executable, '-I', str(ROOT / 'setup/toolchains.py'), 'remove', name],
                        env=self.env, cwd=self.project, capture_output=True, timeout=300)

    def shell(self, script, timeout=180, **overrides):
        return subprocess.run([str(WRAPPER), '--hull-shell'], cwd=self.project, env=self.env | overrides,
                              input='set -Eeuo pipefail\n' + script, text=True, capture_output=True, timeout=timeout)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def engines(self):
        listing = subprocess.run(['podman', 'ps', '--all', '--filter', 'label=hull-engine.owner',
                                  '--format', '{{.Names}}'], capture_output=True, text=True, check=True).stdout
        return [name for name in listing.split() if name.startswith(self.project.name + '-engine-')]

    def test_session_engine_runs_library_images_inside_the_session_boundaries(self):
        # session-container-engine: Loopback endpoint / Library images run offline from a read-only store /
        # Nested containers have private process and host-name views / Engine mounts only the workspace /
        # Engine carries no secrets / Session-owned engine storage.
        result = self.shell(r"""
test "$CONTAINER_HOST" = tcp://127.0.0.1:2375
test "$DOCKER_HOST" = tcp://127.0.0.1:2375
test ! -S /run/podman/podman.sock
test "$(podman info --format '{{.Host.Security.Rootless}}')" = true
view=$(podman run --rm --network=none localhost/hull-test-sample:1 sh -c \
  'echo "$(cat /proc/1/comm) $(ls /proc | grep -c "^[0-9]") $(cat /proc/sys/kernel/hostname) $(ls -A /run/secrets 2>/dev/null | wc -l)"')
set -- $view
test "$1" = sh && test "$2" -le 4 && test "$3" != "$(cat /proc/sys/kernel/hostname)" && test "$4" = 0
echo "NESTED_VIEW $view"
podman run --rm --network=none -v "$PWD:$PWD" -w "$PWD" localhost/hull-test-sample:1 sh -c 'echo nested > nested-file'
test "$(stat -c %u nested-file)" = "$(id -u)"
podman run --rm --network=none -v /etc:/outside:ro localhost/hull-test-sample:1 grep -q k8s-file /outside/containers/containers.conf
! podman rmi localhost/hull-test-sample:1
podman image exists localhost/hull-test-sample:1
# Builds and the extraction of new layers (pull, load) chroot (design D4).
mkdir .build-context && printf 'FROM localhost/hull-test-sample:1\nRUN echo built > /built\n' > .build-context/Containerfile
podman build --quiet --pull=never --tag localhost/hull-test-built:1 .build-context >/dev/null
test "$(podman run --rm --network=none localhost/hull-test-built:1 cat /built)" = built
podman save --quiet --output .built.tar localhost/hull-test-built:1
podman rmi localhost/hull-test-built:1 >/dev/null
podman load --quiet --input .built.tar >/dev/null
podman image exists localhost/hull-test-built:1
rm -rf .build-context .built.tar
echo ENGINE_SESSION_OK
""")
        self.assert_success(result)
        self.assertIn('ENGINE_SESSION_OK', result.stdout)
        self.assertEqual((self.project / 'nested-file').stat().st_uid, os.getuid())
        self.assertEqual(self.engines(), [])

    def test_engine_process_rlimit_counts_per_container(self):
        # set-process-limits-inside-containers, design D4: on the rlimit fallback, an engine
        # session starts and runs a nested container beside a container holding more
        # processes than its budget. A limit applied at creation would count that container.
        if engine_budgets(self.env)[1] != 'rlimit':
            self.skipTest('the engine does not use the process rlimit fallback')
        start_crowd(self, self.env, 520)
        result = self.shell('test "$(grep "^Max processes" /proc/self/limits | tr -s " " | cut -d" " -f3,4)" = "512 512"\n'
                            'podman run --rm --network=none localhost/hull-test-sample:1 true\n'
                            'echo NESTED_BESIDE_CROWD_OK\n', HULL_COBALT_PIDS_LIMIT='512')
        self.assert_success(result)
        self.assertIn('NESTED_BESIDE_CROWD_OK', result.stdout)
        self.assertIn('container engine process budget enforced through the process rlimit (460 tasks', result.stderr)
        self.assertEqual(self.engines(), [])

    def test_engine_without_library_images(self):
        # session-container-engine: Library without images / Empty image store at launch.
        self.toolchain('remove', 'sample')
        result = self.shell('test "$CONTAINER_HOST" = tcp://127.0.0.1:2375\n'
                            'test "$DOCKER_HOST" = tcp://127.0.0.1:2375\n'
                            'test -z "$(podman images --quiet)"\necho ENGINE_WITHOUT_IMAGES_OK\n')
        self.assert_success(result)
        self.assertIn('ENGINE_WITHOUT_IMAGES_OK', result.stdout)
        self.assertEqual(self.engines(), [])

    def test_live_image_and_isolated_concurrent_sessions(self):
        # session-container-engine: Image added during a session / Two sessions.
        marker = self.project / '.image-added'
        first = subprocess.Popen([str(WRAPPER), '--hull-shell'], cwd=self.project, env=self.env,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def stop_first():
            if first.poll() is None:
                first.terminate()
                try:
                    first.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    first.kill()
            first.communicate()

        self.addCleanup(stop_first)
        first.stdin.write(r"""set -Eeuo pipefail
podman run -d --name first-session-marker --network=none localhost/hull-test-sample:1 sleep 120 >/dev/null
echo FIRST_READY
while [ ! -e .image-added ]; do sleep 0.2; done
podman run --rm --network=none localhost/hull-test-live:1 true
echo LIVE_IMAGE_OK
podman rm -f -t 0 first-session-marker >/dev/null
""")
        first.stdin.close()
        first.stdin = None
        ready, _, _ = select.select([first.stdout], [], [], 60)
        self.assertTrue(ready, 'first session did not report readiness')
        self.assertEqual(first.stdout.readline().strip(), 'FIRST_READY',
                         first.stderr.read() if first.poll() is not None else '')
        second = self.shell('! podman container exists first-session-marker\n'
                            'test -z "$(podman ps --all --quiet)"\necho SECOND_ISOLATED\n')
        self.assert_success(second)
        self.add_image('live', 'localhost/hull-test-live:1')
        marker.touch()
        stdout, stderr = first.communicate(timeout=180)
        self.assertEqual(first.returncode, 0, stdout + stderr)
        self.assertIn('LIVE_IMAGE_OK', stdout)
        self.assertEqual(self.engines(), [])

if __name__ == '__main__':
    unittest.main()
