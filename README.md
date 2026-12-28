# 边缘视觉猫咪喂食器

**简体中文** · [English](README.en.md) · [项目详情](https://a279679426.github.io/smart-cat-feeder.html)

## K230 识别猫咪后，ESP32 怎么接收结果并记录传感器数据？

K230 在设备端识别猫咪，将类别发给 ESP32。控制端读取重量和温湿度，记录从识别到传感器反馈的完整过程。

```mermaid
flowchart LR
  A["K230 识别"] --> B["MQTT 类别消息"] --> C["ESP32"] --> D["称重反馈"]
```

## 快速开始

先用 Python 3 检查两个入口的语法。实际运行需要两块开发板、对应固件和匹配的 kmodel 文件。

```sh
python3 -m py_compile k230/main.py esp32/main.py
```

分别复制两端的 `device_config.example.py` 为 `device_config.py`。在隔离测试网络中核对 LABELS 与模型类别顺序，检查 `esp32/commands` 上的消息及称重反馈。

| 模块 | 接口 |
| --- | --- |
| HX711 | DOUT 36 · SCK 26 |
| DHT11 | GPIO 2 |
| 电机驱动 | GPIO 32 / 33 |
| MQTT | `esp32/commands` |

## 使用说明

两端源码均通过语法检查，未连接开发板。

调试时断开执行器，保持 `MOTOR_ENABLED = False`。明文 MQTT、称重校准与故障保护仍需独立验证，原型不适合无人值守。

## 相关文件

[k230/main.py](k230/main.py) · [esp32/main.py](esp32/main.py) · [training](training)
