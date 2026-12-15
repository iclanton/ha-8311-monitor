# Changelog

## 0.1.1

- Preserve active temperature warnings across restarts and integration reloads
  until fresh readings confirm recovery.
- Default CPU and optics warning controls to Celsius even when Home Assistant
  uses Fahrenheit, while preserving explicit per-entity unit preferences.
- Add the SFP+ module icon and one-click Home Assistant/HACS setup links.
- Add device and temperature-history screenshots and an overview of alternative
  8311 integrations.
- Validate distribution with HACS and Hassfest alongside Python checks.

Existing device configuration, entity IDs, and recorder settings are preserved.

## 0.1.0

- Initial REST-only integration with grouped device entities, Celsius
  temperatures, optional diagnostics, configurable warning limits, and opt-in
  persistent notifications.
