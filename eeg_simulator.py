import time
import numpy as np
import random
from pylsl import StreamInfo, StreamOutlet

# 定义流：16通道，100Hz
info = StreamInfo('NeuroStream-Sim', 'EEG', 16, 100, 'float32', 'myuid123')
outlet = StreamOutlet(info)

print("🚀 BCI Simulator: Generating Alpha/Beta + Motor Imagery waves...")

# 状态机：0=Idle, 1=Left Hand (Right Brain Active), 2=Right Hand (Left Brain Active)
state = 0
last_switch = time.time()
start_time = time.time()

while True:
    now = time.time()
    elapsed = now - start_time
    
    # 1. 每 5 秒切换一次意图状态
    if now - last_switch > 5:
        state = random.choice([0, 1, 2])
        last_switch = now
        states = ["IDLE (Relax)", "LEFT HAND (Right Brain)", "RIGHT HAND (Left Brain)"]
        print(f"👉 State Switch: {states[state]}")

    # 2. 生成基础数据 (16个通道)
    # 使用正弦波模拟 Alpha (10Hz) 和 Beta (20Hz) 的基础波动
    base_alpha = 10 * np.sin(2 * np.pi * 10 * elapsed) + 20 # 基础 Alpha
    base_beta = 5 * np.sin(2 * np.pi * 20 * elapsed) + 15  # 基础 Beta
    
    # 加入随机噪声，让波形看起来真实
    noise = np.random.normal(0, 2, 16)
    data = np.zeros(16) + noise

    # 3. 根据状态注入能量
    # 假设 ch0-7 是左脑，ch8-15 是右脑
    
    left_brain_boost = 0
    right_brain_boost = 0
    
    if state == 0: # Idle: Alpha 波占主导
        data += base_alpha 
    
    elif state == 1: # Left Hand -> 右脑活跃 (Beta 升高)
        right_brain_boost = 30 + 10 * np.sin(10 * elapsed) # 剧烈波动
        data += base_beta # 整体 Beta 底噪
    
    elif state == 2: # Right Hand -> 左脑活跃 (Beta 升高)
        left_brain_boost = 30 + 10 * np.sin(10 * elapsed)
        data += base_beta

    # 应用左右脑能量差异
    data[0:8] += left_brain_boost   # 左脑通道
    data[8:16] += right_brain_boost # 右脑通道

    outlet.push_sample(data.tolist())
    time.sleep(0.01) # 100Hz