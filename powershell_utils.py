# powershell_utils.py
import subprocess
from typing import Tuple

def run_powershell(ps_script: str) -> Tuple[bool, str]:
    """
    Run a PowerShell command or script.
    Returns (success_flag, combined_output).
    """
    try:
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-Command", ps_script
            ],
            capture_output=True,
            text=True,
            shell=False
        )
        output = (completed.stdout or "") + (completed.stderr or "")
        success = (completed.returncode == 0)
        return success, output.strip()
    except Exception as e:
        return False, f"Exception while running PowerShell: {e}"
