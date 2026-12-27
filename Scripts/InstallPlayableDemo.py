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
    ("FinalizePlayableArena.py", "[MutualNoYield] Final playable arena geometry installed"),
    ("InstallEdgeFallGuard.py", "[MutualNoYield][EDGE_GUARD] installed"),
    ("PolishDuoCharacter.py", "[MutualNoYield][POLISH] saved rounded DuoBeanBody and DuoBeanHead shells"),
    ("TuneDuoCamera.py", "[MutualNoYield][CAMERA] oblique arena camera installed"),
    ("InstallDuoCrouch.py", "[MutualNoYield][CROUCH] crouch installed"),
    ("InstallP2Keyboard.py", "[MutualNoYield][P2_INPUT] P2 keyboard assets installed"),
    ("InstallSweeperAcceleration.py", "[MutualNoYield][SWEEPER_ACCEL] installed"),
    ("InstallSweeperPush.py", "[MutualNoYield][SWEEPER_PUSH] installed"),
    ("InstallSweeperHub.py", "[MutualNoYield][HUB] center sweeper hub installed"),
    ("InstallArenaDirector.py", "[MutualNoYield][DIRECTOR] ArenaDirector installed"),
    ("InstallEliminationKillZ.py", "[MutualNoYield][ELIMINATION] KillZ and elimination state contract installed"),
    ("AddArenaLighting.py", "[MutualNoYield] Arena lighting installed"),
    ("ApplyArenaVisuals.py", "[MutualNoYield][VISUALS] arena materials, lights, and backdrop saved"),
    ("CreateArenaHUD.py", "[MutualNoYield][HUD] HUD installed"),
]

for filename, marker in STEPS:
    path = os.path.join(SCRIPT_DIR, filename)
    unreal.log("[MutualNoYield][INSTALL] running " + filename)
    runpy.run_path(path, run_name="__main__")
    unreal.log("[MutualNoYield][INSTALL] completed " + marker)

unreal.log("[MutualNoYield][INSTALL] complete playable demo installed")
