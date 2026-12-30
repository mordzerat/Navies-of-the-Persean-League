# Campaign engine checks

These tests run on Windows with Starsector 0.98.5a-RC10 and JDK 17. They use the existing League workshop's windowless graphics library. It is a private test dependency and is excluded from the mod. The Java harness uses version-specific game internals to create a new campaign. The actual patrols come from Starsector's own `MilitaryBase.createPatrol`.

## Repeating the checks

From the project root, build the runtime JAR first. Set `NPL_GAME` to the game directory and `NPL_JDK` to the JDK bin directory if the defaults in `engine_test.py` differ from your installation. Set `NPL_HEADLESS` to the windowless test JAR if it is outside the neighboring `League/headless-test` directory.

```powershell
python build.py
python tests/engine/engine_test.py vanilla only_pla only_att packs standalone pla att three allpacks
python tests/compare_campaigns.py
python tests/engine/summarize.py
```

The harness creates disposable profiles in `build/engine`, separate from the campaign used for play. It runs one game at a time and copies only the selected mods into each profile. A process-local Java preferences overlay hides the normal Continue shortcut and retains all test writes in memory. The launcher can still read the existing configuration. The engine deliberately starts without a display or sound.

| Profile | Enabled mods in addition to vanilla |
| --- | --- |
| vanilla | None |
| only_pla | Persean League Additions |
| only_att | Against the Threat |
| packs | Both ship packs |
| standalone | Navies of the Persean League |
| pla | Navies and Persean League Additions |
| att | Navies and Against the Threat |
| three | Navies and both ship packs |
| allpacks | All three, Ship and Weapon Pack, NEON's Ship Pack, Wondrous Weapons, JaydeePiracy and their required libraries |

## Checking an installed mod list

With Navies enabled in the launcher, run the following from the source directory. Allow room for four private copies of the game data and enabled mods under `build/engine`.

```powershell
python -B tests/engine/engine_test.py livebase full reloadbase upgrade
python -B tests/compare_campaigns.py --installed
```

The first pair creates campaigns without and with the installed copy of Navies. The second pair loads separate copies of the successful `livebase` save, first without Navies and then with it. Keep the launcher selection unchanged between runs. All four profiles check the enabled IDs reported by the engine. They copy shared settings and mission data and leave player campaign slots alone. These runs use the bundled Java runtime and skip external launch agents and rendering caches.

The nine release profiles above have separate summaries. To inspect their saved patrol records without running the engine, use `python -B tests/compare_campaigns.py --samples`.

## Reading the samples

The fixed campaign seed is `MN-6220161374455595110`. The test skips initial time advancement. For each of nine League ports it requests four fast, four combat and four heavy patrols on matching route seeds. This includes artificial requests at stations that ordinarily have no such patrol. Each sample checks the faction and flagship, and 45 of the 108 patrols per profile are explicitly inflated to generate their fitted ships. The FP and DP totals count non-civilian fleet members excluding fighter wings, using the game's fleet point cost and unmodified deployment cost. `pla_ships` and `att_ships` count hull appearances across the whole sample, including federal patrols.

Separate checks request 48 additional light patrols each from Kazeron and Laicaille to test visiting detachments. The standalone, pla, att and three profiles reload the new campaign's initial save and generate 12 additional fast patrols at Fikenhild to verify the campaign hook returns. These checks sit outside the 108-patrol totals. A blank CSV cell means the probe was not applicable or was not run.

The tests check the registered Codex entries and dialogue rule loading. They do not exercise the graphical Codex, conversation choices, combat outcomes, long-term campaign conditions or an existing player's save. GraphicsLib disables shaders under the windowless renderer. Keep the logs and test saves in the local build directory.
