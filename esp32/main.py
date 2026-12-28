from device_config import WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER, BLYNK_TOKEN, BLYNK_SERVER, MOTOR_ENABLED
if not all((WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER, BLYNK_TOKEN, BLYNK_SERVER)):
    raise ValueError("Complete device_config.py before running")
# 导入库
import time
import machine
from machine import Pin
from umqtt_simple import MQTTClient
import network
import ubinascii
import dhtx
import music
import blynklib
blynk = blynklib.Blynk(BLYNK_TOKEN, server=BLYNK_SERVER, port=8080)

@blynk.handle_event("connect")
def connect_handler():
    print('Blynk connected')

@blynk.handle_event("disconnect")
def connect_handler():
    print('Blynk disconnected')
import time
import blynktimer
blynk_timer = blynktimer.Timer(no_timers_err=False)
        
#连接手机blynk

# 获取设备唯一ID
DEVICE_ID = ubinascii.hexlify(machine.unique_id()).decode()


# 配置参数
PORT = 1883
TOPIC_SUB = "esp32/commands"  # 订阅的主题
TOPIC_PUB = "sensor/data"     # 发布的主题
# 初始化电机引脚为管脚26并设置为数字输出模式
pin32 = machine.Pin(32, machine.Pin.OUT)
# 初始化电机引脚为管脚26并设置为数字输出模式
pin33 = machine.Pin(33, machine.Pin.OUT, value=0)
# 温度门槛
temp_threshold=0
#HX711传感=========================================================================
class Hx711:
    """
    HX711数字称重传感器库
    基于厂家提供的C++代码转换
    """
    
    def __init__(self, IO_DOUT, IO_SCK):
        """
        初始化HX711
        :param IO_DOUT: 数据输出引脚号 (对应C++的DOUT)
        :param IO_SCK: 时钟引脚号 (对应C++的SCK)
        """
        self.DOUT = IO_DOUT
        self.SCK = IO_SCK
        
        # 设置引脚模式
        self.sck = Pin(IO_SCK, Pin.OUT)
        self.dout = Pin(IO_DOUT, Pin.IN)
        
        # 默认参数
        self.scale = 1.0
        self.offset = 0
        
        # 初始化SCK为低电平
        self.sck.value(0)
    
    def setScale(self, IO_scale):
        """
        设置比例系数
        :param IO_scale: 比例系数
        """
        self.scale = IO_scale
    
    def setOffset(self, IO_offset):
        """
        设置偏移量
        :param IO_offset: 偏移量
        """
        self.offset = IO_offset
    
    def getValue(self):
        """
        读取单次原始值
        :return: 24位原始数据
        """
        # 确保SCK为低电平
        self.sck.value(0)
        
        # 等待DOUT变低（数据准备好）
        Count = 0
        while self.dout.value() == 1:
            pass
        
        # 读取24位数据
        for i in range(24):
            self.sck.value(1)
            Count = Count << 1
            self.sck.value(0)
            if self.dout.value() == 1:
                Count += 1
        
        # 第25个脉冲，设置增益为128
        self.sck.value(1)
        Count = Count ^ 0x800000
        self.sck.value(0)
        
        return Count
    
    def getAverageValue(self, IO_times):
        """
        获取平均值
        :param IO_times: 读取次数
        :return: 平均原始值
        """
        sum_val = 0
        for i in range(IO_times):
            sum_val += self.getValue()
        
        return sum_val // IO_times
    
    def getWeight(self, IO_times):
        """
        获取重量
        :param IO_times: 读取次数
        :return: 重量值
        """
        temp = self.getAverageValue(IO_times) - self.offset
        return float(temp) / self.scale
        
def test_hx711():
    # HX711 DOUT=36, SCK=26
    hx = Hx711(IO_DOUT=36, IO_SCK=26)
    
    # 设置参数
    hx.setScale(430)  # 设置比例系数
    
    # 等待传感器稳定
    # print("初始化传感器...")
    # time.sleep(1)
    
    # 获取零点偏移
    print("正在去皮...")
    offset = hx.getAverageValue(10)
    hx.setOffset(offset)
    print("去皮完成！偏移值:", offset)
    
    # 连续读取重量
    print("开始测量...")
    try:
        while True:
            weight = hx.getWeight(3)
            print("重量: {:.2f} 克".format(weight))
            time.sleep(0.5)
            
    except KeyboardInterrupt:
        print("\n程序结束")

#HX711传感=========================================================================

