![Auto Pickup](assets/banner.svg)

[![Latest release](https://img.shields.io/github/v/release/PeytonBlakeslee/AutoPickup?label=release)](https://github.com/PeytonBlakeslee/AutoPickup/releases/latest) ![Games: Borderlands 2 and The Pre-Sequel](https://img.shields.io/badge/games-BL2%20%7C%20TPS-orange) [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Collects nearby ammo, money, health and other consumables for you in Borderlands 2 and Borderlands: The Pre-Sequel.

**[Download](https://github.com/PeytonBlakeslee/AutoPickup/releases/latest)** · [Installation](#installation) · [User guide](mod/AutoPickup/README.md) · [Report a problem](https://github.com/PeytonBlakeslee/AutoPickup/issues)

## Features

- Collects ammo, money, health and other consumables within reach.
- Adjustable range, frequency and resource types.
- Can also collect equipment, filtered by type and rarity. This is off by default.
- An optional key to switch it on or off while you play.
- Leaves mission items, ECHO logs, priced items and vending machines alone, and never opens containers.

## Installation

You need the [Willow2 Mod Manager](https://bl-sdk.github.io/willow2-mod-db/) for your game.

1. Close the game.
2. If you have an older version, delete the `AutoPickup` folder and `AutoPickup.sdkmod` from `sdk_mods`, whichever you have. Your settings are stored separately and are kept.
3. Download **one** of these from the [Releases page](https://github.com/PeytonBlakeslee/AutoPickup/releases). Both contain the same mod:
   - **`AutoPickup.sdkmod`** (recommended): put the file in the game's `sdk_mods` folder. Do not unzip it.
   - **ZIP**, the folder version: extract it into `sdk_mods`, so that `sdk_mods/AutoPickup/__init__.py` exists.
4. Start the game and open the Mods menu. Enable Auto Pickup if it isn't already.

Do not install both: the game would only load the folder. Versions before 2.6.0 only come as a ZIP. GitHub's own "Source code" downloads can't be installed.

## Main settings

| Setting | Default | What it does |
| --- | --- | --- |
| Pickup Frequency (Hz) | 5 | How many times per second nearby loot is checked. |
| Pickup Radius (%) | 100 | Reach compared to the game's normal pickup distance, up to 500. |
| Ammo, money, health and consumables | On | Which resources to collect. |
| Weapons, shields and other gear | Off | Which equipment to collect. |
| Minimum Gear Rarity | Any | Skips gear below this rarity. |
| Toggle Auto Pickup | No key | Switches the mod on or off while you play. |

The [user guide](mod/AutoPickup/README.md) explains every setting and what to do when something goes wrong.

## Compatibility

Borderlands 2 and Borderlands: The Pre-Sequel on Windows, in single player. Co-op is untested, as host or as guest. Proton and Wine are untested.

## More

[User guide](mod/AutoPickup/README.md) · [Changelog](CHANGELOG.md) · [Report a problem](https://github.com/PeytonBlakeslee/AutoPickup/issues) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

This is an unofficial mod, not affiliated with Gearbox or 2K.

<details>
<summary>Other mods for Borderlands 2 and The Pre-Sequel</summary>

- [Controller Deadzone Control](https://github.com/PeytonBlakeslee/ControllerDeadzone)
- [Controller Manager](https://github.com/PeytonBlakeslee/ControllerManager)
- [Loot Recovery](https://github.com/PeytonBlakeslee/LootRecovery)
- [No Warp Tunnel](https://github.com/PeytonBlakeslee/NoWarpTunnel)
- [OmniMovement](https://github.com/PeytonBlakeslee/OmniMovement)

</details>