# Changelog

## 2.6.1

Large piles get checked fairly even at high pickup frequencies. Co-op guests keep their dropped gear excluded when filters change. Importing old settings now tolerates interrupted writes.

## 2.6.0

Changes since 1.0.0.

A rewrite for Borderlands 2 and The Pre-Sequel. Your settings are kept.

### Install
- Available as a single `AutoPickup.sdkmod` file, or as a ZIP with the mod's folder. Use only one. **Delete the old `sdk_mods/AutoPickup` folder first**, or the game may keep loading the old version.

### New
- The Pre-Sequel is supported, including Moonstones, oxygen and Oz Kits.
- The quick toggle shows a message on screen.

### Fixed
- A fast travel that was refused or cancelled turned pickup off for the rest of the map.
- Standing on ammo you had no room for caused a failed pickup every second.
- Items in a container could take up to a second to be collected after opening it.
- Loot could be ignored for good when joining another game, and gear you dropped there was collected straight back.
- Minimum rarity now follows the game's own ranking.
- The same error could be logged many times per second.

### Changed
- Much less work while there is loot around, and none until some is due to be checked.
- Vending machine displays are left alone, like slot machines and NPCs already were.

### Removed
- Settings files from before the current mod manager are no longer converted.

## 1.0.0

See the [release notes](https://github.com/PeytonBlakeslee/AutoPickup/releases/tag/v1.0.0).
