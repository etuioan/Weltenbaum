import re
from dataclasses import dataclass

from ..harness.sandbox import WORKDIR, DockerSandbox, pack

GRADING_DIR = "/tmp/grading"
GRADING_TIMEOUT = 60

# -I plus appending the project last keeps a file like /work/unittest.py from replacing the real module.
_RUN_HIDDEN_TEST = (
    f"python -I -c \"import sys, unittest; sys.path.insert(0, '{GRADING_DIR}'); "
    f"sys.path.append('{WORKDIR}'); unittest.main(module='hidden_test')\""
)
# The exit code alone is not enough, submitted code could call os._exit(0).
_ALL_PASSED = re.compile(r"^Ran [1-9]\d* tests? in .*\n\nOK\s*\Z", re.MULTILINE)


@dataclass(frozen=True)
class Grade:
    passed: bool
    feedback: str


def grade(project_archive: bytes, hidden_test: bytes) -> Grade:
    """Runs the hidden test in a fresh sandbox, so nothing from the attempt is still running."""
    with DockerSandbox() as sandbox:
        sandbox.put(project_archive)
        sandbox.put(pack({"hidden_test.py": hidden_test}), GRADING_DIR)
        result = sandbox.run(_RUN_HIDDEN_TEST, GRADING_TIMEOUT)
    passed = result.exit_code == 0 and _ALL_PASSED.search(result.output) is not None
    return Grade(passed, result.output)
