"""Per-agent check that the shared components equal the sandbox-container reference copy.

Complements the shared ``tests/test_alignment.py`` (identifier scan and
wrapper consistency) with a byte-identity check: ``network/``, ``setup/`` and
the shared tests must stay byte-identical to ``sandbox-container`` at the reference
tag; a defect is fixed there first and copied afterwards.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_TAG = 'sandbox-ref-54'
REFERENCE_COMMIT = 'c712cd3b3eff0175f8ba767ebc940c52bdeb98f2'
SIBLING = ROOT.parent / 'sandbox-container'
# Shared directories whose complete file set is fixed by the manifest.
CLOSED_DIRECTORIES = ('launcher', 'network', 'setup')
SKIPPED_PARTS = ('__pycache__', 'bin')
MANIFEST = {
    'launcher/core.sh': 'c5507433a80a40cf1f726c3b48be247aa6040e6c7ecb5b7c525bd46b1111f4c3',
    'launcher/engine/.containerignore': '41145317329e25d97b965c86958e771887bf4501b604b1491920ba3e220010f1',
    'launcher/engine/Containerfile': 'd537b5121ef12a442c85da99ce75f915d511de73541a3c3d74346b428575aa58',
    'launcher/engine/cgroup.sh': 'a6848773b126e1a6c01f8008ac51e29b4bda8a8eddef37244ff006a9a0a94d08',
    'launcher/engine/containers.conf': '9bdd1c5bcb58dfb84fa9366b18808c61ac8c962d56fa994e4acb7e0ace11453b',
    'launcher/engine/entrypoint.sh': '2dd2501a69b672e3e616a9e73881308e08e1b87ead06ecf621c7cdb0d1afe474',
    'launcher/engine/resolv.conf': '8e40d95c29f83fe652b8a5d0dfda2ecfd94f9b51e0f406a517de1a3aa3fc6ad5',
    'launcher/engine/start.sh': 'db8a86adf238138aec7ae822818c68fe855b2072d79ec9f17d4d87d234cb54ea',
    'launcher/engine/storage.conf': '79b646bc37a283ced2525bb278deebb0afe664f8fa92ed408c1d66034b2db9d3',
    'launcher/macos/entry.py': '7c96a189fbf8c30cee8c3089cf6dd9cbc398756fb3450659a3f9867561293bd8',
    'launcher/macos/guest.py': 'a12ece0ed309491d364d05904c74a826bc2e06cd8693ec106dacbefb4705688b',
    'launcher/windows/bootstrap.sh': '2074ccfc72ddf9923375ec2d812d0e77d98283b4bbdef82952afcb8d479aa5a2',
    'launcher/windows/core.ps1': '25fde41b131e0c7eabcbc10bc1b962c798ef8fe161f9df681854e3e76a7a6c37',
    'launcher/windows/enter.sh': '12c7844fddf9cf724b1f7fe3290e2e2b01de8459c1d9ceeb43901a5d53cada3f',
    'launcher/windows/install.ps1': 'fdb938da5a08059e1eb9760f3c7fc20fab68daddddd588d1566bb02a568e18b5',
    'launcher/windows/user-path.ps1': 'f72b1181925d8a1844d2e587ee0018f44b15ebc2b70c45df6f4e7bc912ef6458',
    'network/.containerignore': 'e5c672b142190365390c64057071e3701ee78146f800386fb851d646d5a2677f',
    'network/Containerfile': '4c3235e75d686364005c09bad7deee38b3168f29a76c0467fe3153cf10111049',
    'network/README.md': '4b1b8ff7ee79bf08b4d0f0bb7a6533efff3d207c9bf0a4bc101000116602aacc',
    'network/agent_budgets.py': '96164f336b5a1b90098f00444612f9d45ae8a08c526f46abbfc75d7ac815d435',
    'network/agent_profile.py': 'b5966fea823594c9f5ed4b0ab42917dccdb0e07903f422456509001a80ace941',
    'network/build-guard.sh': 'd2d0501141ca6209ab483b61a88d405ff31224891fa5aef59f8cc09e29b6e9fa',
    'network/control.py': '48d276b491fe7e9e4fdd41b1622f85d4ea9169891c5a8b6ba195ccd0b1e380c4',
    'network/guard-build.Containerfile': 'a3b35facaa2ff3b2d16ad1b22f2e778df82532e47425ab7fe1e66d7bf1d70d2a',
    'network/guard.c': 'b297239e5bc789ebe27b224efd0021bd4c2319b67743c34cacde7285a90a1f6d',
    'network/guard_landlock.h': '8d490d342fa3b037f494cb32578c204302bbb8208c20ee74f5486388110744d0',
    'network/guard_seccomp.h': 'b212e69a0d7fbbfbbb81d62b68e642429a7f05a5a084b62554a78957c86d4fd2',
    'network/mirror.py': '394b848c5e96e717c532527ef02ff1bc63344d25badff127a18568917642e1a2',
    'network/mirror_cache.py': 'a80e731a4267a2767804afdc2cd3279c8d096618f238d80468b8262c6ec34056',
    'network/mirror_metadata.py': '058a6d1038306e31241dcd3b802cd522ac2ad00a4d4d6a6534f802302e0fed15',
    'network/mirror_policy.py': '09a7a44c6a914419f892af63309f7ea405b817dffc53e48a4926a5b37911f0dc',
    'network/mirror_settings.py': '493c5ca9a657485cbc02cc996f64ece914fd6e325ac1f48a857715ea12116be8',
    'network/mux.py': '7f1fb734a44fcc21fac6ea1279e860e97c91290ea7c76b599654d75916754e86',
    'network/platform_check.py': '12924ac8cca286f06d8c2d1bdb8ef9e811974192d4dc7e6f137942375a0ddd2a',
    'network/policy.py': '685913d429adf63c0c28845bdbf823d272ddefc1d92ac65fef2028801c7ea8dd',
    'network/proxy.py': '4a17e486e37e0c0b5080359fd9a090755c9c8d7f0c824f71e02020eee3ecf613',
    'network/proxy_hardening.py': 'f528ba746a459586f490e266920c7def794139bda53a42db75894b2943b7a579',
    'network/qualification_peer.py': '6adf4606344265844234b61fd53073f4f968cd59fa12da1996a6386bc2b0e5b0',
    'network/qualification_probe.py': '3fd24667020e1528eb6f4730752737a8db5aca00ed1a242cf67be39ce86c1cf3',
    'network/qualification_proxy.py': '0fa0a98eb36a56c0fb234b7b01def025f6a38caf789fe5488dc8a1eec1511e92',
    'network/qualification_records.py': '53c65cc00f35c6020cac52228ca7d11dce871b661ff6a6a86afdd87191207474',
    'network/qualification_runtime.py': 'fd4e0702fa816f9598a7c379a0c8563c14eed1488d1a8321ea4b72ee8b792fa1',
    'network/qualify.py': 'df5b89b36538f44523bac7f62c155c2d6e5333e71a18cc1231c22d637a604d7f',
    'network/relay.py': 'bdc45050c39dbe999264e126360dfe8213632a4f69bcff69af312ccad5cc5e9e',
    'network/release_acceptance.json': '50c7caa261f64c534af10d02d6420d5b08ffd20d1a8cc25a6321350bf186cefe',
    'network/resolv.conf': '8e40d95c29f83fe652b8a5d0dfda2ecfd94f9b51e0f406a517de1a3aa3fc6ad5',
    'network/revisions.py': '41257d6ae7449e1ac0b553e314c1e65a32b73fe2d2cebb6e55e986004b5d22cd',
    'network/session.py': '38ecbfa250377bb28896ac8ebade27204510c0786a22d879f0564891d164bae5',
    'network/tls_client_hello.py': 'a4ce71c1710cb1dba7c9ad5889b16549b5d7ebb4a7ae7c2edbf96eab32771e80',
    'setup/common.py': '2121d58b4f634adc90df9d689500ddf7e2262296edc3b899148f54d8a1df1050',
    'setup/diagnostics.py': 'd6f2a81010f115f5631c829ccc70c39ba329b1baf44b393e34a33a884a3bdc3d',
    'setup/engine.py': 'cd5bb27485b913fe620516c07c0b36cb53883b5dc8d3637df0ab85c9d7278606',
    'setup/launch.py': 'dc6e8c12e9e1e0af29e985a5586ad893257160f0c938764afb69c69ba2bf54b6',
    'setup/mirrors.py': '05e4450b183fecee057a91ae389dd042bb28b032d4699cc8cce264ee46ba54c1',
    'setup/setup.py': 'f4560bdf5307f6ac304d7fc1e8f0ef5a50e1736e9807be77609a02175f42dd2c',
    'setup/smoke.py': '8b2675e5a817dd0d8c6a6a294c5da589f81b29574f5fc07e78939b5ca9f721d3',
    'setup/toolchains.py': '47c53c34d2239da65434cb35459e7476c8f43220f7cbdaed4644514131489d0e',
    'tests/fake_podman.py': '238a44f9da515f1242c1b0af62844659f4cdab9c43f44c41fa0bf1f3a3621f92',
    'tests/fixtures/agent/launcher.sh': 'd1093748a8d2b54150c3abf72461921798f00b56fe6349caf4b64fbe881ce3f4',
    'tests/fixtures/agent/policies/default.json': '4a990d9c90c90401c019faf5c7a96c083ae510b7a3507af584fec1f5bef8bb6f',
    'tests/fixtures/agent/profile.json': '25ea638dc7104e955b56b1c6663366c1a2d7280f92a04cb0997aece4b7d66d04',
    'tests/fixtures/shell-agent/launcher.sh': '0374bdeb8fec096a0b2b8eac9686eb85c8a2bb8b8e222744f877a89af1f4073b',
    'tests/fixtures/shell-agent/policies/default.json': 'a4a765ecaa63acb1f3aed3838b3f409a3c19dca57346ab284ce5ceda96b5f1fc',
    'tests/fixtures/shell-agent/profile.json': 'd254b6c0fdc5531c7fef98de074b206a753f4313394c4bfb2f0217134072376b',
    'tests/guard_bind_fixture.py': 'd6e4eb85cedb249ec9c6b4f2a026d14acbd5e1309a63ac036647be06781287cc',
    'tests/guard_mux_fixture.py': 'c641e419f5f2939c0c0af34d8a19dfcbcdf42302e0686e2d446bfad1bfc85f3d',
    'tests/guard_runtime_fixture.py': '6b41803115d149891213e6aa9940549ee91c10daf1ec066094cf3f9ab290905c',
    'tests/guard_syscall_mock.c': '56ba41dcf49c0f07b40dff43b5527b697f5682beb3f6ed14827230f8d7c86670',
    'tests/guard_terminal_probe.py': 'a4e5a6486c73c8cd3a43867e349e9cbe7b3721514e763152e2045c9cb6155f03',
    'tests/idle_mux_fixture.py': 'a85aff09892732f71f1c8436465a9d531dd027eab7cdc158c9073005d6508d58',
    'tests/mux_failure_fixture.py': 'a53da415f54bf98cceca6e546d705969c69a4d5619f5b3584cb35214353669b6',
    'tests/mux_fault_boundary.py': '159c120fd0fbd379217618181b03cc13b22fdb48efe4ed91565b80907195d37a',
    'tests/network_fixture.py': '1ca72af54ca825c4c081d04a26fd2a7deeeee9b785bd8da6aa945c2e87050786',
    'tests/proxy_budget_fixture.py': 'cde9c888d3842045752a93ec1963110749a3d9cd4d48ef76d199e0b4847fea67',
    'tests/sandbox_profile.py': 'ca73c66b3dc2e814197ca714b4dbe8ce7c3c4063b8dfd48b864a6869a563b87f',
    'tests/test_agent_profile.py': '51072b5c037496f5ad057610247d508c03ebe07e6b855ab440f8b9179c0b3ea6',
    'tests/test_alignment.py': '21b0c7b5ffc2f3cad3054e66a894b0c0ffb2e0b8145a19766470d6e9022812b7',
    'tests/test_dependency_mirror.py': '5e6eac4cd0ce67a9f961922c289fd9838eb0b79573f015a910d5c683a94cc0c4',
    'tests/test_engine.py': '47512b490d5a6f789eb0097cda6590f0a45bd41cc2e0a69262a38f9d42fb8304',
    'tests/test_guard.py': 'a754b73b70c290d3aa5e402d686e76fd81d360ba6c70e0e065543619946da8a4',
    'tests/test_launcher.py': 'a426558ac1cc58b0248ff382020448471ab06bd676f010ef28d0e9e6bf21225d',
    'tests/test_macos_launcher.py': '6944c60f513e5c32bbcf44c4f4197beef7256f44660171886a140f5e8780d977',
    'tests/test_mirror_profiles.py': 'cd02f52a28be115d7f7c1c0ccd75a2590d8acf2e486e14984e9b14d14921f8c5',
    'tests/test_mux.py': '2b238c3390f9dca5ba6ab4b78f58495ca0dcf549931ab60da183801aa3fbb5e8',
    'tests/test_network_feasibility.py': '9d17c308598e4c51739f9a9b4f171b59d521acf19acd109fa2fdcab64fe0b1c7',
    'tests/test_network_policy.py': '420630a7d741e9bab56b4f36fe6355695950b8dedecd6971198793fde7465519',
    'tests/test_platform.py': '3ba44f1d77b50fbcff62d584bf07995b2662e10b7350f1c3fe0066314865cf5f',
    'tests/test_qualification.py': 'abb4762910f5c080e477f071b2caa1da9fda339d4c3646573dc5035b1666b3c3',
    'tests/test_session.py': '8367352f0840f390287fb9a3397d706f42af58984009f05ff56983e7017ed38f',
    'tests/test_setup.py': '73edd738a15078510544dfdb730e36856d689a20c8629acdcf276beb236a6e5d',
    'tests/test_tls_client_hello.py': '7d8f889af0c4a8f6d40038bdbda915f3afa3adc08c47b5506a02180b595b7ccc',
    'tests/test_tls_proxy.py': '77f9dda900a8ee28ef76d018d862bd0475193f5b90840fd29005a04fe4403e83',
    'tests/test_toolchains.py': '647c4f7287fc892914054931ad89a37b39f7d6cfb250a051e2ce7a65c1800b29',
    'tests/test_windows_bootstrap.py': '2904d6057b83208f552f213226aad8ed8dbe0aaaeedab046bed7e4e2541a0ad8',
    'tests/test_windows_enter.py': 'c696a32b11e1b59ef695c71f8f8c9980a6caf8ffdec66c242a718f9b5a3ecb42',
    'tests/tls_binding_fixture.py': '062fe63ec1fc8ad399199a5f5823515070d5d1fa4ac62607f8722a61347f3331',
    'tests/windows/shim_tests.ps1': '6841e16efe90b2137c8d757fca7ff4130751b294a7e92d3ca21758a10db80a29',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def differences(root):
    """Changed, missing and extra shared files below ``root``."""
    found = []
    for name, expected in sorted(MANIFEST.items()):
        path = root / name
        if not path.is_file():
            found.append('missing ' + name)
        elif digest(path) != expected:
            found.append('changed ' + name)
    for directory in CLOSED_DIRECTORIES:
        for path in sorted((root / directory).rglob('*')):
            relative = path.relative_to(root)
            if path.is_file() and not any(part in SKIPPED_PARTS for part in relative.parts) \
                    and str(relative) not in MANIFEST:
                found.append('extra ' + str(relative))
    return found


def identifiers(root):
    return json.loads((root / 'agent/profile.json').read_text())['identifiers']


def literals(root, names):
    pattern = re.compile('|'.join(map(re.escape, names)), re.IGNORECASE)
    found = []
    for name in sorted(MANIFEST):
        for number, line in enumerate((root / name).read_text(errors='replace').splitlines(), 1):
            if pattern.search(line):
                found.append(f'{name}:{number}: {line.strip()[:120]}')
    return found


def scratch_copy(directory):
    copy = Path(directory)
    for name in (*CLOSED_DIRECTORIES, 'tests', 'agent'):
        if (ROOT / name).is_dir():
            shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns(*SKIPPED_PARTS))
    return copy


class ReferenceCopy(unittest.TestCase):
    def test_shared_files_match_the_reference_manifest(self):
        self.assertEqual(differences(ROOT), [])

    def test_manifest_detects_changed_missing_and_extra_files(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = scratch_copy(directory)
            target = copy / 'network/control.py'
            target.write_bytes(target.read_bytes() + b' ')
            setup = copy / 'setup/common.py'
            setup.write_bytes(setup.read_bytes() + b' ')
            (copy / 'network/mux.py').unlink()
            (copy / 'network/local.py').write_text('')
            self.assertEqual(differences(copy), [
                'changed network/control.py', 'missing network/mux.py', 'changed setup/common.py',
                'extra network/local.py'])

    @unittest.skipUnless((ROOT / 'agent/profile.json').is_file(), 'agent profile not written yet')
    def test_shared_files_contain_no_agent_identifiers(self):
        self.assertEqual(literals(ROOT, identifiers(ROOT)), [])

    @unittest.skipUnless((ROOT / 'agent/profile.json').is_file(), 'agent profile not written yet')
    def test_scan_detects_an_injected_identifier(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = scratch_copy(directory)
            target = copy / 'network/control.py'
            target.write_text(target.read_text() + '\n# ' + identifiers(ROOT)[0].title() + ' literal\n')
            found = literals(copy, identifiers(ROOT))
            self.assertEqual(len(found), 1)
            self.assertTrue(found[0].startswith('network/control.py:'))

    def test_sibling_checkout_at_the_reference_tag_matches(self):
        if not (SIBLING / '.git').exists():
            self.skipTest('no sibling sandbox-container checkout')
        commit = subprocess.run(['git', '-C', str(SIBLING), 'rev-parse', '--verify', '-q',
                                 REFERENCE_TAG + '^{commit}'], capture_output=True, text=True)
        if commit.returncode:
            self.skipTest('sibling checkout has no ' + REFERENCE_TAG)
        self.assertEqual(commit.stdout.strip(), REFERENCE_COMMIT)
        with tempfile.TemporaryDirectory() as directory:
            archive = subprocess.run(['git', '-C', str(SIBLING), 'archive', REFERENCE_TAG, *sorted(MANIFEST)],
                                     capture_output=True, check=True).stdout
            subprocess.run(['tar', '-x', '-C', directory], input=archive, check=True)
            self.assertEqual(differences(Path(directory)), [])
            result = subprocess.run(['diff', '-r', '-x', '__pycache__', '-x', 'bin', directory + '/network',
                                     str(ROOT / 'network')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
