"""Install the UE playable slice in one editor session.

This keeps the editor open while the four Blueprint/map installers run in a
known order. Dev.ps1 can call this once instead of paying the editor startup
cost for every individual asset.
"""
import os
import runpy

import unreal


SCRIPT_DIR = os.path.dirname(__file__)
STEPS = [
    ("ConfigureDuoPlayers.py", "[MutualNoYield][DUO] two-player assets installed"),
    ("PolishDuoCharacter.py", "[MutualNoYield][POLISH] saved rounded DuoBeanBody and DuoBeanHead shells"),
    ("InstallDuoCrouch.py", "[MutualNoYield][CROUCH] crouch installed"),
    ("InstallSweeperAcceleration.py", "[MutualNoYield][SWEEPER_ACCEL] installed"),
    ("InstallSweeperHub.py", "[MutualNoYield][HUB] center sweeper hub installed"),
    ("InstallArenaDirector.py", "[MutualNoYield][DIRECTOR] ArenaDirector installed"),
    ("InstallEliminationKillZ.py", "[MutualNoYield][ELIMINATION] KillZ and elimination state contract installed"),
    ("CreateArenaHUD.py", "[MutualNoYield][HUD] HUD installed"),
]

for filename, marker in STEPS:
    crouch_asset = os.path.join(unreal.Paths.project_dir(), "Content", "MutualNoYield", "Input", "IA_Crouch.uasset")
    if filename == "InstallDuoCrouch.py" and os.path.exists(crouch_asset):
        unreal.log("[MutualNoYield][INSTALL] skipping already-installed duo crouch")
        continue
    path = os.path.join(SCRIPT_DIR, filename)
    unreal.log("[MutualNoYield][INSTALL] running " + filename)
    runpy.run_path(path, run_name="__main__")
    unreal.log("[MutualNoYield][INSTALL] completed " + marker)

unreal.log("[MutualNoYield][INSTALL] complete playable demo installed")
