"""Automatically collects nearby loot in Borderlands 2 and The Pre-Sequel."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from time import monotonic
from typing import Any

from mods_base import (
    SETTINGS_DIR,
    BoolOption,
    ButtonOption,
    EInputEvent,
    Game,
    GroupedOption,
    KeybindOption,
    KeybindType,
    Mod,
    SliderOption,
    SpinnerOption,
    build_mod,
)
from unrealsdk import logging

from . import loot
from .collector import IS_TPS, Collector, Settings

try:
    from ui_utils import show_hud_message
except ImportError:
    show_hud_message = None

__version__ = "2.6.1"
__author__ = "Peyton"

SETTINGS_FILE = SETTINGS_DIR / "AutoPickup.json"
LEGACY_SETTINGS_FILE = SETTINGS_DIR / "5AutoPickup.json"
DEBOUNCE_SECONDS = 0.35


def _refresh(*_: Any) -> None:
    collector.refresh()


def _toggle(
    identifier: str,
    description: str,
    default: bool,
    name: str | None = None,
    **kwargs: Any,
) -> BoolOption:
    return BoolOption(
        identifier,
        default,
        display_name=name or identifier,
        description=description,
        on_change_while_enabled=_refresh,
        **kwargs,
    )


# The identifiers are the keys in existing users' settings files, they must never change
frequency = SliderOption(
    "Frequency (Hz)",
    5,
    1,
    20,
    1,
    display_name="Pickup Frequency (Hz)",
    description="How many times per second nearby loot is checked. Default: 5.",
    on_change_while_enabled=_refresh,
)
radius = SliderOption(
    "Pickup Radius (%)",
    100,
    100,
    500,
    25,
    description="Reach compared to the game's normal pickup distance. Default: 100%.",
    on_change_while_enabled=_refresh,
)
min_rarity = SpinnerOption(
    "Minimum Gear Rarity",
    "Any",
    list(loot.RARITIES),
    description=(
        "Only collect gear of at least this rarity. Applies to every equipment type which is"
        " turned on below."
    ),
    on_change_while_enabled=_refresh,
)
own_drops = _toggle(
    "Pick Up Self-Dropped Gear",
    "Also collect gear thrown out of a backpack. Leave this off to be able to drop items while"
    " equipment pickup is on.",
    False,
)

relic_name = "Oz Kits" if IS_TPS else "Relics"
gear_options = {
    loot.WEAPON: _toggle("Weapons", "Collect weapons.", False),
    loot.SHIELD: _toggle("Shields", "Collect shields.", False),
    loot.GRENADE_MOD: _toggle("Grenade Mods", "Collect grenade mods.", False),
    loot.CLASS_MOD: _toggle("Class Mods", "Collect class mods.", False),
    loot.RELIC: _toggle("Relics", f"Collect {relic_name}.", False, relic_name),
}
resource_options = {
    loot.AMMO: _toggle("Ammo", "Collect ammo you have room for.", True),
    loot.CURRENCY: _toggle(
        "Money / Eridium",
        f"Collect money and {'Moonstones' if IS_TPS else 'Eridium'}.",
        True,
        "Money & Moonstones" if IS_TPS else "Money & Eridium",
    ),
    loot.TORGUE: _toggle(
        "Torgue Tokens",
        "Collect Torgue Tokens.",
        True,
        is_hidden=IS_TPS,
    ),
    loot.SERAPH: _toggle(
        "Seraph Crystals",
        "Collect Seraph Crystals.",
        True,
        is_hidden=IS_TPS,
    ),
    loot.CONSUMABLE: _toggle(
        "Health / Other Consumables",
        "Collect health and other consumables when you need them.",
        True,
        "Health & Oxygen" if IS_TPS else "Health & Consumables",
    ),
}
category_options = resource_options | gear_options


def read_settings() -> Settings:
    return Settings(
        interval=1 / max(1, frequency.value),
        reach_scale=radius.value / 100,
        categories=frozenset(
            category
            for category, option in category_options.items()
            if option.value and not option.is_hidden
        ),
        min_rarity=loot.RARITIES[min_rarity.value],
        own_drops=own_drops.value,
    )


collector = Collector(read_settings)


class AutoPickupMod(Mod):
    # While the quick toggle has the mod in a different state to the one the user chose in the mod
    # menu, holds the latter, which is the one that should be saved for the next launch.
    saved_state = None

    def iter_display_options(self):
        yield GroupedOption("Pickup Behavior", [reset_button, frequency, radius])
        yield GroupedOption("Equipment", [min_rarity, *gear_options.values(), own_drops])
        yield GroupedOption("Consumables & Currency", list(resource_options.values()))
        yield KeybindOption.from_keybind(toggle_bind)

    def enable(self) -> None:
        self.saved_state = None
        super().enable()

    def disable(self, dont_update_setting: bool = False) -> None:
        if not dont_update_setting:
            self.saved_state = None
        super().disable(dont_update_setting)
        toggle_bind.enable()  # Otherwise it could only ever turn the mod off

    def save_settings(self) -> None:
        current = self.is_enabled
        if self.saved_state is not None:
            self.is_enabled = self.saved_state
        try:
            super().save_settings()
        finally:
            self.is_enabled = current

    def quick_toggle(self) -> None:
        """Switches the mod on or off until the game is closed."""
        saved = self.is_enabled if self.saved_state is None else self.saved_state
        self.saved_state = saved
        if self.is_enabled:
            self.disable(dont_update_setting=True)
        else:
            super().enable()  # Skip our own version, which would make this permanent


def _debounced(callback):
    """Ignores repeats in quick succession, menu buttons and controllers can double fire."""
    last = float("-inf")

    def wrapper(*_: Any) -> None:
        nonlocal last
        now = monotonic()
        if now - last >= DEBOUNCE_SECONDS:
            last = now
            callback()

    return wrapper


@_debounced
def quick_toggle() -> None:
    mod.quick_toggle()
    _redraw_menu()
    if show_hud_message is not None:
        try:
            show_hud_message("Auto Pickup", "On" if mod.is_enabled else "Off", 1.5)
        except Exception as exc:  # noqa: BLE001 - purely cosmetic, there may not be a HUD
            logging.dev_warning(f"[Auto Pickup] Couldn't show the toggle message: {exc}")


@_debounced
def reset_to_defaults() -> None:
    for option in all_options:
        option.value = option.default_value
    mod.save_settings()
    _redraw_menu()


def _redraw_menu() -> None:
    """Shows changes made outside of the mod menu, if it's currently open on this mod."""
    try:
        from willow2_mod_menu import options_menu

        if not (stack := options_menu.data_provider_stack):
            return
        if getattr(stack[-1], "mod", None) is not mod:
            return
        for option in stack[-1].options:
            if option.identifier == "Enabled" and option.value != mod.is_enabled:
                # Changing this calls enable/disable, which would do nothing except drop saved_state
                saved = mod.saved_state
                option.value = mod.is_enabled
                mod.saved_state = saved
        if (menu_list := options_menu.latest_list()) is not None:
            menu_list.Refresh()
    except Exception as exc:  # noqa: BLE001 - relies on internals of whichever menu is installed
        logging.dev_warning(f"[Auto Pickup] Couldn't redraw the mod menu: {exc}")


