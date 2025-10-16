from cx_Freeze import Executable, setup
import certifi

build_exe_options = {
    "packages": ["textual", "pygit2", "yaml", "certifi"],
    "include_files": [
        ("hyphae/styles.tcss", "styles.tcss"),
        ("config.yaml", "config.yaml"),
        (certifi.where(), "cacert.pem"),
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
                "HyphaeShortcut",          # Shortcut (primary key)
                "ProgramMenuFolder",       # Directory_
                "Hyphae",                  # Name shown in Start Menu
                "TARGETDIR",               # Component_  <-- IMPORTANT
                "[TARGETDIR]hyphae.exe",   # Target      <-- points to file in TARGETDIR
                "",                        # Arguments
                "A modern Python project", # Description
                None,                      # Hotkey
                None,                      # Icon_
                0,                         # IconIndex
                None,                      # ShowCmd
                "TARGETDIR",               # WkDir
            )
        ]
    },
}

executables = [
    Executable(
        "hyphae/main.py",
        base=None,                 # use "Win32GUI" if you want no console window
        target_name="hyphae.exe",  # <- ensure the file name matches the shortcut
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
