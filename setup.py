"""Setup script for cx_Freeze to build the Hyphae application."""

import os

import certifi  # <-- add this import
from cx_Freeze import Executable, setup

certifi_cacert = certifi.where()

build_exe_options = {
    "packages": ["textual", "pygit2", "yaml", "certifi"],
    "excludes": [],
    "include_files": [
        ("hyphae/styles.tcss", "styles.tcss"),
        ("config.yaml", "config.yaml"),
        # Bundle a copy of certifi's CA file next to the exe:
        (certifi_cacert, "cacert.pem"),
    ],
    "include_msvcr": False,
}

executables = [
    Executable(
        "hyphae/main.py",
        base=None,
        target_name="hyphae",
        icon=None,
    )
]

setup(
    name="Hyphae",
    version="0.1.0",
    description="A modern Python project",
    options={"build_exe": build_exe_options},
    executables=executables,
)
