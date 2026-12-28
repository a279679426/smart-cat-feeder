# 边缘视觉猫咪喂食器 / smart-cat-feeder

简体中文 · [English](README.en.md)

**用 K230 视觉识别搭配 ESP32、MQTT 和称重传感器探索自动喂食。**

Edge vision and IoT pet feeding prototype.

适合嵌入式和边缘 AI 实验，包含视觉端及控制端源码。

## 当前范围

交接包验证了源码解析，硬件和模型需另配。

---

<!-- catalog-intro-end -->
## Smart Cat Feeder · 边缘视觉喂食器

K230 识别猫咪并通过 MQTT 向 ESP32 发送类别，结合称重、温湿度采集与电机控制。

An edge vision prototype using K230, ESP32, MQTT, HX711 and DHT11 for pet feeding experiments.

## 从视频帧到称重读数

[K230 视觉端](k230/main.py) 读取本地 kmodel 并把类别名发送到 `esp32/commands`。 [ESP32 控制端](esp32/main.py) 订阅同一主题，处理消息冷却、称重及温湿度上报。

| 模块 | 代码使用的引脚或接口 |
|---|---|
| HX711 | DOUT 36，SCK 26 |
| DHT11 | GPIO 2 |
| 电机驱动 | GPIO 32 和 33 |
| Blynk | V8、V11 重量，V9 温度，V10 湿度 |

## 准备开发板

1. 两块板分别把同目录的 `device_config.example.py` 复制成 `device_config.py`，填写自己的隔离测试网络信息。ESP32 另需配置 Blynk。示例未包含凭据。
2. K230 需要支持 libs、ybUtils、nncase_runtime 的厂商固件。ESP32 需要 umqtt_simple、dhtx、music、blynklib、blynktimer 等板载模块。两份 main.py 分别部署，不能在桌面 Python 直接运行。
3. 另行准备有权使用的 kmodel。对照训练配置按类别索引填写 LABELS。示例使用四个占位标签，原训练名字与部署名字有冲突，不能据此推断个体身份。
4. 保持执行器断开和 `MOTOR_ENABLED = False`，检查识别、消息和传感器，再单独校准称重。历史训练曲线数据见 [training](training/)。

这是硬件原型，代码采用明文 MQTT，尚未验证授权、故障保护及长期运行，不能直接用于无人照护。
