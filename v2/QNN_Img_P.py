import cv2
from datetime import datetime
from typing import Tuple, List, Dict

# 导入wuyue框架组件
from wuyue.register.quantumregister import QuantumRegister
from wuyue.register.classicalregister import ClassicalRegister
from wuyue.circuit.circuit import QuantumCircuit
from wuyue.element.gate import RX, RY, RZ, H, CNOT
from wuyue_machine_learning.backend.observable import PauliZ
from wuyue_machine_learning.qnn import QNN
import wuyue_machine_learning.utils.numpy as np


class ImageConfusionQNN(QNN):
    """
    专门用于图像混淆的量子神经网络
    使用参数化量子电路实现非线性变换
    """
    
    def __init__(self, n_qubits=4, n_layers=3, backend=None):
        super().__init__(backend=backend)
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        # 计算参数数量：每层每个qubit有3个旋转门参数，加上纠缠层
        self.n_params = n_layers * n_qubits * 3
        
    def forward(self, params, x):
        """
        前向传播：将输入数据编码到量子电路中并测量输出
        
        Args:
            params: 可训练参数，形状为 (n_params,)
            x: 输入数据，形状为 (input_size,)
        """
        qubit = QuantumRegister(self.n_qubits)
        cbit = ClassicalRegister(self.n_qubits)
        circuit = QuantumCircuit(qubit, cbit)
        
        # 数据编码层：将经典数据编码到量子态
        self._encode_data(circuit, qubit, x)
        
        # 参数化量子层
        self._parameterized_layers(circuit, qubit, params)
        
        # 测量所有qubit的期望值
        expectations = []
        for i in range(self.n_qubits):
            expectations.append(self.backend.expectation(circuit, ob=PauliZ(i)))
        
        return np.array(expectations)
    
    def _encode_data(self, circuit, qubit, x):
        """数据编码：使用旋转门将数据编码到量子态"""
        # 确保输入数据长度匹配
        data_size = min(len(x), self.n_qubits)
        
        for i in range(data_size):
            # 使用RY门编码数据，将[0,1]映射到[0,π]
            angle = x[i] * np.pi
            circuit.add(RY, qubit[i], paras=angle)
            
        # 如果数据不足，用Hadamard门初始化剩余qubit
        for i in range(data_size, self.n_qubits):
            circuit.add(H, qubit[i])
    
    def _parameterized_layers(self, circuit, qubit, params):
        """参数化量子层：构建可训练的量子电路"""
        param_idx = 0
        
        for layer in range(self.n_layers):
            # 旋转门层
            for i in range(self.n_qubits):
                circuit.add(RX, qubit[i], paras=params[param_idx])
                param_idx += 1
                circuit.add(RY, qubit[i], paras=params[param_idx])
                param_idx += 1
                circuit.add(RZ, qubit[i], paras=params[param_idx])
                param_idx += 1
            
            # 纠缠层（除了最后一层）
            if layer < self.n_layers - 1:
                for i in range(self.n_qubits - 1):
                    circuit.add(CNOT, qubit[i], qubit[i + 1])
                # 环形纠缠
                if self.n_qubits > 2:
                    circuit.add(CNOT, qubit[-1], qubit[0])
    
    def cost(self, params, x, y):
        """损失函数：均方误差"""
        pred = self.forward(params, x)
        return np.mean((pred - y) ** 2)


