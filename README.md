# Overhead Flights

A native dashboard card for [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite) that shows the aircraft above you. It reads the FlightRadar24 integration in Home Assistant.

![The card with several flights, one flight and none](docs/images/light.png)

<details>
<summary>Dark theme</summary>

![The card in dark theme](docs/images/dark.png)

</details>

*The flights in these pictures are made up.*

## What it shows

- **Radar:** each aircraft at its real direction and distance from your home, pointing the way it flies. North is up. The number at the bottom is the distance to the edge.
- **List:** flight number, airline, route, altitude, speed and heading, nearest first. The card lists as many flights as fit its size: three at the default size. A single flight fills the card and adds the aircraft model.
- **Private aircraft:** shown as "Private aircraft" when FlightRadar24 hides who they are.
- **Nothing overhead, or no data:** the card says so.

The card is drawn by Kiosk Satellite itself, without a web page. The plugin has no code of its own.

## Requirements

- Kiosk Satellite 2026.12.28 or later, connected to Home Assistant.
- The [FlightRadar24 integration](https://github.com/AlexandrErohin/home-assistant-flightradar24) in Home Assistant. See [Set up the flight sensor](#set-up-the-flight-sensor).

## Installation

### Community Plugins (Recommended)

Overhead Flights is listed in [Community Plugins](https://kiosksatellite.com/plugins/). Use the button below to open it in your Kiosk Satellite and install it.

[![Install in Kiosk Satellite](https://kiosksatellite.com/img/badges/plugin-add.svg)](https://kiosksatellite.com/redirect/plugin/?repository=shubham1172/kiosk-satellite-overhead-flights)

Or search for `Overhead Flights` in **Settings > Plugin Manager > Browse plugins** in Kiosk Satellite.

### Manual

1. Open **Settings > Plugin Manager** in Kiosk Satellite and turn on **Enable Plugins**.
2. Choose **Add plugin**, paste `https://github.com/shubham1172/kiosk-satellite-overhead-flights` and choose **Preview**.
3. Review the plugin, choose **Trust and install**, then turn it on.

### From a ZIP

1. Download `overhead-flights-<version>.zip` from the [latest release](https://github.com/shubham1172/kiosk-satellite-overhead-flights/releases/latest), or [build it](#build-and-test).
2. In Kiosk Satellite, open **Settings > Plugin Manager** and turn on **Enable Plugins**. You can do this on the kiosk or in Remote Admin.
3. Choose **Developer Tools > Install from ZIP** and pick the ZIP.
4. Turn on **Overhead Flights** in the plugin list.

## Set up the flight sensor

The card reads a sensor that the FlightRadar24 integration creates. You don't need to create it yourself.

1. Install the [FlightRadar24 integration](https://github.com/AlexandrErohin/home-assistant-flightradar24#-installation) in Home Assistant.
2. Open **Settings > Devices & services**, choose **Add integration** and pick **Flightradar24**.
3. Check the location and set the radius. **The radius is in meters and starts at 1000 (1 km), which is usually too small to catch any flights.** Try 25000 for 25 km.
4. In **Developer Tools > States**, find `sensor.flightradar24_current_in_area`. Its state is the number of aircraft, and it has a `flights` attribute. It can stay at 0 for a few minutes after setup.

The card uses this sensor by default. If yours has a different name, pick it under **FlightRadar24 sensor** in the card's settings.

To change the radius later, or to limit the altitude, open the integration in **Devices & services** and choose **Configure**.

## Add the card

Edit a native dashboard, choose **Add card** and pick **Overhead Flights**. To add it as code:

```json
{
  "type": "plugin:overhead-flights/overhead",
  "entity": "sensor.flightradar24_current_in_area",
  "grid_options": {"columns": 12, "rows": 4}
}
```

## Settings

| Setting | Key | Default | What it does |
| --- | --- | --- | --- |
| FlightRadar24 sensor | `entity` | `sensor.flightradar24_current_in_area` | The integration's **Current in area** sensor. See [Set up the flight sensor](#set-up-the-flight-sensor) |
| Title | `title` | Above you | The heading |
| Most flights to list | `max_flights` | 6 | 1 to 12. The card shows fewer when they do not fit |
| Nearest first | `nearest_first` | On | Off keeps FlightRadar24's order |
| Units | `units` | `aviation` | `aviation`: feet, knots, kilometers. `metric`: meters, km/h, kilometers. `imperial`: feet, mph, miles |
| Radar | `radar` | On | Off leaves more room for the list. Narrow or short cards hide the radar by themselves |
| Radar center | `center` | `zone.home` | The zone, person or device the radar is drawn around. Use the same place as the integration |
| Radar range | `range` | 0 | The distance to the edge, in the units above. 0 fits it to the aircraft. Aircraft farther away sit faded near the edge |
| Radar sweep | `motion` | On | The turning beam. Turn it off on a slow tablet: the card then redraws only when something changes |
| Accent | `accent` | Blue | The color of the radar and the aircraft |

## Good to know

- If the card always says "Nothing overhead right now", the integration's radius is probably too small. See [Set up the flight sensor](#set-up-the-flight-sensor).
- An aircraft without a position is listed but is not on the radar. One without a heading is a dot.
- "Went quiet" counts from the sensor's last change, so it starts again when Home Assistant restarts.
- The card's text is in English.
- Long airline names are cut to an estimated width, so a skin with a very wide font can cut them early or late.

## Where data goes

The plugin sends nothing anywhere. Kiosk Satellite reads the flights and the radar center from your Home Assistant. The FlightRadar24 integration gets the flights from Flightradar24 on its own.

## Build and test

You need Python 3, JDK 17 or later and the Android SDK with a platform and build-tools. Set `JAVA_HOME` and `ANDROID_HOME`.

```sh
python3 -m unittest discover -s tests   # Needs only Python
python3 tools/build.py                  # Writes the ZIP to dist/
```

The card is one template, [`assets/cards/overhead.json`](assets/cards/overhead.json). The tests work out its values and layout for the made-up flights in [`tests/scenarios.json`](tests/scenarios.json). They do not draw it, so check visual changes in Kiosk Satellite.

To publish, create a GitHub release with a tag such as `v0.0.1`. The Release workflow builds the plugin and attaches its files.

## License

[MIT](LICENSE). The files in `sdk/` and `tools/` and the Release workflow come from the [Kiosk Satellite plugin SDK](https://github.com/jxlarrea/kiosk-satellite-plugins) and are under [Apache-2.0](sdk/LICENSE). The workflow is changed to run this plugin's tests.

This plugin is not affiliated with Flightradar24, Home Assistant or Kiosk Satellite.