last_msg = ""  # 存储最后一次执行操作的主题
last_execution_time = 0  # 存储最后一次执行操作的时间戳
message_history = {}
MIN_INTERVAL=100
def mqtt_callback(topic, msg):
    global message_history
    current_topic = topic.decode()
    current_msg = msg.decode()
    if not MOTOR_ENABLED:
        print('Dry run: motor disabled')
        return
    current_time = time.time()
    
    print(f"\n===== 收到MQTT消息 [主题: {current_topic}] =====")
    print(f"消息内容: {current_msg}")
    
    # 检查该消息是否在冷却期内
    if current_msg in message_history:
        last_exec_time = message_history[current_msg]
        time_since_last = current_time - last_exec_time
        print(f"上次执行时间: {last_exec_time} | 已过时间: {time_since_last:.1f}s")
        
        if time_since_last < MIN_INTERVAL:
            remaining = MIN_INTERVAL - time_since_last
            print(f"⚠️ 跳过执行：消息 '{current_msg}' 在{MIN_INTERVAL}秒冷却期内 ({remaining:.1f}s 剩余)")
            return
    
    # 执行操作（重量测量和电机控制）
    print("✅ 开始执行操作...")
    start_time = time.time()
    try:
        # HX711 DOUT=36, SCK=26
        hx = Hx711(IO_DOUT=36, IO_SCK=26)
        
        # 设置参数
        hx.setScale(430)  # 设置比例系数
        
        # 等待传感器稳定
        print("初始化传感器...")
        time.sleep(1)
        # 获取零点偏移
        print("正在去皮...")
        offset = hx.getAverageValue(10)
        hx.setOffset(offset)
        print("去皮完成！偏移值:", offset)
        weight_orgin = hx.getWeight(3)
        
        # 获取零点偏移
        print("正在去皮...")
        offset = hx.getAverageValue(10)
        hx.setOffset(offset)
        print("去皮完成！偏移值:", offset)
        
        # 控制电机
        print("启动电机...")
        pin32.value(0)  # 确保方向正确
        pin33.value(1)  # 启用电机
        
        # 根据温度决定运行时间
        run_time = 1 if temp_threshold else 2
        print(f"电机将运行 {run_time} 秒")
        time.sleep(run_time)
        
        # 停止电机
        pin33.value(0)
        print("电机已停止")
        
        # 读取重量
        weight = hx.getWeight(3)
        print("本次出粮重量: {:.2f} 克".format(weight))
        blynk.virtual_write(8, weight)
        print("猫盘中剩余粮食重量: {:.2f} 克".format(weight_orgin+weight))
        blynk.virtual_write(11, weight_orgin+weight)
    except Exception as e:
        print(f"❌ 操作出错: {str(e)}")
    finally:
        # 确保电机停止
        pin33.value(0)
    
    # 更新该消息的执行时间
    message_history[current_msg] = time.time()
    print(f"消息 '{current_msg}' 执行记录已更新")
    
    # 可选：清理过期记录（避免内存无限增长）
    cleanup_threshold = current_time - (MIN_INTERVAL * 2)  # 保留两倍冷却期的记录
    expired_msgs = [msg for msg, t in message_history.items() if t < cleanup_threshold]
    for msg in expired_msgs:
        del message_history[msg]
    if expired_msgs:
        print(f"清理 {len(expired_msgs)} 条过期记录")

    # 更新全局变量
        last_msg = current_msg
        last_execution_time = current_time  # 记录执行完成的时间


# 1. 连接Wi-Fi
def connect_wifi():
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    while(True):
        if not wifi.isconnected():
            print(f"正在连接WiFi: {WIFI_SSID}")
            wifi.connect(WIFI_SSID, WIFI_PASSWORD)
            
            # 等待连接，最多10秒
            for i in range(20):
                if wifi.isconnected():
                    break
                print(".", end="")
                time.sleep(0.5)
            
            if wifi.isconnected():
                print("\nWiFi连接成功!")
                print("IP地址:", wifi.ifconfig()[0])
                return True
            else:
                print("\nWiFi连接失败!")
                continue
        else:
            print("已连接WiFi")
            print("IP地址:", wifi.ifconfig()[0])
            break
            return True

# 2. 连接MQTT服务器
def connect_mqtt():
    client = None
    try:
        # 使用设备唯一ID作为客户端ID
        client_id = f"ESP32_{DEVICE_ID}"
        print(f"客户端ID: {client_id}")
        
        client = MQTTClient(client_id, MQTT_BROKER, port=PORT)

        client.connect()
        print(f"已连接MQTT服务器: {MQTT_BROKER}")
        client.set_callback(mqtt_callback)
        # 订阅主题
        client.subscribe(TOPIC_SUB)
        print(f"已订阅主题: {TOPIC_SUB}")
        return client
    except Exception as e:
        print("MQTT连接失败:", e)
        if client:
            try:
                client.disconnect()
            except:
                pass
        return None




# 主程序
def main():
    # 连接WiFi
    if not connect_wifi():
        print("无法连接WiFi，程序终止")
        return
    
    # 连接MQTT
    client = connect_mqtt()
    if not client:
        print("无法连接MQTT，程序终止")
        return
    
    print("\n进入主循环...")
    print("等待接收消息...")
    
    while True:
        try:
            # 检查MQTT消息（关键！）
            client.check_msg()
            blynk.run()
            blynk_timer.run()
            # 温度
            temp = dhtx.DHT11(machine.Pin(2)).temperature()
            time.sleep_ms(300)
            # 湿度
            humi = dhtx.DHT11(machine.Pin(2)).humidity()
            if temp>=30:
                print(('温度：' + (str(temp) + '­°C'+"太热了，影响食欲")))
                midi = music.MIDI(5)
                midi.play(midi.POWER_UP)
                time.sleep(1)
                temp_threshold=1
            else:
                temp_threshold=0
            print(('温度：' + (str(temp) + '­°C')))
            print(('湿度：' + (str(humi) + '­%RH')))
            print(f"\n发布数据到主题 {TOPIC_PUB}: {temp}°C")
            client.publish(TOPIC_PUB, ("温度:" + str(temp)).encode('utf-8'))
            print(f"\n发布数据到主题 {TOPIC_PUB}: {humi}%RH")
            client.publish(TOPIC_PUB,("湿度:" + str(humi)).encode('utf-8'))
            blynk.virtual_write(10, humi)
            blynk.virtual_write(9, temp)
            time.sleep_ms(3000)
            
            # 短暂等待
            time.sleep_ms(100)
            
        except KeyboardInterrupt:
            print("程序终止")
            break
        except Exception as e:
            print("运行出错:", e)
            print("尝试重新连接...")
            time.sleep(5)
            client = connect_mqtt()
            if not client:
                print("重连失败，等待后重试...")
                time.sleep(10)

# 启动程序
if __name__ == "__main__":
    main()
