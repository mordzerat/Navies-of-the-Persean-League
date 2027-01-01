# Navies of the Persean League

**[Download v1.0.1 (ZIP)](https://github.com/mordzerat/Navies-of-the-Persean-League/releases/download/v1.0.1/Navies-of-the-Persean-League-1.0.1.zip)** · [Release notes](https://github.com/mordzerat/Navies-of-the-Persean-League/releases/tag/v1.0.1)

**v1.0.1** works with the in-game Version Checker in [LunaLib](https://github.com/Lukas22041/LunaLib), which tells you when an update is out. LunaLib is optional. Patrols and dialogue are unchanged from v1.0.0.

**[Starsector 0.98.5a-RC10](https://fractalsoftworks.com/) · Standalone · No required mods**

A Madeiran captain wants enough fighter cover to bring the last tanker home. Across the Sector, the officers at Fikenhild want to know how many strike craft they can put over your flagship. Both fly the League flag.

Nine regional commands take turns on ordinary League patrol routes. Each has its own ship preferences, officer temperament, patrol names and answers when you hail them. They share one reputation and one commission. Picking a fight with the local watch can make you enemies all the way to Kazeron.

## Recommended companions

**For the full Persean League expansion, enable all three mods.** Navies gives the member worlds distinct fleets using the ships available to them. These two optional packs add **38 ships** you can fly yourself. Each also works on its own or with Navies alone.

| Ship pack | What you can fly | What to look for on patrol |
| --- | --- | --- |
| [Persean League Additions](https://github.com/mordzerat/Persean-League-Additions/releases) | Eight specialty ships with three fits each and twelve missions. Try the Petard’s siege torpedo or aim the Culverin’s gun by turning the whole battleship. | Mazalot favors the Gyrfalcon. Kazeron can draw a Culverin. The Alcazar fortress stays with the federal Fleet. |
| [Against the Threat](https://github.com/mordzerat/Against-the-Threat/releases) | Thirty ships with 70 fits. Choose Screen for fleet defense, Aegis for beam missiles or Overridden for close combat on ten hulls. | Madeira favors Ravelin and Pheron escorts. Salamanca prizes the Xiphos. Laicaille may send an Akontion on trials. |

In this telling, the old midline fleet was built to fight the Hegemony. Then the League watched a Threat Fabricator replace its escorts in the middle of a battle. Member yards responded with specialist designs while Fleet ordered new screens and strike ships. Both programs follow the **League’s** discovery. You can meet their ships before your own first contact.

## Install and find a patrol

1. Close Starsector and back up your saves. Extract the runtime ZIP into the game’s `mods` folder. Check for `mods/Navies of the Persean League/mod_info.json`. Keep the source ZIP outside `mods`.
2. Enable **Navies of the Persean League** in the launcher. Install any companion packs in their own folders and enable them separately. Navies has no required libraries or ship packs.
3. Start a campaign or load a backed-up save. Look for **new** patrols at Kazeron, Madeira or Fikenhild. Fleets already in space keep their names and ships. Ordinary federal patrols still appear.
4. Open **Codex → League navies**. Hail a friendly regional patrol with your transponder on. Choose **“Whose colors are you flying?”** and then **“What's changed at the shipyards?”**

When updating, move the old folder out of `mods` before extracting its replacement. Keep any ship pack whose hulls are present in a save. Removing Navies mid-campaign remains untested.

[Field guide for captains](docs/field-guide.md) · [Balance and campaign tests](docs/verification.md)

## The local commands

| Command | Home ports | Role | Local assignment chance |
| --- | --- | --- | ---: |
| Kazeronian Navy | Kazeron | Heavier line ships and artillery | 50% |
| Royal Westernesse Navy | Fikenhild, Athulf, Suddene | Mobile carriers and strike craft | 70% |
| Madeiran Navy | Madeira, Cibola | Escort, interception and fighter cover | 65% |
| Mazalot Territorial Fleet | Mazalot | Small ships in close support | 65% |
| Salamanca Security Fleet | Salamanca | Aggressive pursuit and interception | 70% |
| Laicaille Naval Arsenal | Laicaille Habitat | Yard trials and precision fire | 60% |
| Yesod Defense Command | Yesod | Fuel works defense and missile interception | 45% |
| Mayasuran Naval Reserve | Mairaath | Reserve pilots and carrier escorts | 55% |
| Olinadu Corporate Security | Olinadu | Contract patrols and fast escorts | 60% |

The last column gives the chance to try a local assignment on an eligible home patrol. The final share depends on available hulls. Mairaath, Olinadu, Athulf, Suddene and Cibola start without patrol industries.

**Visiting crews** serve aboard existing light patrols. After a successful local roll at Laicaille or Kazeron, one draw in five goes to the Mayasuran Naval Reserve or Olinadu Corporate Security respectively. Both the home and host port must still belong to the League.

## Other compatible ship packs

These are optional choices for a larger fleet roster. Follow each pack’s own installation and dependency instructions. The numbers count hull IDs covered by the configuration, including support ships and ships reserved for federal service.

| Pack | Hull IDs | What it adds to League fleets |
| --- | ---: | --- |
| Ship/Weapon Pack | 7 | The Albatross escort destroyer suits Madeira, the Vulture fast cruiser suits Salamanca and the Victory battleship suits Kazeron. |
| NEON’s Ship Pack | 3 | Look for the Varanus destroyer at Yesod and the Mace cruiser at Kazeron. The Mule (UF) keeps its support role. |
| JaydeePiracy | 3 | The Hummingbird gunship can join Salamanca’s pursuit groups. Kazeron also accepts the Shoebill support minelayer and Eider battlecruiser. |
| Wondrous Weapons | 4 | Olinadu favors the Hermes Mk.II gunship and Ribaldo mining barge. The Igneon remains a tanker. |

Navies adds no ships or blueprints of its own. A hull must already be available to the League through the supplying market. A patrol with an unrecognized or excluded combat hull keeps its federal identity and original ships. That includes ten strategic designs from Against the Threat and two special Eagle variants from Ship/Weapon Pack.

## How patrol balance works

- **Patrol numbers** follow the existing schedule. Navies adds no routes, industries or reinforcements. League markets that change hands stop supplying regional patrols.
- **Doctrine** changes ship size, the mix of warships and carriers, and officer personalities for an individual patrol. Market multipliers, officer quality, ship quality and faction-wide settings stay unchanged.
- **Ship selection** can exchange combat ships for others in the same size and role before assigning officers. Across those exchanges, combat fleet points can fall by about 4% and cannot increase. Base deployment cost can move about 5% in either direction. Both limits round to whole points with a one-point minimum. They apply to the fleet already drawn under its local doctrine.
- **Campaign compatibility** depends on ordinary League patrol generation. Higher-priority fleet plugins take precedence. An overhaul that replaces patrol generation can suppress regional fleets. A custom fleet submitted with the same parameters can qualify. Navies leaves blockade, expedition, invasion and trade scripts alone.

## Configuration and source

Edit `data/config/npl_commands.csv` to change a command’s doctrine or set its share to zero. In `data/config/npl_rosters.csv`, zero excludes a combat hull from that command. Higher values up to four make it more likely to keep a ship already drawn. Restart Starsector after editing.

The [source ZIP](https://github.com/mordzerat/Navies-of-the-Persean-League/releases/download/v1.0.1/Navies-of-the-Persean-League-1.0.1-source.zip) contains the Java code, build script and tests. Use Python 3.10 or later, JDK 17 and the installed game API.

## Contributing

For bug reports, balance feedback and testing instructions, see the [contribution guide](CONTRIBUTING.md). Before your first pull request, read the [contributor agreement](CONTRIBUTOR-AGREEMENT.md) and follow the signing instructions in the [contributor list](CONTRIBUTORS.md).

## Credits and license

Copyright (C) 2026 mordzerat.

This unofficial mod interprets the League’s commands, dialogue and rearmament. Starsector and its setting belong to Fractal Softworks. Each optional pack belongs to its authors and is distributed separately.

Navies of the Persean League is distributed under the [GNU Affero General Public License, version 3](LICENSE). See [NOTICE.md](NOTICE.md) for the additional terms and permission to distribute the mod in combination with Starsector.
