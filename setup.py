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

bdist_msi_options = {
    "upgrade_code": "{ef17f15a-ab45-442f-b4d9-73c697c6e3c8}",
    "add_to_path": False,
    "initial_target_dir": r"[LocalAppDataFolder]\Hyphae",
    "data": {
        "Shortcut": [
            (
                "Hyphae",  # Shortcut
                "ProgramMenuFolder",  # Directory_
                "Hyphae",  # Name
                "hyphae.exe",  # Component_
                r"[LocalAppDataFolder]\Hyphae\hyphae.exe",  # Target
                "",  # Arguments
                "A modern Python project",  # Description
                None,  # Hotkey
                None,  # Icon_
                0,  # IconIndex
                None,  # ShowCmd
                None,  # WkDir
            )
        ]
    },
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
    options={"build_exe": build_exe_options, "bdist_msi": bdist_msi_options},
    executables=executables,
)
