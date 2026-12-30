# Contributing to Navies of the Persean League

Bug reports, ideas, dialogue, roster corrections, tests and code are welcome. For a larger change, open an issue first so the scope and balance tradeoffs can be discussed.

## Report a problem

Include the Starsector and Navies versions, the other mods enabled, what you expected and what happened. For a patrol issue, give its name, the port, the controlling faction and whether the patrol appeared before or after the last load. A screenshot of the fleet composition helps. For a crash, include the relevant excerpt of `starsector-core/starsector.log` after removing personal paths and account details.

## Before your first pull request

1. Read the [contributor agreement](CONTRIBUTOR-AGREEMENT.md). It provides for permanent transfer of rights to the project owner, credit under your chosen name and continued use of your own contribution.
2. If you agree, copy the example in [CONTRIBUTORS.md](CONTRIBUTORS.md) into the **Signed** section. Fill in your name, GitHub account and date. Send it from that account with your first pull request. The **Signature** check looks for that line.

Submit code through a pull request so the agreement check can run. Use issues and comments for discussion.

## Check your changes

Work from the source archive or repository. With Python 3.10 or newer you can check the packaged data and replay the recorded patrol samples without Starsector.

```powershell
python -B build.py --check-only --offline
python -B tests/compare_campaigns.py --samples
```

For the full build, install Starsector 0.98.5a-RC10 and JDK 17. Set `NPL_GAME` to the game directory and `NPL_JDK` to the JDK's `bin` directory if needed. Run `python -B build.py` to compile the plugin and run the guard checks. The roster comparison uses the locally installed packs. Describe any test you could not run.

Recorded samples describe the release that generated them. For changes to fleet generation, test new patrols in a disposable campaign with Navies alone and with any affected ship pack. Compare patrol sizes, fleet points and deployment points with the same setup without Navies. Check that the command returns after a reload. See the [verification notes](docs/verification.md) and `tests/engine/README.md` in the source archive.

## What to include

- Keep one topic per pull request. Describe the change a player will see, how you tested it and any remaining gaps.
- Preserve command IDs, League ownership and the existing patrol schedule. Keep optional pack references safe when the pack is absent.
- Include a regression check for a change to campaign behavior. Give the affected market, patrol type and hull IDs for roster changes.
- Identify third-party material with its source and license. Identify content created with an AI tool.
- Leave out game files, other mods' assets, credentials, private paths, logs and saves.
