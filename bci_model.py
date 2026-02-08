"""
BCI 深度学习模型模块
支持 CSP+LDA 和 CNN 两种方法
"""

import numpy as np
from scipy import signal
from scipy.linalg import eigh


# ==================== 信号预处理 ====================
class SignalPreprocessor:
    """EEG信号预处理器"""
    
    def __init__(self, fs=100, lowcut=8, highcut=30):
        """
        Args:
            fs: 采样率 (Hz)
            lowcut: 带通滤波器下限 (Hz)
            highcut: 带通滤波器上限 (Hz)
        """
        self.fs = fs
        self.lowcut = lowcut
        self.highcut = highcut
        
        # 设计 Butterworth 带通滤波器
        nyquist = 0.5 * fs
        low = lowcut / nyquist
        high = highcut / nyquist
        self.b, self.a = signal.butter(4, [low, high], btype='band')
    
    def bandpass_filter(self, data):
        """
        应用带通滤波器 (8-30Hz，包含 Alpha 和 Beta 节律)
        
        Args:
            data: shape (n_samples, n_channels)
        Returns:
            filtered_data: shape (n_samples, n_channels)
        """
        return signal.filtfilt(self.b, self.a, data, axis=0)
    
    def extract_power_spectral_density(self, data, band='beta'):
        """
        提取指定频段的功率谱密度 (PSD)
        
        Args:
            data: shape (n_samples, n_channels)
            band: 'alpha' (8-13Hz) 或 'beta' (13-30Hz)
        Returns:
            psd_values: shape (n_channels,)
        """
        freq, psd = signal.welch(data, fs=self.fs, axis=0)
        
        if band == 'alpha':
            band_idx = np.logical_and(freq >= 8, freq <= 13)
        elif band == 'beta':
            band_idx = np.logical_and(freq >= 13, freq <= 30)
        else:
            band_idx = np.ones(len(freq), dtype=bool)
        
        # 计算指定频段的平均功率
        psd_band = np.mean(psd[band_idx, :], axis=0)
        return psd_band


# ==================== CSP 特征提取 ====================
class CSPFeatureExtractor:
    """
    Common Spatial Patterns (CSP) 特征提取器
    用于 Motor Imagery BCI
    """
    
    def __init__(self, n_components=4):
        """
        Args:
            n_components: 保留的 CSP 成分数量
        """
        self.n_components = n_components
        self.filters = None  # CSP 空间滤波器
        self.preprocessor = SignalPreprocessor()
    
    def fit(self, X_class1, X_class2):
        """
        训练 CSP 滤波器
        
        Args:
            X_class1: shape (n_trials, n_samples, n_channels) - 类别1的训练数据
            X_class2: shape (n_trials, n_samples, n_channels) - 类别2的训练数据
        """
        # 计算协方差矩阵
        cov1 = np.mean([np.cov(trial.T) for trial in X_class1], axis=0)
        cov2 = np.mean([np.cov(trial.T) for trial in X_class2], axis=0)
        
        # 广义特征值分解
        eigenvalues, eigenvectors = eigh(cov1, cov1 + cov2)
        
        # 选择最大和最小的特征值对应的特征向量
        idx = np.argsort(eigenvalues)[::-1]
        self.filters = eigenvectors[:, idx[:self.n_components]]
        
        print(f"✅ CSP filters trained with {self.n_components} components")
    
    def transform(self, X):
        """
        应用 CSP 变换提取特征
        
        Args:
            X: shape (n_samples, n_channels)
        Returns:
            features: shape (n_components,) - Log-variance features
        """
        if self.filters is None:
            raise ValueError("CSP filters not trained! Call fit() first.")
        
        # 带通滤波
        X_filtered = self.preprocessor.bandpass_filter(X)
        
        # 应用 CSP 滤波器
        X_csp = X_filtered @ self.filters  # shape: (n_samples, n_components)
        
        # 计算对数方差作为特征 (常用于 Motor Imagery)
        features = np.log(np.var(X_csp, axis=0))
        
        return features


