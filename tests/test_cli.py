import subprocess
import sys


def test_cli_does_not_load_video_backend_for_detector_commands():
    result = subprocess.run([sys.executable, '-c', "import sys; import ece253.cli; assert 'av' not in sys.modules"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
