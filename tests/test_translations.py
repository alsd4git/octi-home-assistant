"""Exercise translated UI text through Home Assistant without contacting Octi."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.octi.const import (
    DOMAIN,
    MODULE_APPS,
    MODULE_CLIPBOARD,
    MODULE_CONNECTIVITY,
    MODULE_META,
    MODULE_POWER,
    MODULE_WIFI,
)
from custom_components.octi.coordinator import OctiCoordinator

INTEGRATION_ROOT = Path(__file__).parents[1] / "custom_components" / DOMAIN

# Include every currently exposed field so a missing entity translation fails
# when Home Assistant sets up the actual sensor and button platforms.
SNAPSHOT = {
    "devices": [
        {
            "id": "device-1",
            "label": "Demo phone",
            "platform": "android",
            "version": "1.0",
            "lastSeen": "2026-11-30T12:00:00Z",
            "addedAt": "2026-11-01T12:00:00Z",
            "capabilities": ["power", "wifi"],
        }
    ],
    "modules": {
        "device-1": {
            MODULE_POWER: {
                "status": "CHARGING",
                "battery": {"level": 50, "scale": 100, "health": 2, "temp": 25},
                "chargeIO": {
                    "currentNow": 1_500_000,
                    "currentAvg": 1_000_000,
                    "fullAt": "2026-11-30T13:00:00Z",
                    "emptyAt": "2026-12-01T13:00:00Z",
                    "fullSince": "2026-11-29T13:00:00Z",
                },
            },
            MODULE_WIFI: {"currentWifi": {"ssid": "Demo network"}},
            MODULE_CONNECTIVITY: {"connectionType": "WIFI"},
            MODULE_META: {
                "deviceLabel": "Demo phone",
                "deviceType": "PHONE",
                "octiVersionName": "1.0",
                "octiGitSha": "demo",
                "deviceBootedAt": "2026-11-30T10:00:00Z",
                "androidVersionName": "16",
                "androidApiLevel": 36,
                "androidSecurityPatch": "2026-11-01",
                "osType": "Android",
                "osVersionName": "16",
            },
            MODULE_CLIPBOARD: {"type": "EMPTY"},
            MODULE_APPS: {"installedPackages": ["example.app"]},
        }
    },
}


def _read_strings(filename: str) -> dict:
    return json.loads((INTEGRATION_ROOT / filename).read_text(encoding="utf-8"))


def _leaf_paths(value: dict, prefix: tuple[str, ...] = ()) -> set[tuple[str, ...]]:
    paths = set()
    for key, child in value.items():
        path = (*prefix, key)
        if isinstance(child, dict):
            paths.update(_leaf_paths(child, path))
        else:
            assert isinstance(child, str) and child.strip(), path
            paths.add(path)
    return paths


def test_translation_files_have_complete_matching_keys() -> None:
    source = _read_strings("strings.json")
    english = _read_strings("translations/en.json")
    italian = _read_strings("translations/it.json")

    assert english == source
    assert _leaf_paths(italian) == _leaf_paths(source)


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["en", "it", "fr"])
async def test_config_translation_loader_and_english_fallback(
    hass, enable_custom_integrations, language
) -> None:
    translations = await async_get_translations(hass, language, "config", {DOMAIN})
    expected_language = "it" if language == "it" else "en"
    expected = _read_strings(f"translations/{expected_language}.json")["config"]

    for path in _leaf_paths(expected):
        value = expected
        for key in path:
            value = value[key]
        assert translations[f"component.octi.config.{'.'.join(path)}"] == value

    assert "already_configured" in expected["abort"]
    assert "reauth_successful" in expected["abort"]


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["en", "it", "fr"])
async def test_translated_entity_names_preserve_registry_and_protocol_values(
    hass, enable_custom_integrations, language
) -> None:
    hass.config.language = language
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    # These represent entities created before translations were introduced.
    battery_unique_id = f"device-1_{MODULE_POWER}_battery_percent"
    battery = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        battery_unique_id,
        suggested_object_id="existing_phone_battery",
        config_entry=entry,
        original_name="Battery",
    )
    status_unique_id = f"device-1_{MODULE_POWER}_status"
    status = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        status_unique_id,
        suggested_object_id="existing_phone_power",
        config_entry=entry,
        original_name="Power status",
    )
    registry.async_update_entity(status.entity_id, name="My power label")

    with (
        patch("custom_components.octi.OctiApiClient.from_config_entry", return_value=AsyncMock()),
        patch.object(OctiCoordinator, "_async_update_data", return_value=SNAPSHOT),
        patch.object(OctiCoordinator, "async_start", new_callable=AsyncMock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        expected_language = "it" if language == "it" else "en"
        expected = _read_strings(f"translations/{expected_language}.json")["entity"]
        entities = er.async_entries_for_config_entry(registry, entry.entry_id)
        assert len(entities) == 30
        for registered in entities:
            assert registered.translation_key is not None
            assert (
                registered.original_name
                == expected[registered.domain][registered.translation_key]["name"]
            )

        assert (
            registry.async_get_entity_id("sensor", DOMAIN, battery_unique_id) == battery.entity_id
        )
        assert registry.async_get_entity_id("sensor", DOMAIN, status_unique_id) == status.entity_id
        assert registry.async_get(status.entity_id).name == "My power label"
        assert hass.states.get(status.entity_id).state == "CHARGING"
        assert hass.states.get(battery.entity_id).state == "50"
        assert hass.states.get(battery.entity_id).attributes["friendly_name"] == (
            "Demo phone Batteria" if language == "it" else "Demo phone Battery"
        )

        for unique_id in ("device-1_clipboard", "device-1_apps"):
            entity_id = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
            assert registry.async_get(entity_id).disabled_by is er.RegistryEntryDisabler.INTEGRATION
            assert hass.states.get(entity_id) is None

        # Reloading also keeps the old IDs and user-supplied display name.
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert (
            registry.async_get_entity_id("sensor", DOMAIN, battery_unique_id) == battery.entity_id
        )
        assert registry.async_get_entity_id("sensor", DOMAIN, status_unique_id) == status.entity_id
        assert registry.async_get(status.entity_id).name == "My power label"
        assert len(er.async_entries_for_config_entry(registry, entry.entry_id)) == 30
        assert await hass.config_entries.async_unload(entry.entry_id)
