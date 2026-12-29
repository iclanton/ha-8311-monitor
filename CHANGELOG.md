# Changelog

## 0.1.1

- Preserve active temperature warnings across restarts and integration reloads
  until fresh readings are at or below the configured warning limit minus 3°C.
- Default CPU and optics warning controls to Celsius even when Home Assistant
  uses Fahrenheit, while preserving explicit per-entity unit preferences.
- Add the SFP+ module icon and one-click Home Assistant/Marketplace setup links.
- Add device and temperature-history screenshots and an overview of alternative
  8311 integrations.
- Validate Marketplace distribution and Hassfest alongside Python checks, using
  digest-pinned validator images with limited container access.

Existing device configuration, entity IDs, and recorder settings are preserved.

## 0.1.0

- Initial REST-only integration with grouped device entities, Celsius
  temperatures, optional diagnostics, configurable warning limits, and opt-in
  persistent notifications.
