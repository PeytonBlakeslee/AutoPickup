"""Finds pickups near the player and asks the game to collect them.

New pickups are indexed as the game creates them; nothing is searched for while playing. A few
times per second the index is walked, and each entry says when it is next worth looking at.
"""
from __future__ import annotations

import traceback
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from math import inf, sqrt
from time import monotonic
from typing import Any

from mods_base import Game, bind_all_hooks, get_pc, hook
from unrealsdk import logging
from unrealsdk.hooks import Type
from unrealsdk.unreal import WeakPointer

from . import loot

IS_TPS = Game.get_current() is Game.TPS

RETRY_SECONDS = 1.0  # After a refusal: full ammo, full backpack, not affordable...
SETTLE_SECONDS = 3.0  # Wait after arriving in, or starting to leave, a map.
MAX_SLEEP_SECONDS = 1.0  # Longest an out of range pickup goes unchecked.
CLOSING_SPEED = 5000.0  # Units/s. Generously faster than any player or vehicle.
MAX_VISITS = 64  # Pickups inspected in one frame; any more continue on the next.
MAX_FAILURES = 3  # Errors before giving up on one pickup.
MAX_CLIENT_REQUESTS = 8  # Per second, so that a joining player never floods the host.
CLIENT_THROW_SECONDS = 2.0  # How long after throwing gear a new pickup counts as that gear.

_NM_CLIENT = 3  # WorldInfo.ENetMode
_BLOCKED = -1.0  # From a visit: nothing can be collected right now, stop this pass.


@dataclass(slots=True)
class Settings:
    """A snapshot of the user's options."""

    interval: float
    reach_scale: float
    categories: frozenset[str]
    min_rarity: int
    own_drops: bool


@dataclass(slots=True)
class Candidate:
    """A pickup which may be worth collecting."""

    pickup: WeakPointer
    maybe_thrown: bool = False
    category: str | None = None  # None until first inspected.
    due: float = 0.0
    failures: int = 0


@dataclass(slots=True)
class Pass:
    """Everything which stays constant while walking the index once."""

    now: float
    controller: Any
    pawn: Any
    x: float
    y: float
    z: float
    reach: float
    # Only known once something might be collected, see Collector._can_collect
    allowed: bool | None = None
    inventory_manager: Any = None
    globals_definition: Any = None
    is_client: bool = False


