from pathlib import Path
import shutil
import subprocess
import sys

project = Path(__file__).resolve().parent
kit = project.parent / 'vendor/ridetube'
shutil.copytree(project / 'app', kit / 'apps/seampl_mic')
subprocess.run([sys.executable, 'kit/tools/build.py', '--language', 'en', 'seampl_mic'], cwd=kit, check=True)
