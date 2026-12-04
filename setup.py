"""Ships the lessons, facts, examples and Lean sources inside the wheel as qed/_data."""

import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

DATA = ("tutor", "tutor-paper", "examples", "facts", "lean")
SKIP = shutil.ignore_patterns(".lake", ".progress.json", "__pycache__")


class BuildWithData(build_py):
    def run(self):
        super().run()
        out = Path(self.build_lib) / "qed" / "_data"
        for name in DATA:
            shutil.copytree(name, out / name, ignore=SKIP, dirs_exist_ok=True)


setup(cmdclass={"build_py": BuildWithData})
