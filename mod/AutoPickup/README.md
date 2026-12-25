# Auto Pickup 2.6.1

Collects nearby ammo, money, health and other consumables for you in Borderlands 2 and Borderlands: The Pre-Sequel.

## Install

You need the [Willow2 Mod Manager](https://bl-sdk.github.io/willow2-mod-db/) for your game.

1. Close the game.
2. If you have an older version, delete the `AutoPickup` folder and `AutoPickup.sdkmod` from `sdk_mods`, whichever you have. Your settings are stored separately and are kept.
3. Download **one** of these from the [Releases page](https://github.com/PeytonBlakeslee/AutoPickup/releases). Both contain the same mod:
   - **`AutoPickup.sdkmod`** (recommended): put the file in the game's `sdk_mods` folder. Do not unzip it.
   - **ZIP**, the folder version: extract it into `sdk_mods`, so that `sdk_mods/AutoPickup/__init__.py` exists.
4. Start the game and open the Mods menu. Enable Auto Pickup if it isn't already.

Do not install both: the game would only load the folder. Versions before 2.6.0 only come as a ZIP. GitHub's own "Source code" downloads can't be installed.

To uninstall, close the game and delete `AutoPickup.sdkmod` or the `AutoPickup` folder from `sdk_mods`.

Containers aren't opened for you. Mission items, ECHO logs, items with a price, and items still held by an NPC, slot machine or vending machine are left alone. Anything you have no room for stays on the ground, and is collected once you do.

## Settings

Changes apply immediately, including to loot already on the ground.

| Setting | Default | What it does |
| --- | --- | --- |
| Pickup Frequency (Hz) | 5 | How many times per second nearby loot is checked. |
| Pickup Radius (%) | 100 | Reach compared to the game's normal pickup distance. |
| Minimum Gear Rarity | Any | Skips gear below this rarity. |
| Weapons, Shields, Grenade Mods, Class Mods, Relics / Oz Kits | Off | Which equipment to collect. |
| Pick Up Self-Dropped Gear | Off | Also collects gear thrown out of a backpack. |
| Ammo, money, DLC currencies, health and consumables | On | Which resources to collect. |
| Toggle Auto Pickup | No key | Switches the mod on or off until you close the game. |
| Reset to Defaults | | Resets everything except the key. |

The **Enabled** option in the Mods menu is what's remembered for the next launch; the toggle key doesn't change it.

## Good to know

- Pickup pauses while the Grinder is open in The Pre-Sequel.
- As a co-op guest, the game doesn't say which gear you threw yourself. Gear that appears within two seconds of you throwing something is treated as yours.

## If something goes wrong

- **Something isn't collected:** check its type, the minimum rarity and whether you have room for it.
- **The mod isn't in the menu:** make sure `sdk_mods` contains either `AutoPickup.sdkmod` or `AutoPickup/__init__.py`, and only one of them.
- **Anything else:** [Report it](https://github.com/PeytonBlakeslee/AutoPickup/issues) with the game, what you did, whether you were alone or in co-op, and the matching lines from `Binaries/Win32/Plugins/unrealsdk.log`. Remove personal names and paths first.

## Compatibility

Borderlands 2 and Borderlands: The Pre-Sequel on Windows, in single player. Co-op is untested, as host or as guest. Proton and Wine are untested.
