"""Lets the tests import the tool from the folder above, and gives them a throw-away git repository."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "still_there.py")
sys.path.insert(0, ROOT)
os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")           # nobody's own git settings


class Repo:
    """A git repository in a temporary folder that is gone after the test."""

    def __init__(self, case):
        self.dir = os.path.realpath(tempfile.mkdtemp())
        case.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dir, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, text):
        full = os.path.join(self.dir, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def write_bytes(self, path, data):
        with open(os.path.join(self.dir, path), "wb") as f:
            f.write(data)

    def commit(self, message="work"):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def tool(self, *args):
        """-> (exit code, everything the tool printed)"""
        run = subprocess.run([sys.executable, TOOL, *args], cwd=self.dir, capture_output=True, text=True)
        return run.returncode, run.stdout + run.stderr
