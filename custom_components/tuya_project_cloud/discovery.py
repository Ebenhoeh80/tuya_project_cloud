"""Additive discovery helper for entities that appear after startup."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback


class DynamicEntityAdder:
    """Add newly discovered entities without touching existing unique IDs."""

    def __init__(self, async_add_entities: AddEntitiesCallback) -> None:
        """Initialize with the platform's entity adder."""
        self._async_add_entities = async_add_entities
        self._known: set[str] = set()

    def add(self, entities: Iterable[Entity]) -> None:
        """Add only entities whose unique ID has not been added yet."""
        new: list[Entity] = []
        for entity in entities:
            unique_id = entity.unique_id
            if not unique_id or unique_id in self._known:
                continue
            self._known.add(unique_id)
            new.append(entity)
        if new:
            self._async_add_entities(new)

    def register(self, entry: Any, collector: Callable[[], list[Entity]]) -> None:
        """Collect new entities whenever the coordinator refresh finishes."""
        coordinator = entry.runtime_data

        @callback
        def _async_add_new_entities() -> None:
            self.add(collector())

        entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))