class QNNImagePreprocessor:
    """
    使用QNN进行图像块混淆的预处理模块
    结合量子计算和经典预处理技术
    """
    
    def __init__(self, n_qubits=4, n_layers=3, block_size=16, backend=None):
        self.block_size = block_size
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        
        # 创建QNN实例
        self.qnn = ImageConfusionQNN(n_qubits=n_qubits, n_layers=n_layers, backend=backend)
        
        # 初始化可训练参数
        self.params = np.random.uniform(-np.pi, np.pi, self.qnn.n_params)
        
        # 混淆强度参数
        self.confusion_strength = 0.3
        
        print(f"🔮 QNN初始化完成 - Qubits: {n_qubits}, Layers: {n_layers}, Parameters: {self.qnn.n_params}")
    
    def preprocess_image(self, image: np.ndarray) -> Tuple[List[np.ndarray], Dict]:
        """
        QNN图像预处理主函数
        
        Args:
            image: 输入图像，形状为 (H, W, C)
            
        Returns:
            处理后的图像块列表和元数据
        """
        print("🎨 QNN图像预处理中...")
        
        # 图像预处理
        preprocessed_image = self._preprocess_image_classical(image)
        
        # 分割图像块
        blocks = self.split_image_blocks(preprocessed_image, self.block_size)
        
        # QNN处理每个块
        qnn_blocks = []
        total_blocks = len(blocks)
        
        for i, block in enumerate(blocks):
            processed_block = self._qnn_process_block(block)
            qnn_blocks.append(processed_block)
            
            # 进度显示
            if (i + 1) % max(1, total_blocks // 10) == 0:
                print(f"   QNN处理进度: {i + 1}/{total_blocks}")
        
        # 元数据
        metadata = {
            'original_shape': image.shape,
            'preprocessed_shape': preprocessed_image.shape,
            'num_blocks': len(qnn_blocks),
            'block_size': self.block_size,
            'n_qubits': self.n_qubits,
            'n_layers': self.n_layers,
            'confusion_strength': self.confusion_strength,
            'timestamp': datetime.now().isoformat()
        }
        
        print(f"   QNN分块数量: {len(qnn_blocks)}")
        print("✅ QNN预处理完成")
        
        return qnn_blocks, metadata
    
    def _preprocess_image_classical(self, image: np.ndarray) -> np.ndarray:
        """经典预处理：归一化、噪声抑制等"""
        # 转换为浮点数并归一化
        processed = image.astype(np.float32) / 255.0
        
        # 轻微高斯滤波减少噪声
        processed = cv2.GaussianBlur(processed, (3, 3), 0.5)
        
        # 直方图均衡化增强对比度（对每个通道）
        for c in range(processed.shape[2]):
            processed[:, :, c] = cv2.equalizeHist(
                (processed[:, :, c] * 255).astype(np.uint8)
            ).astype(np.float32) / 255.0
        
        return processed
    
    def _qnn_process_block(self, block: np.ndarray) -> np.ndarray:
        """
        使用QNN处理单个图像块
        
        Args:
            block: 图像块，形状为 (block_size, block_size, 3)
            
        Returns:
            处理后的图像块
        """
        # 将图像块转换为适合QNN输入的格式
        # 方法1：降维采样
        if self.n_qubits <= 4:
            # 对于小量子比特数，使用区域平均
            input_data = self._extract_features_small(block)
        else:
            # 对于大量子比特数，直接使用像素值
            input_data = self._extract_features_large(block)
        
        # QNN前向传播
        qnn_output = self.qnn.forward(self.params, input_data)
        
        # 将QNN输出转换回图像块格式
        processed_block = self._reconstruct_block(block, qnn_output)
        
        return processed_block
    
    def _extract_features_small(self, block: np.ndarray) -> np.ndarray:
        """为小量子比特数提取特征"""
        h, w, c = block.shape
        
        # 将块分为4个区域，计算每个区域的平均值
        mid_h, mid_w = h // 2, w // 2
        
        features = []
        regions = [
            block[:mid_h, :mid_w],      # 左上
            block[:mid_h, mid_w:],      # 右上
            block[mid_h:, :mid_w],      # 左下
            block[mid_h:, mid_w:]       # 右下
        ]
        
        for region in regions:
            # 计算RGB平均值并合并为单一特征
            rgb_mean = np.mean(region, axis=(0, 1))
            feature = np.mean(rgb_mean)  # 单一特征值
            features.append(feature)
        
        return np.array(features[:self.n_qubits])
    
    def _extract_features_large(self, block: np.ndarray) -> np.ndarray:
        """为大量子比特数提取特征"""
        # 直接使用像素值（降采样）
        resized = cv2.resize(block, (int(np.sqrt(self.n_qubits)), int(np.sqrt(self.n_qubits))))
        features = resized.flatten()[:self.n_qubits]
        
        # 如果特征不足，用均值填充
        if len(features) < self.n_qubits:
            mean_val = np.mean(features)
            features = np.pad(features, (0, self.n_qubits - len(features)), 
                             mode='constant', constant_values=mean_val)
        
        return features
    
    def _reconstruct_block(self, original_block: np.ndarray, qnn_output: np.ndarray) -> np.ndarray:
        """
        从QNN输出重构图像块
        
        Args:
            original_block: 原始图像块
            qnn_output: QNN输出，形状为 (n_qubits,)
            
        Returns:
            重构的图像块
        """
        # 将QNN输出（[-1, 1]范围）转换为混淆掩码
        confusion_mask = (qnn_output + 1) / 2  # 转换到[0, 1]
        
        # 创建空间混淆掩码
        h, w, c = original_block.shape
        spatial_mask = np.zeros((h, w))
        
        # 将量子输出映射到空间掩码
        if len(confusion_mask) == 4:
            # 四个区域的混淆
            mid_h, mid_w = h // 2, w // 2
            spatial_mask[:mid_h, :mid_w] = confusion_mask[0]
            spatial_mask[:mid_h, mid_w:] = confusion_mask[1] 
            spatial_mask[mid_h:, :mid_w] = confusion_mask[2]
            spatial_mask[mid_h:, mid_w:] = confusion_mask[3]
        else:
            # 使用插值扩展到整个块
            mask_size = int(np.sqrt(len(confusion_mask)))
            if mask_size * mask_size <= len(confusion_mask):
                temp_mask = confusion_mask[:mask_size*mask_size].reshape(mask_size, mask_size)
                spatial_mask = cv2.resize(temp_mask, (w, h))
            else:
                spatial_mask.fill(np.mean(confusion_mask))
        
        # 应用混淆
        processed_block = original_block.copy()
        
        for c in range(original_block.shape[2]):
            channel = original_block[:, :, c]
            
            # 量子混淆：基于QNN输出的非线性变换
            confused_channel = channel * (1 - self.confusion_strength * spatial_mask) + \
                             (1 - channel) * self.confusion_strength * spatial_mask
            
            # 添加量子噪声模拟
            quantum_noise = np.random.normal(0, 0.01 * self.confusion_strength, confused_channel.shape)
            confused_channel += quantum_noise
            
            processed_block[:, :, c] = np.clip(confused_channel, 0, 1)
        
        # 转换回uint8格式
        return (processed_block * 255).astype(np.uint8)
    
    def split_image_blocks(self, image: np.ndarray, block_size: int) -> List[np.ndarray]:
        """
        图像分块（改进版本，支持浮点数图像）
        """
        if len(image.shape) == 3:
            h, w, c = image.shape
        else:
            h, w = image.shape
            c = 1
            image = image.reshape(h, w, 1)
        
        blocks = []
        
        for i in range(0, h, block_size):
            for j in range(0, w, block_size):
                block = image[i:i+block_size, j:j+block_size]
                
                # 填充不足的块
                if block.shape[0] < block_size or block.shape[1] < block_size:
                    if len(block.shape) == 3:
                        padded_block = np.zeros((block_size, block_size, c), dtype=image.dtype)
                        padded_block[:block.shape[0], :block.shape[1], :] = block
                    else:
                        padded_block = np.zeros((block_size, block_size), dtype=image.dtype)
                        padded_block[:block.shape[0], :block.shape[1]] = block
                    blocks.append(padded_block)
                else:
                    blocks.append(block)
        
        return blocks
    
    def reconstruct_image(self, blocks: List[np.ndarray], metadata: Dict) -> np.ndarray:
        """
        从QNN处理的块重构图像（改进版本）
        """
        original_shape = metadata['original_shape']
        block_size = metadata['block_size']
        
        h, w, c = original_shape
        reconstructed = np.zeros(original_shape, dtype=np.uint8)
        
        block_idx = 0
        for i in range(0, h, block_size):
            for j in range(0, w, block_size):
                if block_idx < len(blocks):
                    block = blocks[block_idx]
                    end_i = min(i + block_size, h)
                    end_j = min(j + block_size, w)
                    
                    # 处理维度匹配
                    if len(block.shape) == 3:
                        reconstructed[i:end_i, j:end_j] = block[:end_i-i, :end_j-j]
                    else:
                        reconstructed[i:end_i, j:end_j, 0] = block[:end_i-i, :end_j-j]
                    
                    block_idx += 1
        
        return reconstructed
    
    def train_qnn(self, training_blocks: List[np.ndarray], epochs: int = 100, lr: float = 0.01):
        """
        训练QNN参数以优化混淆效果
        
        Args:
            training_blocks: 训练用的图像块列表
            epochs: 训练轮数
            lr: 学习率
        """
        print(f"🎯 开始训练QNN ({epochs} epochs)...")
        
        for epoch in range(epochs):
            total_loss = 0
            
            for block in training_blocks:
                # 提取特征
                if self.n_qubits <= 4:
                    x = self._extract_features_small(block / 255.0)
                else:
                    x = self._extract_features_large(block / 255.0)
                
                # 目标：最大化混淆（期望输出接近随机）
                y_target = np.random.uniform(-1, 1, self.n_qubits)
                
                # 计算梯度
                grad = self.qnn.backward(self.params, x, y_target, grad_argnum=0)
                
                # 参数更新
                self.params -= lr * grad
                
                # 计算损失
                loss = self.qnn.cost(self.params, x, y_target)
                total_loss += loss
            
            avg_loss = total_loss / len(training_blocks)
            
            if (epoch + 1) % max(1, epochs // 10) == 0:
                print(f"   Epoch {epoch + 1}/{epochs}, Loss: {avg_loss:.6f}")
        
        print("✅ QNN训练完成")
    
    def get_confusion_metrics(self, original_blocks: List[np.ndarray], 
                            processed_blocks: List[np.ndarray]) -> Dict:
        """
        计算混淆效果指标
        
        Args:
            original_blocks: 原始图像块
            processed_blocks: 处理后的图像块
            
        Returns:
            混淆效果指标字典
        """
        metrics = {
            'average_pixel_change': 0,
            'correlation_reduction': 0,
            'entropy_increase': 0,
            'quantum_fidelity': 0
        }
        
        if len(original_blocks) != len(processed_blocks):
            return metrics
        
        total_pixel_change = 0
        total_correlation_reduction = 0
        total_entropy_increase = 0
        
        for orig, proc in zip(original_blocks, processed_blocks):
            # 像素变化度量
            pixel_change = np.mean(np.abs(orig.astype(float) - proc.astype(float))) / 255.0
            total_pixel_change += pixel_change
            
            # 相关性减少
            orig_flat = orig.flatten()
            proc_flat = proc.flatten()
            if len(orig_flat) > 1 and len(proc_flat) > 1:
                orig_corr = np.corrcoef(orig_flat[:-1], orig_flat[1:])[0, 1]
                proc_corr = np.corrcoef(proc_flat[:-1], proc_flat[1:])[0, 1]
                correlation_reduction = orig_corr - proc_corr
                total_correlation_reduction += correlation_reduction
            
            # 熵增加（信息复杂度）
            orig_entropy = self._calculate_entropy(orig)
            proc_entropy = self._calculate_entropy(proc)
            entropy_increase = proc_entropy - orig_entropy
            total_entropy_increase += entropy_increase
        
        n_blocks = len(original_blocks)
        metrics['average_pixel_change'] = total_pixel_change / n_blocks
        metrics['correlation_reduction'] = total_correlation_reduction / n_blocks
        metrics['entropy_increase'] = total_entropy_increase / n_blocks
        metrics['quantum_fidelity'] = 1.0 - metrics['average_pixel_change']  # 简化的量子保真度
        
        return metrics
    
    def _calculate_entropy(self, image_block: np.ndarray) -> float:
        """计算图像块的信息熵"""
        # 计算像素值直方图
        hist, _ = np.histogram(image_block.flatten(), bins=256, range=(0, 255))
        hist = hist + 1e-10  # 避免log(0)
        hist = hist / np.sum(hist)  # 归一化
        
        # 计算熵
        entropy = -np.sum(hist * np.log2(hist))
        return entropy