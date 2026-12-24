"""What a pickup is, and whether it is safe to take. No state, no SDK imports."""
from __future__ import annotations

from typing import Any

AMMO = "ammo"
CURRENCY = "currency"
TORGUE = "torgue"
SERAPH = "seraph"
CONSUMABLE = "consumable"
WEAPON = "weapon"
SHIELD = "shield"
GRENADE_MOD = "grenade mod"
CLASS_MOD = "class mod"
RELIC = "relic"

GEAR = frozenset({WEAPON, SHIELD, GRENADE_MOD, CLASS_MOD, RELIC})

_GEAR_CLASSES = {
    "WeaponTypeDefinition": WEAPON,
    "TurretWeaponTypeDefinition": WEAPON,
    "VehicleWeaponTypeDefinition": WEAPON,
    "BuzzaxeWeaponTypeDefinition": WEAPON,
    "ShieldDefinition": SHIELD,
    "GrenadeModDefinition": GRENADE_MOD,
    "ClassModDefinition": CLASS_MOD,
    "CrossDLCClassModDefinition": CLASS_MOD,
    "ArtifactDefinition": RELIC,
}

# ECHO logs play dialogue when collected, so they are always left to the player.
_ECHO_MARKERS = ("echorecorder", "echo_recorder", "echolog", "echo_log", "audio_log", "audiolog")

# Values of GlobalsDefinition.EItemRarity.
RARITIES = {"Any": 0, "Green+": 2, "Blue+": 3, "Purple+": 4, "Legendary+": 5}

# WillowInventory.ItemLocation, set by WillowPlayerController.ServerThrowInventory.
_THROWN_BY_PLAYER = 5

_MACHINE_MARKERS = ("slotmach", "slot_mach", "slot-mach", "vendingmachine")


def classify(definition: Any) -> str | None:
    """Return the category of an inventory definition, or None if it is never collected."""
    class_name = str(definition.Class.Name)
    if class_name == "MissionItemDefinition":
        return None
    path = definition._path_name().lower()
    if any(marker in path for marker in _ECHO_MARKERS):
        return None
    if path.startswith("gd_ammodrops."):
        return AMMO
    if path.startswith("gd_currency.a_item."):
        return CURRENCY
    if "pickup_torguetoken" in path:
        return TORGUE
    if "pickup_seraphcrystal" in path:
        return SERAPH
    if class_name in _GEAR_CLASSES:
        return _GEAR_CLASSES[class_name]
    # Oxygen is not flagged as automatic in every TPS definition.
    if path.startswith("gd_buffdrinks.a_item.buffdrink_oxygeninstant"):
        return CONSUMABLE
    return CONSUMABLE if definition.bAutomaticallyPickup else None


def thrown_by_player(pickup: Any) -> bool:
    """Whether a player threw this gear out of their backpack. Only known to the host."""
    inventory = pickup.GetPickupableInventory()
    return inventory is not None and int(inventory.ItemLocation) == _THROWN_BY_PLAYER


def held_by_scripted_actor(pickup: Any, is_client: bool) -> bool:
    """Whether an NPC, slot machine or vending machine is still presenting this pickup."""
    base = pickup.Base
    if is_client:
        # The attached flag is not replicated, so a client can only go by the base.
        holders = (base,)
    elif pickup.bIsPickupAttachedToSomething:
        holders = (base, pickup.Owner, None if base is None else base.Owner)
    else:
        return False
    for actor in holders:
        if actor is None:
            continue
        kind = str(actor.Class.Name).lower()
        if kind.endswith("pawn"):
            return True
        name = kind + " " + actor._path_name().lower()
        if any(marker in name for marker in _MACHINE_MARKERS):
            return True
    return False
