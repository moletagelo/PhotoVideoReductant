import os
import subprocess
import sys


def test_cli_help_runs():
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(["src", env.get("PYTHONPATH", "")]).strip(os.pathsep)

    result = subprocess.run(
        [sys.executable, "-m", "photovideo_reductant", "--help"],
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )

    assert result.returncode == 0
    assert "analyze" in result.stdout
    assert "extract" in result.stdout
