# Edge Vision Cat Feeder

[简体中文](README.md) · **English** · [Project details](https://a279679426.github.io/en/smart-cat-feeder.html)

## How can I pass a K230 cat classification to an ESP32 and log sensor readings?

A K230 classifies cats locally and sends the label to an ESP32. The controller reads weight, temperature and humidity so you can trace a detection through to sensor feedback.

```mermaid
flowchart LR
  A["K230 detection"] --> B["MQTT label"] --> C["ESP32"] --> D["Weight reading"]
```

## Quick start

Use Python 3 to check both entry points for syntax. Running them requires both boards, compatible firmware and a matching kmodel file.

```sh
python3 -m py_compile k230/main.py esp32/main.py
```

On each board copy `device_config.example.py` to `device_config.py`. Match LABELS to the model class order, then check messages on `esp32/commands` and weight readings on an isolated test network.

| Module | Wiring |
| --- | --- |
| HX711 | DOUT 36 · SCK 26 |
| DHT11 | GPIO 2 |
| Motor driver | GPIO 32 / 33 |
| MQTT | `esp32/commands` |

## Usage notes

Checked both entry points for syntax without connecting the boards.

Keep the actuator disconnected and `MOTOR_ENABLED = False` while testing. Plaintext MQTT, calibration and fault handling require separate evaluation. Do not rely on this prototype for unattended care.

## Files and resources

[k230/main.py](k230/main.py) · [esp32/main.py](esp32/main.py) · [training](training)