class Collector:
    def __init__(self, read_settings: Callable[[], Settings]) -> None:
        self._read_settings = read_settings
        self._reported: set[tuple[str, str]] = set()
        self.reset()
        bind_all_hooks(self)
        self.hooks = [self.on_tick, self.on_pickup_created, self.on_throw, self.on_travel]

    def reset(self) -> None:
        """Forgets everything about the current world."""
        self._settings = self._read_settings()
        self._candidates: dict[int, Candidate] = {}
        self._remaining: deque[tuple[int, Candidate]] = deque()
        self._stale = True
        self._world: int | None = None
        self._next_pass = 0.0
        self._next_due = 0.0  # When the first candidate is worth looking at again
        self._distance = 0.0  # The game's own pickup distance
        self._ready_at = 0.0
        self._thrown_until = 0.0
        self._request_window = 0.0
        self._requests = 0

    def refresh(self) -> None:
        """Re-reads the options and re-indexes the world on the next pass."""
        # Option callbacks run before the new value is stored, so it can't be read right away
        self._stale = True
        self._next_pass = 0.0

    def _report(self, context: str, exc: Exception) -> None:
        """Logs each distinct problem once, rather than several times per second."""
        key = (context, type(exc).__name__)
        if key not in self._reported:
            self._reported.add(key)
            details = "".join(traceback.format_exception(exc))
            logging.error(f"[Auto Pickup] Error while {context}:\n{details}")

    # Runs for all loot, whether it was dropped, replicated from the host, or put in a container
    @hook("WillowGame.WillowPickup:InventoryAssociated", Type.POST)
    def on_pickup_created(self, pickup: Any, _args: Any, _ret: Any, _func: Any) -> None:
        self._candidates[pickup._get_address()] = Candidate(
            WeakPointer(pickup),
            maybe_thrown=monotonic() < self._thrown_until,
        )
        self._next_due = 0.0

    @hook("WillowGame.WillowPlayerController:ServerThrowInventory")
    def on_throw(self, controller: Any, _args: Any, _ret: Any, _func: Any) -> None:
        # The host marks thrown gear, but doesn't tell clients. They have to go by timing.
        if int(controller.WorldInfo.NetMode) == _NM_CLIENT:
            self._thrown_until = monotonic() + CLIENT_THROW_SECONDS

    @hook("WillowGame.WillowPlayerController:PreClientTravel")
    def on_travel(self, *_: Any) -> None:
        # Expires by itself, so a travel which never happens can't leave the mod stuck
        self._ready_at = monotonic() + SETTLE_SECONDS

    @hook("WillowGame.WillowPlayerController:PlayerTick")
    def on_tick(self, controller: Any, _args: Any, _ret: Any, _func: Any) -> None:
        # This runs every frame. Until the next pass is due it must stay this cheap.
        now = monotonic()
        if now < self._next_pass:
            return
        try:
            if controller != get_pc(possibly_loading=True):
                return
            self._next_pass = now + self._settings.interval
            self._run_pass(controller, now)
        except Exception as exc:  # noqa: BLE001 - must never reach the game's tick
            self._next_pass = now + RETRY_SECONDS
            self._report("looking for pickups", exc)

    def _run_pass(self, controller: Any, now: float) -> None:
        address = controller.WorldInfo._get_address()
        if address != self._world:
            if self._world is not None:
                self._ready_at = now + SETTLE_SECONDS
            self._world = address
            self._stale = True

        if now < self._ready_at or not (self._stale or self._candidates):
            return
        if not self._stale and now < self._next_due:
            return
        pawn = controller.GetInventoryPawn()
        if pawn is None:
            return

        location = pawn.Location
        this_pass = Pass(now, controller, pawn, location.X, location.Y, location.Z, 0.0)
        if self._stale:
            if not self._can_collect(this_pass):
                return
            self._rebuild(controller.GetWillowGlobals(), address)
        this_pass.reach = self._distance * self._settings.reach_scale
        self._walk(this_pass)

    def _can_collect(self, this_pass: Pass) -> bool:
        """Checks if the player can collect anything right now.

        These questions are slow, so they are only asked once something is within reach.
        """
        if this_pass.allowed is None:
            this_pass.allowed = False
            controller = this_pass.controller
            manager = this_pass.pawn.InvManager
            if manager is None:
                return False
            if controller.IsLoadingMoviePlaying() or not controller.HasClientLoadedCurrentWorld():
                return False
            if IS_TPS and controller.bUsingGrinder:
                return False
            definition = controller.GetWillowGlobals().GetGlobalsDefinition()
            self._distance = definition.PlayerInteractionDistance
            this_pass.inventory_manager = manager
            this_pass.globals_definition = definition
            this_pass.is_client = int(controller.WorldInfo.NetMode) == _NM_CLIENT
            this_pass.allowed = True
        return this_pass.allowed

    def _rebuild(self, willow_globals: Any, world: int) -> None:
        """Re-indexes from the game's own list of live pickups."""
        self._settings = self._read_settings()
        previous = self._candidates
        self._remaining.clear()
        self._candidates = {}
        for pickup in willow_globals.PickupList:
            if pickup is None or pickup.bDeleteMe or pickup.WorldInfo._get_address() != world:
                continue
            address = pickup._get_address()
            old = previous.get(address)
            self._candidates[address] = Candidate(
                WeakPointer(pickup),
                maybe_thrown=old is not None and old.maybe_thrown and old.pickup() == pickup,
            )
        self._stale = False

    def _walk(self, this_pass: Pass) -> None:
        # Resume the same snapshot next frame, even if earlier items are already due again.
        if not self._remaining:
            self._remaining.extend(self._candidates.items())
            self._next_due = inf
        visits = 0
        while self._remaining:
            address, candidate = self._remaining.popleft()
            if self._candidates.get(address) is not candidate:
                continue
            if candidate.due > this_pass.now:
                self._next_due = min(self._next_due, candidate.due)
                continue
            try:
                delay = self._visit(this_pass, address, candidate)
            except Exception as exc:  # noqa: BLE001 - one bad pickup must not stop the others
                self._report("checking a pickup", exc)
                candidate.failures += 1
                delay = RETRY_SECONDS if candidate.failures < MAX_FAILURES else None

            if delay == _BLOCKED:
                self._remaining.clear()
                self._next_due = 0.0
                return
            if delay is not None:
                candidate.due = this_pass.now + max(delay, self._settings.interval)
                self._next_due = min(self._next_due, candidate.due)
            elif self._candidates.get(address) is candidate:
                del self._candidates[address]
            visits += 1
            if visits >= MAX_VISITS and self._remaining:
                self._next_pass = this_pass.now
                self._next_due = 0.0
                return

    def _visit(self, this_pass: Pass, address: int, candidate: Candidate) -> float | None:
        """Collects a pickup if possible. Returns when to look again, or None to forget it."""
        pickup = candidate.pickup()
        if pickup is None or pickup.bDeleteMe:
            return None

        category = candidate.category
        if category is None:
            if not self._can_collect(this_pass):
                return _BLOCKED
            definition = pickup.GetPickupableInventoryDefinition()
            if definition is None:
                return RETRY_SECONDS  # Still replicating
            category = loot.classify(definition)
            if not self._is_wanted(this_pass, pickup, category):
                # A settings rebuild may make this gear eligible. Preserve the client's
                # throw evidence until then, without polling filtered gear every pass.
                return inf if candidate.maybe_thrown and category in loot.GEAR else None
            candidate.category = category

        location = pickup.Location
        dx = location.X - this_pass.x
        dy = location.Y - this_pass.y
        dz = location.Z - this_pass.z
        excess = sqrt(dx * dx + dy * dy + dz * dz) - this_pass.reach
        if excess > 0:
            return min(excess / CLOSING_SPEED, MAX_SLEEP_SECONDS)
        if not self._can_collect(this_pass):
            return _BLOCKED

        if category in loot.GEAR and not self._settings.own_drops:
            if candidate.maybe_thrown or loot.thrown_by_player(pickup):
                # Keep it indexed: when it was thrown can't be worked out again after a refresh
                return RETRY_SECONDS
        if not pickup.Pickupable_IsEnabled():
            return 0.0  # Most likely in a container which is still closed
        if pickup.bCostsToPickUp or loot.held_by_scripted_actor(pickup, this_pass.is_client):
            return RETRY_SECONDS
        # The same question the game asks itself before a pickup, covering backpack space, full
        # ammo and health, and usage restrictions. Asking first means pickups never visibly fail.
        if not this_pass.inventory_manager.HandlePickupQuery(pickup):
            return RETRY_SECONDS

        if this_pass.is_client:
            return self._request_from_host(this_pass, address, candidate, pickup)

        try:
            this_pass.controller.PickupPickupable(pickup, False)
        except Exception as exc:  # noqa: BLE001
            # It may have been granted before failing, never risk asking twice
            self._report("collecting a pickup", exc)
            return None
        pickup = candidate.pickup()
        return None if pickup is None or pickup.bDeleteMe else RETRY_SECONDS

    def _request_from_host(
        self,
        this_pass: Pass,
        address: int,
        candidate: Candidate,
        pickup: Any,
    ) -> float:
        if this_pass.now - self._request_window >= 1.0:
            self._request_window = this_pass.now
            self._requests = 0
        if self._requests >= MAX_CLIENT_REQUESTS:
            return self._request_window + 1.0 - this_pass.now
        self._requests += 1
        # Go to the back of the queue, so unanswered requests can't starve other pickups
        self._candidates.pop(address, None)
        self._candidates[address] = candidate
        this_pass.controller.ServerPickupSpecific(pickup)
        return RETRY_SECONDS

    def _is_wanted(self, this_pass: Pass, pickup: Any, category: str | None) -> bool:
        if category not in self._settings.categories:
            return False
        if pickup.bIsMissionItem or pickup.bIsMissionDirector:
            return False
        if category not in loot.GEAR or self._settings.min_rarity <= 0:
            return True
        level = pickup.InventoryRarityLevel
        # Levels aren't strictly in order of rarity, so let the game rank them. Only fall back to
        # the raw level for those it has no ranking for.
        rarity = int(this_pass.globals_definition.GetRarityForLevel(level)) or level
        return rarity >= self._settings.min_rarity
