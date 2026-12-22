import pytest

from weltenbaum.harness.sandbox import MAX_OUTPUT_BYTES, DockerSandbox, pack

pytestmark = pytest.mark.docker


@pytest.fixture(scope="module")
def sandbox():
    with DockerSandbox() as running:
        yield running


def test_reports_exit_code_and_both_output_streams(sandbox):
    result = sandbox.run("echo out; echo err >&2; exit 3", timeout=10)
    assert (result.exit_code, result.output) == (3, "out\nerr\n")


def test_has_no_network(sandbox):
    result = sandbox.run("ls /sys/class/net", timeout=10)
    assert result.output.split() == ["lo"]


def test_runs_without_privileges(sandbox):
    assert sandbox.run("id -u", timeout=10).output == "1000\n"
    assert sandbox.run("touch /usr/bin/new", timeout=10).exit_code != 0


def test_stops_slow_commands(sandbox):
    assert sandbox.run("sleep 30", timeout=1).timed_out


def test_caps_endless_output(sandbox):
    assert len(sandbox.run("yes", timeout=10).output) == MAX_OUTPUT_BYTES


def test_files_move_from_one_sandbox_to_the_next(sandbox):
    sandbox.put(pack({"pkg/a.py": b"A = 1\n"}))
    sandbox.run("echo 'B = 2' > pkg/b.py", timeout=10)
    with DockerSandbox() as other:
        assert other.run("ls", timeout=10).output == ""
        other.put(sandbox.snapshot())
        assert other.run("cat pkg/a.py pkg/b.py", timeout=10).output == "A = 1\nB = 2\n"
