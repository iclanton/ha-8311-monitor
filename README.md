<img src="custom_components/monitor_8311/brand/icon.svg" alt="8311 Monitor icon" width="96" align="right">

# 8311 Monitor

A read-only Home Assistant custom integration for ONTs running
[8311 community firmware](https://github.com/djGrrr/8311-was-110-firmware-builder),
including the WAS-110. All entities belong to one device, configurable from the UI.
No SSH, credentials, MQTT broker, or separate add-on is required.

## Choosing an 8311 integration

Several community projects support 8311 firmware, with different connection
methods and feature sets:

| Integration | Connection | Focus |
| --- | --- | --- |
| **8311 Monitor** (this project) | Read-only HTTP(S), without credentials; firmware 2.8.2+ | Temperatures, configurable heat warnings, PON connectivity, and optional optical diagnostics. |
| [8311 ONU Monitor](https://github.com/pentafive/8311-ha-bridge) | SSH; native HA integration or a separate MQTT bridge | Broader ONU diagnostics, including traffic, error counters, system load, and uptime. |
| [8311 ONT](https://github.com/wolfson292/ha-8311) | Authenticated LuCI web interface | Detailed optical/link/error/traffic monitoring and an ONT restart control. |
| [8311 XGS-PON ONU SSH Exporter](https://github.com/baudneo/8311_onu_integration) | SSH with key-based authentication | Optical and system diagnostics, SSH key management, and remote reboot controls. |

Choose **8311 Monitor** if you want temperature-focused monitoring without
granting shell access or storing ONT credentials. The other projects may be a
better fit if you need additional counters or device-management controls. Each
project documents its own installation and firmware requirements; Marketplace
catalog availability varies. These are independent projects, not dependencies.

## Requirements

- 8311 firmware **2.8.2 or newer**.
- Home Assistant 2026.10.4 or newer with network access to the ONT's management
  address. The Marketplace is built in starting with Home Assistant 2026.11;
  use the manual installation steps below on 2026.10.
- A trusted management network. The firmware metrics endpoint is unauthenticated;
  do not expose it to the internet.

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace (recommended)

[![Open 8311 Monitor in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=iclanton&repository=ha-8311-monitor&category=integration)

[Marketplace](https://www.home-assistant.io/integrations/marketplace/) is
included with Home Assistant 2026.11 and later. You must be an administrator to
install community content.

1. Open the badge above and choose your Home Assistant instance, or go to
   **Settings > Marketplace > Add from link** and enter
   `https://github.com/iclanton/ha-8311-monitor`.
2. Select **Add**. If Marketplace asks for a content type, select **Integration**.
   When the repository is not in the default catalog, Marketplace asks you to
   connect GitHub before it adds the custom repository.
3. Open the repository in Marketplace and select **Install**. Review the version
   and community-content warning, then confirm the installation.

Marketplace loads this config-flow integration immediately on a first install,
so a restart is normally not required. Updates appear under **Settings >
Updates**; use the repair Marketplace creates when an integration update needs a
restart.

If you already installed the integration through HACS before Home Assistant
2026.11, do not remove and reinstall it. Marketplace automatically migrates the
installed repository, update entities, and custom repository during the first
start after the upgrade.

### Manual installation

Copy [custom_components/monitor_8311](custom_components/monitor_8311) into your
Home Assistant `config/custom_components/` directory, then restart Home
Assistant before adding the integration.
<!-- ha-marketplace:exclude-end -->

## Configuration

After a Marketplace install, the setup page opens automatically. If you close
it, or if you installed manually and restarted Home Assistant, use this button
to start setup:

[![Add 8311 Monitor to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=monitor_8311)

Alternatively, go to **Settings > Devices & services > Add integration** and
select **8311 Monitor**.
Enter the ONT address, such as `https://192.168.11.1`. TLS verification is enabled
by default; explicitly disable it for a trusted local device with a self-signed
certificate. The integration does not install firmware, change PON provisioning,
control cooling, or reboot the ONT.

Assign the device to an area from its device page. If its network address changes,
use **Reconfigure** to update the connection without recreating the device.

## Device entities

Enabled by default:

- CPU 1, CPU 2, and optics temperatures, rounded to 0.1°C.
- PON link connectivity.
- CPU and optics high-temperature problem indicators.
- Editable CPU and optics warning-temperature settings.

Disabled by default to avoid unnecessary history: module voltage, RX/TX optical
power, TX bias current, and PON state. Enable these on the device page if needed.

<img src="docs/screenshots/device.png" alt="Home Assistant device sensors showing CPU and optics temperatures, warning status, PON connectivity, and configurable warning limits in Celsius" width="440">

## Temperature warnings

**Configure** changes polling, limits, and optional Home Assistant persistent
notifications. Limits can also be edited using the device's number entities.
Warning controls default to Celsius, independently of your system's temperature
units. You can change an individual control's unit in its entity settings.

| Setting                  | Default                                                |
| ------------------------ | ------------------------------------------------------ |
| Poll interval            | 600 seconds (10 minutes), configurable from 30 to 3600 |
| CPU warning, either CPU  | 65°C                                                   |
| Optics warning           | 55°C                                                   |
| Clear warning            | At or below the configured limit minus 3°C              |
| Persistent notifications | Off; opt in per device                                 |

These are conservative monitoring defaults, **not manufacturer-certified
maximums or hardware temperature caps**. A temperature reaching its limit raises
a warning. It clears only when a fresh reading is at or below **the configured
warning limit minus 3°C**, not after a 3°C drop from the peak temperature.
For example, a 65°C CPU warning limit clears at 62°C or lower, and both CPUs
must meet that recovery limit. A persistent notification is generated
once per warning episode and dismissed on recovery or when notifications are
disabled. A connection failure makes monitoring entities unavailable and does
not falsely clear a pending heat warning. Number settings remain editable offline.
Limits and active warnings persist across restarts. The same threshold-relative
recovery limit applies after a restart.

Notifications use Home Assistant's configured language. They are local persistent
notifications, not phone push messages. The integration does not change fan speed
or shut down the ONT. Detection can take an entire polling interval; monitoring
cannot replace hardware thermal protection.

## History and migration

View temperature trends in Home Assistant's **History** panel. Temperature
history and long-term statistics are supported. The default 10-minute polling
interval and 0.1-degree resolution help limit history growth.

![CPU and optics temperature history in Celsius](docs/screenshots/temperature-history.png)

The integration **does not change your history retention settings**. Warning
indicators, settings, and enabled diagnostics can also be recorded. To keep
diagnostics live without storing their history, merge their actual entity IDs
into your existing `recorder.exclude.entities` list:

```yaml
recorder:
  exclude:
    entities:
      - sensor.my_ont_module_voltage
      - sensor.my_ont_rx_optical_power
      - sensor.my_ont_tx_optical_power
      - sensor.my_ont_tx_bias_current
      - sensor.my_ont_pon_state
```

Do not replace an existing recorder configuration wholesale. Increasing the chart
window does not increase polling or stored measurements.

When replacing YAML REST sensors:

1. Back up your YAML and existing entity IDs, names, area assignments, and options.
2. Remove only the old endpoint's REST configuration and restart Home Assistant.
3. Remove the now-unloaded old registry entries after recording their IDs.
4. Configure this integration, then rename the replacement entities to their old
   entity IDs. Reapply Celsius options and area assignments where needed.
5. Preserve existing recorder exclusions. Retaining entity IDs keeps recorded
   history and automations associated with those IDs.

## License

Copyright (c) 2026 Ian Clanton-Thuon. Licensed under the [MIT License](LICENSE).