reset_button = ButtonOption(
    "Reset to Defaults",
    description="Restore every Auto Pickup option to its default. Keeps your key binding.",
    on_press=reset_to_defaults,
)
toggle_bind = KeybindType(
    "Toggle Auto Pickup",
    None,
    quick_toggle,
    description="Turn Auto Pickup on or off until you close the game.",
    event_filter=EInputEvent.IE_Pressed,
)
all_options = [frequency, radius, *resource_options.values(), min_rarity, *gear_options.values(), own_drops]


def migrate_legacy_settings() -> None:
    if SETTINGS_FILE.exists() or not LEGACY_SETTINGS_FILE.is_file():
        return
    try:
        raw = LEGACY_SETTINGS_FILE.read_bytes()
        if not isinstance(json.loads(raw), dict):
            raise ValueError("not a settings file")
        # Renaming publishes only a complete file and, on Windows, never replaces an existing one
        with tempfile.TemporaryDirectory(dir=SETTINGS_DIR) as folder:
            staged = Path(folder) / SETTINGS_FILE.name
            staged.write_bytes(raw)
            staged.rename(SETTINGS_FILE)
    except (FileNotFoundError, FileExistsError):
        pass
    except (OSError, ValueError) as exc:
        logging.warning(f"[Auto Pickup] Couldn't import old settings: {exc}")


migrate_legacy_settings()
mod = build_mod(
    cls=AutoPickupMod,
    name="Auto Pickup",
    description=(
        "Automatically collects nearby ammo, money, health and other consumables, and optionally"
        " equipment. Doesn't open containers or touch mission items."
    ),
    supported_games=Game.BL2 | Game.TPS,
    settings_file=SETTINGS_FILE,
    options=[reset_button, *all_options],
    keybinds=[toggle_bind],
    commands=[],
    hooks=collector.hooks,
    on_enable=collector.reset,
    on_disable=collector.reset,
)
toggle_bind.enable()
