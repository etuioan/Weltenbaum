import io
import subprocess
import tarfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Protocol, Self

WORKDIR = "/work"
TIMEOUT_EXIT_CODE = 124
MAX_OUTPUT_BYTES = 200_000


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    output: str

    @property
    def timed_out(self) -> bool:
        return self.exit_code == TIMEOUT_EXIT_CODE


class SandboxError(RuntimeError):
    """Docker itself failed, not the command inside the sandbox."""


class Sandbox(Protocol):
    def run(self, command: str, timeout: int) -> CommandResult: ...


class DockerSandbox:
    """A throwaway container without network, secrets or host mounts."""

    def __init__(self, image: str = "python:3.12-slim"):
        self._image = image
        self._name = f"weltenbaum-{uuid.uuid4().hex[:12]}"

    def __enter__(self) -> Self:
        _docker(
            "run", "--detach", "--rm", "--init",
            "--name", self._name,
            "--pull", "never",
            "--network", "none",
            "--user", "1000:1000",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--tmpfs", f"{WORKDIR}:exec,uid=1000,gid=1000,size=128m",
            "--tmpfs", "/tmp:exec,size=128m",
            "--memory", "1g",
            "--cpus", "1",
            "--pids-limit", "256",
            "--env", "HOME=/tmp",
            "--env", "PYTHONDONTWRITEBYTECODE=1",
            "--workdir", WORKDIR,
            self._image, "sleep", "infinity",
        )  # fmt: skip
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        subprocess.run(["docker", "kill", self._name], capture_output=True, timeout=60)

    def run(self, command: str, timeout: int) -> CommandResult:
        # head caps the output inside the container, otherwise `yes` would fill the host's memory.
        script = (
            f'set -o pipefail; timeout --kill-after=2 {timeout} bash -c "$1" 2>&1'
            f" | head --bytes={MAX_OUTPUT_BYTES}"
        )
        args = ["docker", "exec", self._name, "bash", "-c", script, "bash", command]
        try:
            done = subprocess.run(args, capture_output=True, timeout=timeout + 10)
        except subprocess.TimeoutExpired as error:
            # Happens when a background process keeps the output pipe open.
            return CommandResult(TIMEOUT_EXIT_CODE, (error.stdout or b"").decode(errors="replace"))
        if b"Error response from daemon" in done.stderr or b"Cannot connect to" in done.stderr:
            raise SandboxError(done.stderr.decode(errors="replace").strip())
        return CommandResult(done.returncode, done.stdout.decode(errors="replace"))

    def put(self, archive: bytes, target: str = WORKDIR) -> None:
        script = 'mkdir -p "$1" && tar --extract --directory "$1"'
        _docker("exec", "--interactive", self._name, "bash", "-c", script, "bash", target, stdin=archive)

    def snapshot(self) -> bytes:
        return _docker("exec", self._name, "tar", "--create", "--directory", WORKDIR, ".")


def pack(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def read_tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
    }


def _docker(*args: str, stdin: bytes | None = None) -> bytes:
    done = subprocess.run(["docker", *args], input=stdin, capture_output=True, timeout=60)
    if done.returncode != 0:
        raise SandboxError(done.stderr.decode(errors="replace").strip())
    return done.stdout
