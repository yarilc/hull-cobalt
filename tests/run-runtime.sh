#!/usr/bin/env bash
# Execute credential-free acceptance from native Linux volume storage.
set -Eeuo pipefail
root=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
image=${HULL_COBALT_IMAGE:-localhost/hull-cobalt:latest}
command -v podman >/dev/null || { printf 'Podman is required\n' >&2; exit 1; }
info=$(podman info --format '{{.Host.Security.Rootless}} {{.Host.OS}}')
[[ "$info" == 'true linux' ]] || { printf 'A Linux rootless Podman engine is required\n' >&2; exit 1; }
podman image exists "$image" || { printf 'Build the image first: HULL_COBALT_NETWORK=unrestricted HULL_COBALT_MAINTENANCE=1 HULL_COBALT_IMAGE=%s ./hull-cobalt.sh --hull-build --version\n' "$image" >&2; exit 1; }
# Mode selection: the default runs the unrestricted runtime suite. The agy
# image is the runner: it provides Python 3.11, Bash, Git, OpenSSL and the
# Podman client.
pattern=test_runtime.py
guard_environment=()
project_mode=ro
case "${1:-}" in
    --wrapper) pattern=test_wrapper.py ;;
    --qualification) pattern=test_qualification.py ;;
    --setup) pattern=test_setup.py; project_mode=rw ;;
    --setup-runtime) pattern=test_setup_runtime.py; project_mode=rw ;;
    --network-feasibility) pattern=test_network_feasibility.py ;;
    --network) pattern=test_network_runtime.py ;;
    --network-policy) pattern=test_network_policy.py ;;
    --mux) pattern=test_mux.py ;;
    --guard|--guard-idle)
        pattern=test_guard.py
        guard_toolchain=$(podman image inspect --format '{{.Id}}' \
            "${HULL_GUARD_TOOLCHAIN:-localhost/hull-cobalt-guard-toolchain:development}")
        guard_environment=(--env HULL_GUARD_TESTS=1 --env "HULL_GUARD_TOOLCHAIN=$guard_toolchain")
        if [[ "$1" == --guard-idle ]]; then
            guard_environment+=(--env HULL_IDLE_TESTS=1)
            set -- "$1" -k test_guarded_multiplex_idle_resume "${@:2}"
        fi
        ;;
    *) set -- '' "$@" ;;
esac
shift
if [[ "${CONTAINER_HOST:-}" == tcp://127.0.0.1:2375 ]]; then
    # The session engine also serves its API on its own Unix socket.
    host_socket=/run/user/1000/podman/podman.sock
    selinux=$(podman info --format '{{.Host.Security.SELinuxEnabled}}')
else
    socket=''
    if [[ "${CONTAINER_HOST:-}" == unix:///?* ]]; then
        socket=${CONTAINER_HOST#unix://}
    fi
    socket=${socket:-${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/podman/podman.sock}
    response=$(podman --remote --url "unix://$socket" info --format '{{.Host.Security.Rootless}}{{"\n"}}{{.Host.RemoteSocket.Path}}')
    selinux=$(podman --remote --url "unix://$socket" info --format '{{.Host.Security.SELinuxEnabled}}')
    [[ "$response" == true$'\n'* && "$response" != *$'\r'* ]] || { printf 'An accessible rootless Unix service is required\n' >&2; exit 1; }
    host_socket=${response#*$'\n'}
    host_socket=${host_socket#unix://}
fi
[[ "$host_socket" == /* && "$host_socket" != *$'\n'* && -n "${host_socket//\//}" ]] || {
    printf 'Runtime tests require an absolute host socket path\n' >&2
    exit 1
}
volume=''
cleanup() {
    status=$?
    [[ -z "$volume" ]] || podman volume rm --force "$volume" >/dev/null || true
    return "$status"
}
trap cleanup EXIT
volume=$(podman volume create)
native_root=$(podman volume inspect --format '{{.Mountpoint}}' "$volume")
# The runner needs the engine socket. Containers it starts keep their labels.
runner_security=()
[[ "$selinux" != true ]] || runner_security+=(--security-opt label=disable)
sample_environment=()
for name in HULL_TEST_ENGINE_SAMPLE HULL_TEST_SYSTEMD_SAMPLE; do
    [[ -z "${!name:-}" ]] || sample_environment+=(--env "$name=${!name}")
done
podman run --rm --interactive --userns=keep-id --user "$(id -u):$(id -g)" \
    "${runner_security[@]}" \
    --volume "$root:$root:$project_mode" --volume "$native_root:$native_root:rw" \
    --volume "$host_socket:/run/podman/podman.sock:rw" --workdir "$root" \
    --env CONTAINER_HOST=unix:///run/podman/podman.sock \
    --env HULL_RUNTIME_TESTS=1 --env HULL_RUNTIME_TESTS=1 \
    --env "HULL_TEST_STATE_ROOT=$native_root" \
    --env "HULL_TEST_STATE_ROOT=$native_root" "${guard_environment[@]}" "${sample_environment[@]}" \
    --env "HULL_COBALT_IMAGE=$image" --env HOME=/tmp \
    --tmpfs /tmp:rw,exec,nosuid,nodev,mode=1777 \
    --mount type=tmpfs,destination=/hull-test-tmp,tmpfs-mode=0700,U=true,tmpfs-size=1g \
    --env HULL_TEST_TMPDIR=/hull-test-tmp \
    --entrypoint python3 "$image" -B -m unittest discover -s tests -p "$pattern" -v "$@"
