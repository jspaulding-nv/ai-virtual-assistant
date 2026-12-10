"""Exercise bootstrap command ordering without installing packages on the host."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class PythonBootstrapTests(unittest.TestCase):
    def run_bootstrap(self, *, missing_venv_support=False, pip_failure=False):
        source = Path(__file__).with_name("startup.sh").read_text()
        function = re.search(r"^ensure_python_tools\(\) \{\n.*?^\}", source, re.M | re.S).group()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            system_python = bin_dir / "python3"
            system_python.write_text('''#!/bin/bash
printf 'system-python %s\\n' "$*" >> "$CALL_LOG"
[[ "$1 $2" == '-m venv' ]] || exit 90
if [[ "$MISSING_VENV" == 1 && ! -f "$MOCK_ROOT/attempted" ]]; then
  touch "$MOCK_ROOT/attempted"
  exit 1
fi
mkdir -p "$3/bin"
cp "$MOCK_ROOT/venv-python" "$3/bin/python"
cp "$MOCK_ROOT/jupyter" "$3/bin/jupyter"
''')
            venv_python = root / "venv-python"
            venv_python.write_text('''#!/bin/bash
printf 'venv-python %s\\n' "$*" >> "$CALL_LOG"
if [[ "$2" == pip && "$PIP_FAILURE" == 1 ]]; then exit 23; fi
''')
            jupyter = root / "jupyter"
            jupyter.write_text('#!/bin/bash\nprintf "jupyter %s\\n" "$*" >> "$CALL_LOG"\n')
            for executable in (system_python, venv_python, jupyter):
                executable.chmod(0o755)
            env = dict(os.environ, MOCK_ROOT=str(root), CALL_LOG=str(root / "calls"),
                       LAB_VENV_DIR=str(root / "venv"),
                       MISSING_VENV="1" if missing_venv_support else "0",
                       PIP_FAILURE="1" if pip_failure else "0",
                       PATH=f"{bin_dir}:{os.environ['PATH']}")
            script = 'set -eu\nlog() { :; }\napt_install() { echo "apt $*" >> "$CALL_LOG"; }\n'
            result = subprocess.run(["bash", "-c", script + function + '\nensure_python_tools\n'],
                                    env=env, capture_output=True, text=True)
            return result.returncode, (root / "calls").read_text()

    def test_installs_only_into_venv_and_registers_kernel(self):
        status, calls = self.run_bootstrap()
        self.assertEqual(status, 0)
        self.assertNotIn("system-python -m pip", calls)
        self.assertNotIn("--user", calls)
        self.assertNotIn("--break-system-packages", calls)
        self.assertIn("venv-python -m pip install", calls)
        self.assertIn("venv-python -m ipykernel install --prefix", calls)
        self.assertIn("jupyter lab --version", calls)

    def test_installs_ubuntu_venv_support_and_retries(self):
        status, calls = self.run_bootstrap(missing_venv_support=True)
        self.assertEqual(status, 0)
        self.assertIn("apt python3-venv", calls)
        self.assertEqual(calls.count("system-python -m venv"), 2)

    def test_pip_failure_stops_before_kernel_setup(self):
        status, calls = self.run_bootstrap(pip_failure=True)
        self.assertNotEqual(status, 0)
        self.assertNotIn("ipykernel install", calls)
        self.assertNotIn("jupyter lab --version", calls)


if __name__ == "__main__":
    unittest.main()