# ==================== LDA 分类器 ====================
class LDAClassifier:
    """
    Linear Discriminant Analysis (LDA) 分类器
    """
    
    def __init__(self):
        self.w = None  # 权重向量
        self.b = None  # 偏置
        self.classes = ["IDLE", "LEFT_HAND", "RIGHT_HAND"]
    
    def fit(self, X, y):
        """
        训练 LDA 分类器
        
        Args:
            X: shape (n_samples, n_features)
            y: shape (n_samples,) - 类别标签 (0, 1, 2)
        """
        # 简化版二分类 LDA (LEFT vs RIGHT)
        # 在真实场景中应该用多分类或层次分类
        
        class_means = []
        for label in [1, 2]:  # LEFT_HAND=1, RIGHT_HAND=2
            mask = (y == label)
            class_means.append(np.mean(X[mask], axis=0))
        
        # 计算类间协方差
        overall_mean = np.mean(X, axis=0)
        Sw = np.zeros((X.shape[1], X.shape[1]))
        for label in [1, 2]:
            mask = (y == label)
            Sw += np.cov(X[mask].T) * np.sum(mask)
        
        # Fisher判别
        self.w = np.linalg.inv(Sw) @ (class_means[1] - class_means[0])
        self.b = -self.w @ overall_mean
        
        print("✅ LDA classifier trained")
    
    def predict(self, features, threshold=5.0):
        """
        预测类别
        
        Args:
            features: shape (n_features,)
            threshold: 决策阈值
        Returns:
            prediction: str - "IDLE", "LEFT_HAND", "RIGHT_HAND"
            confidence: float - 置信度 [0, 1]
        """
        if self.w is None:
            # 未训练时使用简单的基于能量差的规则
            c3_power, c4_power = features[0], features[1]
            diff = c4_power - c3_power
            
            if diff > threshold:
                return "LEFT_HAND", min(0.99, abs(diff) / 50.0 + 0.5)
            elif c3_power > c4_power + threshold:
                return "RIGHT_HAND", min(0.99, abs(c3_power - c4_power) / 50.0 + 0.5)
            else:
                return "IDLE", 0.3
        
        # 使用训练好的 LDA
        score = features @ self.w + self.b
        
        if abs(score) < threshold:
            return "IDLE", 0.3
        elif score > 0:
            return "LEFT_HAND", min(0.99, abs(score) / 50.0)
        else:
            return "RIGHT_HAND", min(0.99, abs(score) / 50.0)


# ==================== 完整 BCI 模型 ====================
class BCIModel:
    """
    完整的 BCI 系统模型
    整合预处理、特征提取和分类
    """
    
    def __init__(self, model_type='csp_lda'):
        """
        Args:
            model_type: 'csp_lda' 或 'cnn'
        """
        self.model_type = model_type
        self.preprocessor = SignalPreprocessor()
        
        if model_type == 'csp_lda':
            self.feature_extractor = CSPFeatureExtractor(n_components=4)
            self.classifier = LDAClassifier()
            print("🧠 Initialized CSP+LDA BCI Model")
        else:
            # 这里可以集成 CNN 模型 (如 EEGNet)
            # 需要安装 TensorFlow/PyTorch
            print("🧠 Initialized CNN BCI Model (placeholder)")
            self.feature_extractor = None
            self.classifier = None
    
    def extract_features(self, data):
        """
        从原始 EEG 数据中提取特征
        
        Args:
            data: shape (n_samples, n_channels)
        Returns:
            c3_power, c4_power: 左右脑功率特征
        """
        # 带通滤波
        filtered_data = self.preprocessor.bandpass_filter(data)
        
        # 计算 C3 (通道 0-7) 和 C4 (通道 8-15) 的功率
        c3_power = np.mean(np.square(filtered_data[:, 0:8]))
        c4_power = np.mean(np.square(filtered_data[:, 8:16]))
        
        return c3_power, c4_power
    
    def predict(self, data):
        """
        端到端预测
        
        Args:
            data: shape (n_samples, n_channels)
        Returns:
            prediction: str
            confidence: float
            features: dict - 用于可视化的特征
        """
        # 特征提取
        c3_power, c4_power = self.extract_features(data)
        features_vec = np.array([c3_power, c4_power])
        
        # 分类
        prediction, confidence = self.classifier.predict(features_vec)
        
        # 提取用于可视化的频段功率
        alpha_power = np.mean(self.preprocessor.extract_power_spectral_density(data, 'alpha'))
        beta_power = np.mean(self.preprocessor.extract_power_spectral_density(data, 'beta'))
        
        return prediction, confidence, {
            'left_power': float(c3_power),
            'right_power': float(c4_power),
            'alpha': float(alpha_power),
            'beta': float(beta_power)
        }


# ==================== 使用示例 ====================
if __name__ == "__main__":
    # 创建模型
    model = BCIModel(model_type='csp_lda')
    
    # 模拟数据测试
    dummy_data = np.random.randn(200, 16)  # 2秒数据，16通道，100Hz
    
    prediction, confidence, features = model.predict(dummy_data)
    
    print(f"Prediction: {prediction}")
    print(f"Confidence: {confidence:.2f}")
    print(f"Features: {features}")
