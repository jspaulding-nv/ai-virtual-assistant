"""Exercise bootstrap command ordering without installing packages on the host."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class StartupCompletionTests(unittest.TestCase):
    def run_startup(self, app_status=2, jupyter_status=0):
        source = Path(__file__).with_name("startup.sh").read_text()
        # Run the real entry point, logging and exit traps with VM operations
        # replaced. Capturing output also catches a logger that never closes.
        definitions = source.rsplit('main "$@"', 1)[0]
        overrides = f'''
log() {{ printf '%s\\n' "$*"; }}
stop_influxdb_if_present() {{ :; }}
resolve_repo_dir() {{ return 0; }}
ensure_python_tools() {{ :; }}
start_jupyter() {{ return {jupyter_status}; }}
ensure_docker() {{ :; }}
start_compose_stack() {{ return {app_status}; }}
main
'''
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, LOG_FILE=str(Path(directory) / "startup.log"))
            return subprocess.run(["bash", "-c", definitions + overrides], env=env,
                                  capture_output=True, text=True, timeout=5)

    def test_missing_notebook_key_finishes_successfully_and_closes_logger(self):
        result = self.run_startup(app_status=2)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Startup complete.", result.stdout)
        self.assertIn("Launchable startup exit status: 0", result.stdout)

    def test_real_app_failure_remains_a_failure(self):
        result = self.run_startup(app_status=1)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Startup complete.", result.stdout)
        self.assertIn("Launchable startup exit status: 1", result.stdout)

    def test_unhealthy_jupyter_prevents_success(self):
        result = self.run_startup(jupyter_status=1)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Startup complete.", result.stdout)
        self.assertIn("Launchable startup exit status: 1", result.stdout)

    def test_jupyter_service_is_detached_and_uses_lab_environment(self):
        source = Path(__file__).with_name("startup.sh").read_text()
        function = re.search(r"^start_jupyter_service\(\) \{\n.*?^\}", source, re.M | re.S).group()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = dict(os.environ, UNIT_FILE=str(root / "jupyter.service"),
                       COMMAND_LOG=str(root / "commands"), LAB_VENV_DIR="/lab/venv")
            script = '''set -eu
sudo() {
  if [[ "$1" == tee ]]; then cat > "$UNIT_FILE";
  else printf '%s\\n' "$*" >> "$COMMAND_LOG"; fi
}
'''
            result = subprocess.run(["bash", "-c", script + function +
                                     '\nstart_jupyter_service /lab /lab/tree/lab.ipynb\n'],
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            unit = (root / "jupyter.service").read_text()
            self.assertIn('ExecStart="/lab/venv/bin/jupyter" lab', unit)
            self.assertIn("--ServerApp.port_retries=0", unit)
            self.assertIn("StandardOutput=append:", unit)
            self.assertEqual((root / "commands").read_text().splitlines(), [
                "systemctl daemon-reload", "systemctl enable aiva-jupyter.service",
                "systemctl restart aiva-jupyter.service"])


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
