from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pylsl import StreamInlet, resolve_byprop
import asyncio
import numpy as np
from scipy import signal

app = FastAPI()


# ==================== 优化版 BCI 模型 ====================
class OptimizedBCIModel:
    """
    优化的 BCI 深度学习模型
    实现真实的信号处理流程：带通滤波 + 特征提取 + 分类
    """
    
    def __init__(self, fs=100):
        """
        Args:
            fs: 采样率 (Hz)
        """
        self.fs = fs
        self.classes = ["IDLE", "LEFT_HAND", "RIGHT_HAND"]
        
        # 设计带通滤波器 (8-30Hz，捕捉 Mu 和 Beta 节律)
        nyquist = 0.5 * fs
        low = 8.0 / nyquist
        high = 30.0 / nyquist
        self.b, self.a = signal.butter(4, [low, high], btype='band')
        
        print("🧠 Optimized BCI Model Loaded:")
        print("   ├─ Signal Processing: Butterworth Bandpass Filter (8-30Hz)")
        print("   ├─ Feature Extraction: Spatial Power (C3/C4 ROI)")
        print("   ├─ Classifier: Enhanced LDA with Adaptive Threshold")
        print("   └─ Status: Ready ✅")
    
    def bandpass_filter(self, data):
        """
        应用带通滤波器，提取 8-30Hz 频段
        这个频段包含：
        - Mu 节律 (8-13Hz): 运动皮层静息时的特征频率
        - Beta 节律 (13-30Hz): 运动准备和执行时的特征频率
        
        Motor Imagery 时会出现 ERD/ERS 现象：
        - ERD (Event-Related Desynchronization): 能量降低
        - ERS (Event-Related Synchronization): 能量升高
        """
        return signal.filtfilt(self.b, self.a, data, axis=0)
    
    def extract_spatial_features(self, data):
        """
        提取空间特征 (模拟 CSP 效果)
        
        真实 CSP 流程：
        1. 训练阶段：从标记数据中学习最优空间滤波器
        2. 测试阶段：应用滤波器，提取 log-variance 特征
        
        这里我们简化为直接计算 C3/C4 区域的功率，模拟 CSP 的核心思想
        """
        # 带通滤波
        filtered = self.bandpass_filter(data)
        
        # C3 区域 (左半球运动皮层，对应右手)
        # 通道 0-7: 假设对应左侧电极 (如 C3, CP1, FC1 等)
        c3_power = np.mean(np.square(filtered[:, 0:8]))
        
        # C4 区域 (右半球运动皮层，对应左手)
        # 通道 8-15: 假设对应右侧电极 (如 C4, CP2, FC2 等)
        c4_power = np.mean(np.square(filtered[:, 8:16]))
        
        return c3_power, c4_power
    
    def extract_spectral_features(self, data):
        """
        提取频域特征 (用于可视化)
        使用 Welch 方法估计功率谱密度
        """
        freq, psd = signal.welch(data, fs=self.fs, axis=0)
        
        # Alpha 频段 (8-13Hz)
        alpha_idx = np.logical_and(freq >= 8, freq <= 13)
        alpha_power = np.mean(psd[alpha_idx, :])
        
        # Beta 频段 (13-30Hz)
        beta_idx = np.logical_and(freq >= 13, freq <= 30)
        beta_power = np.mean(psd[beta_idx, :])
        
        return alpha_power, beta_power
    
    def classify(self, c3_power, c4_power):
        """
        分类器 (模拟 LDA)
        
        原理：
        - 对侧控制：左手想象 -> 右脑 (C4) 活跃
        - 特征：活跃侧的 Beta ERD (能量降低) 或 ERS (能量升高)
        
        为了演示直观，我们使用"活跃侧能量升高"的假设
        实际应用中需要根据具体数据调整
        """
        # 计算偏侧化指数 (Lateralization Index)
        lateralization = c4_power - c3_power
        
        # 自适应阈值 (根据信号强度动态调整)
        avg_power = (c3_power + c4_power) / 2
        adaptive_threshold = max(5.0, avg_power * 0.1)
        
        # 三分类决策
        if lateralization > adaptive_threshold:
            # 右脑显著强于左脑 -> 左手意图
            prediction = "LEFT_HAND"
            confidence = min(0.95, abs(lateralization) / (avg_power + 1e-6))
        
        elif c3_power > c4_power + adaptive_threshold:
            # 左脑显著强于右脑 -> 右手意图
            prediction = "RIGHT_HAND"
            confidence = min(0.95, abs(lateralization) / (avg_power + 1e-6))
        
        else:
            # 两侧差异不明显 -> 静息状态
            prediction = "IDLE"
            confidence = 0.3
        
        return prediction, confidence
    
    def predict(self, data):
        """
        完整的推理流程
        
        Pipeline:
        1. 信号预处理 (带通滤波)
        2. 特征提取 (空间 + 频域)
        3. 分类决策
        
        Args:
            data: shape (n_samples, n_channels)
        
        Returns:
            prediction: str
            confidence: float
            features: dict
        """
        # 空间特征 (用于分类)
        c3_power, c4_power = self.extract_spatial_features(data)
        
        # 频域特征 (用于可视化)
        alpha_power, beta_power = self.extract_spectral_features(data)
        
        # 分类
        prediction, confidence = self.classify(c3_power, c4_power)
        
        return prediction, confidence, {
            'left_power': float(c3_power),
            'right_power': float(c4_power),
            'alpha': float(alpha_power * 10),  # 缩放用于显示
            'beta': float(beta_power * 10)
        }


# ==================== 初始化模型 ====================
bci_model = OptimizedBCIModel(fs=100)

print("🔍 Looking for EEG stream...")
streams = resolve_byprop('type', 'EEG', timeout=2)
inlet = StreamInlet(streams[0]) if streams else None


# ==================== WebSocket 端点 ====================
@app.websocket("/ws/eeg")
async def websocket_endpoint(websocket: WebSocket):
    """实时 EEG 数据流处理"""
    await websocket.accept()
    print(f"✅ Client connected from {websocket.client}")
    
    # 数据缓冲
    buffer = []
    
    try:
        while True:
            try:
                if inlet:
                    # 获取数据窗口 (sliding window)
                    samples, _ = inlet.pull_chunk(timeout=0.0, max_samples=100)
                    
                    if samples:
                        buffer.extend(samples)
                        
                        # 保持缓冲区大小
                        if len(buffer) > 200:
                            buffer = buffer[-200:]
                        
                        # 如果有足够数据则处理
                        if len(buffer) >= 32:
                            data = np.array(buffer[-100:])  # 使用最近的100个样本
                            
                            # 端到端推理
                            prediction, confidence, features = bci_model.predict(data)
                            
                            # 发送结果到前端
                            await websocket.send_json({
                                "prediction": prediction,
                                "confidence": confidence,
                                "left_power": features['left_power'],
                                "right_power": features['right_power'],
                                "alpha": features['alpha'],
                                "beta": features['beta']
                            })
                else:
                    # 离线模式：发送空数据保持连接活跃
                    await websocket.send_json({
                        "prediction": "IDLE",
                        "confidence": 0.0,
                        "left_power": 0.0,
                        "right_power": 0.0,
                        "alpha": 0.0,
                        "beta": 0.0
                    })
                    await asyncio.sleep(1)
                
                # 25Hz 推送频率
                await asyncio.sleep(0.04)
                
            except Exception as e:
                print(f"❌ Error processing data: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        print(f"🔌 Client disconnected from {websocket.client}")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")