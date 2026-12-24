"""Opt-in checks against real rootless Podman; never uses real Google credentials."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine_runtime_cases import SessionEngineTests  # noqa: F401  (shared session engine cases)
from common_runtime_cases import CommonRuntimeTests  # noqa: F401  (shared runtime cases)

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-cobalt.sh'
IMAGE = os.environ.get('HULL_COBALT_IMAGE', 'localhost/hull-cobalt:latest')
ENABLED = os.environ.get('HULL_RUNTIME_TESTS') == '1'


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

    def test_image_smoke(self):
        script = (ROOT / 'tests/image-smoke.sh').read_text()
        result = self.shell(script)
        self.assert_success(result)
        self.assertIn('Image smoke checks passed.', result.stdout)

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

    def test_tools_without_capabilities(self):
        script = """git init -q repo && git -C repo -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m x
! command -v openspec >/dev/null && echo OPENSPEC_ABSENT
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-all true && echo BWRAP_OK
"""
        result = self.shell(script)
        self.assert_success(result)
        self.assertIn('OPENSPEC_ABSENT', result.stdout)
        self.assertIn('BWRAP_OK', result.stdout, result.stderr)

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

    def test_antigravity_settings_win_over_toolchain_variables(self):
        # The launcher's fixed Antigravity setting holds in the session while a
        # toolchain sets its own variable.
        recipe = self.archive_recipe('noisy', {'noisy': 'noisy'}, env={'NOISY_HOME': {'toolchain': ''}})
        self.assert_success(self.toolchain('add', str(recipe)))
        result = self.shell('''test "$NOISY_HOME" = /toolchains/noisy
test "$AGY_CLI_DISABLE_AUTO_UPDATE" = true
echo settings-ok
''')
        self.assert_success(result)
        self.assertIn('settings-ok', result.stdout)


if __name__ == '__main__':
    unittest.main()
