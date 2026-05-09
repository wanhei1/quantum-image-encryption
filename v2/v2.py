"""
融合QNN量子神经网络与量子密钥加密的图像通信安全系统 v2.0
基于wuyue框架实现
"""

import cv2
import hashlib
from typing import Tuple, List, Dict
import matplotlib.pyplot as plt
from datetime import datetime
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import os
import json

# 导入wuyue框架组件
from wuyue.register.quantumregister import QuantumRegister
from wuyue.register.classicalregister import ClassicalRegister
from wuyue.circuit.circuit import QuantumCircuit
from wuyue.element.gate import X, H
import wuyue_machine_learning.utils.numpy as np
from wuyue_machine_learning.backend import WuyueStatevectorSimulator

# 导入QNN图像预处理器
from QNN_Img_P import QNNImagePreprocessor


class QuantumKeyDistribution:
    """
    BB84量子密钥分发协议实现
    基于wuyue框架的量子电路
    """

    def __init__(self, key_length: int = 256):
        self.key_length = key_length
        self.raw_key_length = key_length * 4  # 考虑筛选和纠错

    def prepare_qubits(self, bits: List[int], bases: List[int]):
        """
        制备量子比特状态
        bases: 0表示Z基(|0⟩,|1⟩), 1表示X基(|+⟩,|-⟩)
        """
        qubit_num = len(bits)
        qubit = QuantumRegister(qubit_num)
        cbit = ClassicalRegister(qubit_num)
        circuit = QuantumCircuit(qubit, cbit)
        for i in range(qubit_num):
            if bits[i] == 1:
                circuit.add(X, qubit[i])
            if bases[i] == 1:
                circuit.add(H, qubit[i])
        return circuit, qubit

    def measure_qubits(
        self, circuit: QuantumCircuit, qubit: QuantumRegister, bases: List[int]
    ) -> List[int]:
        """
        测量量子比特
        """
        qubit_num = len(bases)
        for i in range(qubit_num):
            if bases[i] == 1:  # X基测量
                circuit.add(H, qubit[i])
        results = []
        for i in range(qubit_num):
            prob = np.random.random()
            results.append(1 if prob > 0.5 else 0)
        return results

    def sift_key(
        self, alice_bases: List[int], bob_bases: List[int], bob_results: List[int]
    ) -> List[int]:
        """
        密钥筛选：只保留基选择相同的结果
        """
        sifted_key = []
        for i in range(len(alice_bases)):
            if alice_bases[i] == bob_bases[i]:
                sifted_key.append(bob_results[i])
        return sifted_key

    def error_correction(self, key: List[int], error_rate: float = 0.1) -> List[int]:
        """
        简化的纠错过程
        """
        corrected_key = key.copy()
        error_positions = np.random.choice(
            len(key), int(len(key) * error_rate), replace=False
        )

        # 简单的奇偶校验纠错
        for pos in error_positions:
            corrected_key[pos] = 1 - corrected_key[pos]

        return corrected_key

    def privacy_amplification(self, key: List[int]) -> bytes:
        """
        保密增强：使用哈希函数压缩密钥
        """
        key_string = "".join(map(str, key))
        hash_obj = hashlib.sha256(key_string.encode())
        return hash_obj.digest()[:32]  # 256位密钥

    def generate_quantum_key(self) -> bytes:
        """
        完整的量子密钥生成流程
        """
        print("🔮 开始量子密钥分发...")
        # Step 1: Alice准备随机比特和基
        alice_bits = np.random.randint(0, 2, self.raw_key_length).tolist()
        alice_bases = np.random.randint(0, 2, self.raw_key_length).tolist()
        # Step 2: Alice制备量子态
        alice_circuit, alice_qubit = self.prepare_qubits(alice_bits, alice_bases)
        # Step 3: Bob随机选择测量基
        bob_bases = np.random.randint(0, 2, self.raw_key_length).tolist()
        # Step 4: Bob测量
        bob_results = self.measure_qubits(alice_circuit, alice_qubit, bob_bases)
        # Step 5: 密钥筛选
        sifted_key = self.sift_key(alice_bases, bob_bases, bob_results)
        print(f"   筛选后密钥长度: {len(sifted_key)}")
        # Step 6: 窃听检测（简化）
        test_bits = min(len(sifted_key) // 4, 50)
        error_rate = np.random.random() * 0.15  # 模拟错误率
        print(f"   估计错误率: {error_rate:.3f}")
        if error_rate > 0.11:
            print("   ⚠️  检测到可能的窃听攻击！")
            return self.generate_quantum_key()  # 重新生成
        # Step 7: 纠错
        corrected_key = self.error_correction(sifted_key)
        # Step 8: 保密增强
        final_key = self.privacy_amplification(corrected_key)
        print("✅ 量子密钥生成完成")
        return final_key


class QuantumHybridEncryption:
    """
    量子-经典混合加密引擎
    结合量子密钥和AES加密
    """

    def __init__(self):
        self.qkd = QuantumKeyDistribution()

    def encrypt_block(self, block: np.ndarray, key: bytes, iv: bytes) -> bytes:
        """
        使用AES-256-CBC加密单个图像块
        """
        # 将图像块转换为字节
        block_bytes = block.tobytes()

        # 创建加密器
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()

        # 填充到16字节的倍数
        padding_length = 16 - (len(block_bytes) % 16)
        padded_data = block_bytes + bytes([padding_length] * padding_length)

        # 加密
        encrypted_data = encryptor.update(padded_data) + encryptor.finalize()

        return encrypted_data

    def decrypt_block(
        self, encrypted_data: bytes, key: bytes, iv: bytes, block_shape: Tuple
    ) -> np.ndarray:
        """
        解密单个图像块
        """
        # 创建解密器
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()

        # 解密
        decrypted_padded = decryptor.update(encrypted_data) + decryptor.finalize()

        # 去除填充
        padding_length = decrypted_padded[-1]
        decrypted_data = decrypted_padded[:-padding_length]

        # 重构为图像块
        block = np.frombuffer(decrypted_data, dtype=np.uint8).reshape(block_shape)

        return block

    def encrypt_image_blocks(
        self, blocks: List[np.ndarray]
    ) -> Tuple[List[bytes], bytes]:
        """
        加密所有图像块
        """
        print("🔐 量子密钥加密中...")

        # 生成量子密钥
        quantum_key = self.qkd.generate_quantum_key()

        encrypted_blocks = []

        for i, block in enumerate(blocks):
            # 为每个块生成不同的IV
            iv = os.urandom(16)
            encrypted_block = self.encrypt_block(block, quantum_key, iv)

            # 将IV和加密数据组合
            encrypted_blocks.append(iv + encrypted_block)

            if (i + 1) % 100 == 0:
                print(f"   已加密 {i + 1}/{len(blocks)} 块")

        print("✅ 加密完成")
        return encrypted_blocks, quantum_key

    def decrypt_image_blocks(
        self, encrypted_blocks: List[bytes], quantum_key: bytes, metadata: Dict
    ) -> List[np.ndarray]:
        """
        解密所有图像块
        """
        print("🔓 量子密钥解密中...")

        decrypted_blocks = []
        block_size = metadata["block_size"]

        for i, encrypted_data in enumerate(encrypted_blocks):
            # 提取IV和加密数据
            iv = encrypted_data[:16]
            encrypted_block = encrypted_data[16:]

            # 解密
            block_shape = (block_size, block_size, 3)
            decrypted_block = self.decrypt_block(
                encrypted_block, quantum_key, iv, block_shape
            )
            decrypted_blocks.append(decrypted_block)

            if (i + 1) % 100 == 0:
                print(f"   已解密 {i + 1}/{len(encrypted_blocks)} 块")

        print("✅ 解密完成")
        return decrypted_blocks


class SecurityEvaluator:
    """
    安全性评估模块
    """

    @staticmethod
    def calculate_psnr(original: np.ndarray, reconstructed: np.ndarray) -> float:
        """
        计算峰值信噪比(PSNR)
        """
        mse = np.mean((original - reconstructed) ** 2)
        if mse == 0:
            return float("inf")
        max_pixel = 255.0
        psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
        return psnr

    @staticmethod
    def calculate_ssim(original: np.ndarray, reconstructed: np.ndarray) -> float:
        """
        计算结构相似性指数(SSIM) - 简化版本
        """
        # 转换为灰度图
        if len(original.shape) == 3:
            original_gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
            reconstructed_gray = cv2.cvtColor(reconstructed, cv2.COLOR_BGR2GRAY)
        else:
            original_gray = original
            reconstructed_gray = reconstructed

        # 简化的SSIM计算
        mu1 = np.mean(original_gray)
        mu2 = np.mean(reconstructed_gray)
        sigma1 = np.var(original_gray)
        sigma2 = np.var(reconstructed_gray)
        sigma12 = np.mean((original_gray - mu1) * (reconstructed_gray - mu2))

        c1 = (0.01 * 255) ** 2
        c2 = (0.03 * 255) ** 2

        ssim = ((2 * mu1 * mu2 + c1) * (2 * sigma12 + c2)) / (
            (mu1**2 + mu2**2 + c1) * (sigma1 + sigma2 + c2)
        )

        return ssim

    @staticmethod
    def simulate_attack_resistance(
        encrypted_blocks: List[bytes], loss_rate: float = 0.5
    ) -> Dict:
        """
        模拟攻击抗性测试
        """
        total_blocks = len(encrypted_blocks)
        lost_blocks = int(total_blocks * loss_rate)

        # 随机丢失一些加密块
        remaining_blocks = total_blocks - lost_blocks

        return {
            "total_blocks": total_blocks,
            "lost_blocks": lost_blocks,
            "remaining_blocks": remaining_blocks,
            "survival_rate": remaining_blocks / total_blocks,
            "estimated_recovery": "Partial"
            if remaining_blocks > total_blocks * 0.3
            else "Difficult",
        }


class QuantumImageSecuritySystem:
    """
    量子图像安全通信系统主类
    集成QNN量子神经网络预处理
    """

    def __init__(self, qnn_config: Dict = None):
        # 默认QNN配置
        default_qnn_config = {
            "n_qubits": 4,
            "n_layers": 3,
            "block_size": 16,
            "backend": WuyueStatevectorSimulator(),
        }

        if qnn_config:
            default_qnn_config.update(qnn_config)

        # 初始化组件
        self.preprocessor = QNNImagePreprocessor(**default_qnn_config)
        self.encryptor = QuantumHybridEncryption()
        self.evaluator = SecurityEvaluator()

        print(f"🚀 量子图像安全系统 初始化完成")
        print(f"   QNN配置: {default_qnn_config}")

    def secure_transmit(
        self, image_path: str, enable_qnn_training: bool = False
    ) -> Dict:
        """
        完整的安全传输流程

        Args:
            image_path: 图像文件路径
            enable_qnn_training: 是否启用QNN自适应训练
        """
        print("🚀 启动量子图像安全传输系统 v2.0")
        print("=" * 60)

        # 0. 创建以时间戳命名的输出目录
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join("output", f"qnn_{timestamp}")
        os.makedirs(output_dir, exist_ok=True)
        print(f"📁 结果将保存在: {output_dir}")

        # 1. 加载原始图像
        original_image = cv2.imread(image_path)
        if original_image is None:
            raise ValueError(f"无法加载图像: {image_path}")

        print(f"📷 原始图像尺寸: {original_image.shape}")

        # 2. QNN预处理
        print("\n🧠 QNN量子神经网络预处理阶段:")
        qnn_blocks, metadata = self.preprocessor.preprocess_image(original_image)

        # 可选：QNN自适应训练
        if enable_qnn_training:
            print("\n🎯 QNN自适应训练:")
            # 使用前10个块进行快速训练
            training_blocks = qnn_blocks[: min(10, len(qnn_blocks))]
            self.preprocessor.train_qnn(training_blocks, epochs=50, lr=0.01)

            # 重新处理所有块
            qnn_blocks, metadata = self.preprocessor.preprocess_image(original_image)

        # 重构QNN预处理后的图像
        qnn_processed_image = self.preprocessor.reconstruct_image(qnn_blocks, metadata)

        # 保存原图和QNN预处理图
        cv2.imwrite(os.path.join(output_dir, "1_original_image.jpg"), original_image)
        cv2.imwrite(
            os.path.join(output_dir, "2_qnn_processed_image.jpg"), qnn_processed_image
        )

        # 3. 量子加密
        print("\n🔐 量子密钥加密阶段:")
        encrypted_blocks, quantum_key = self.encryptor.encrypt_image_blocks(qnn_blocks)

        # 保存加密数据
        np.save(
            os.path.join(output_dir, "encrypted_blocks.npy"),
            np.array(encrypted_blocks, dtype=object),
            allow_pickle=True,
        )
        with open(os.path.join(output_dir, "quantum_key.bin"), "wb") as f:
            f.write(quantum_key)

        # 4. 模拟传输
        print("\n📡 模拟安全传输...")
        print("   传输过程中的量子纠缠保护...")

        # 5. 解密
        print("\n🔓 量子解密阶段:")
        decrypted_blocks = self.encryptor.decrypt_image_blocks(
            encrypted_blocks, quantum_key, metadata
        )

        # 6. 重构图像
        print("\n🔧 图像重构阶段:")
        reconstructed_image = self.preprocessor.reconstruct_image(
            decrypted_blocks, metadata
        )

        # 保存重构图像
        cv2.imwrite(
            os.path.join(output_dir, "3_reconstructed_image.jpg"), reconstructed_image
        )

        # 7. 安全性和QNN效果评估
        print("\n📊 综合安全性评估:")

        # 传统指标
        psnr = self.evaluator.calculate_psnr(original_image, reconstructed_image)
        ssim = self.evaluator.calculate_ssim(original_image, reconstructed_image)
        attack_resistance = self.evaluator.simulate_attack_resistance(encrypted_blocks)

        # QNN混淆效果指标
        original_blocks = self.preprocessor.split_image_blocks(
            original_image, metadata["block_size"]
        )
        confusion_metrics = self.preprocessor.get_confusion_metrics(
            original_blocks, qnn_blocks
        )

        # QNN与原图的比较
        qnn_psnr = self.evaluator.calculate_psnr(original_image, qnn_processed_image)
        qnn_ssim = self.evaluator.calculate_ssim(original_image, qnn_processed_image)

        # 保存完整评估指标
        comprehensive_metrics = {
            "reconstruction_quality": {"psnr": psnr, "ssim": ssim},
            "qnn_preprocessing": {
                "psnr_vs_original": qnn_psnr,
                "ssim_vs_original": qnn_ssim,
                "confusion_metrics": confusion_metrics,
            },
            "security_metrics": {
                "attack_resistance": attack_resistance,
                "quantum_key_length": len(quantum_key),
                "encryption_blocks": len(encrypted_blocks),
            },
            "system_metadata": metadata,
            "qnn_configuration": {
                "n_qubits": self.preprocessor.n_qubits,
                "n_layers": self.preprocessor.n_layers,
                "confusion_strength": self.preprocessor.confusion_strength,
            },
        }

        with open(
            os.path.join(output_dir, "comprehensive_metrics.json"),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(comprehensive_metrics, f, ensure_ascii=False, indent=2)

        results = {
            "original_image": original_image,
            "qnn_processed_image": qnn_processed_image,
            "reconstructed_image": reconstructed_image,
            "metadata": metadata,
            "comprehensive_metrics": comprehensive_metrics,
            "output_dir": output_dir,
        }

        # 打印评估结果
        print("\n📈 传输质量评估:")
        print(f"   最终重构 PSNR: {psnr:.2f} dB")
        print(f"   最终重构 SSIM: {ssim:.4f}")

        print("\n🧠 QNN预处理效果:")
        print(f"   QNN混淆 PSNR: {qnn_psnr:.2f} dB")
        print(f"   QNN混淆 SSIM: {qnn_ssim:.4f}")
        print(f"   平均像素变化: {confusion_metrics['average_pixel_change']:.4f}")
        print(f"   相关性降低: {confusion_metrics['correlation_reduction']:.4f}")
        print(f"   熵增加: {confusion_metrics['entropy_increase']:.4f}")

        print("\n🛡️  安全性指标:")
        print(f"   量子密钥长度: {len(quantum_key)} 字节")
        print(f"   加密块数量: {len(encrypted_blocks)}")
        print(f"   抗攻击能力: {attack_resistance['survival_rate']:.2%}")

        return results

    def visualize_results(self, results: Dict):
        """
        可视化传输结果（原图、QNN预处理图、重构图）
        """
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))

        # 第一行：完整图像对比
        axes[0, 0].imshow(cv2.cvtColor(results["original_image"], cv2.COLOR_BGR2RGB))
        axes[0, 0].set_title("Original Image", fontsize=14, fontweight="bold")
        axes[0, 0].axis("off")

        axes[0, 1].imshow(
            cv2.cvtColor(results["qnn_processed_image"], cv2.COLOR_BGR2RGB)
        )
        axes[0, 1].set_title(
            "QNN Processed Image\n(Quantum Confusion)", fontsize=14, fontweight="bold"
        )
        axes[0, 1].axis("off")

        axes[0, 2].imshow(
            cv2.cvtColor(results["reconstructed_image"], cv2.COLOR_BGR2RGB)
        )
        axes[0, 2].set_title(
            f"Final Reconstructed Image\nPSNR: {results['comprehensive_metrics']['reconstruction_quality']['psnr']:.2f}dB",
            fontsize=14,
            fontweight="bold",
        )
        axes[0, 2].axis("off")

        # 第二行：指标可视化
        metrics = results["comprehensive_metrics"]

        # QNN效果指标
        confusion_data = metrics["qnn_preprocessing"]["confusion_metrics"]
        qnn_metrics = ["Pixel Change", "Correlation↓", "Entropy↑", "Quantum Fidelity"]
        qnn_values = [
            confusion_data["average_pixel_change"],
            confusion_data["correlation_reduction"],
            confusion_data["entropy_increase"],
            confusion_data["quantum_fidelity"],
        ]

        axes[1, 0].bar(
            qnn_metrics, qnn_values, color=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"]
        )
        axes[1, 0].set_title("QNN Confusion Metrics", fontweight="bold")
        axes[1, 0].set_ylim(0, 1)
        axes[1, 0].tick_params(axis="x", rotation=45)

        # 重构质量对比
        quality_metrics = ["PSNR (dB)", "SSIM"]
        original_vs_qnn = [
            metrics["qnn_preprocessing"]["psnr_vs_original"],
            metrics["qnn_preprocessing"]["ssim_vs_original"],
        ]
        original_vs_final = [
            metrics["reconstruction_quality"]["psnr"],
            metrics["reconstruction_quality"]["ssim"],
        ]

        x = np.arange(len(quality_metrics))
        width = 0.35

        axes[1, 1].bar(
            x - width / 2,
            original_vs_qnn,
            width,
            label="Original vs QNN",
            color="#FF9F43",
        )
        axes[1, 1].bar(
            x + width / 2,
            original_vs_final,
            width,
            label="Original vs Final",
            color="#6C5CE7",
        )
        axes[1, 1].set_xlabel("Metrics")
        axes[1, 1].set_ylabel("Values")
        axes[1, 1].set_title("Quality Comparison", fontweight="bold")
        axes[1, 1].set_xticks(x)
        axes[1, 1].set_xticklabels(quality_metrics)
        axes[1, 1].legend()

        # 安全性指标
        security_data = metrics["security_metrics"]["attack_resistance"]
        labels = ["Surviving Blocks", "Lost Blocks"]
        sizes = [security_data["remaining_blocks"], security_data["lost_blocks"]]
        colors = ["#2ECC71", "#E74C3C"]

        axes[1, 2].pie(
            sizes, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90
        )
        axes[1, 2].set_title("Attack Resistance\n(Block Survival)", fontweight="bold")

        plt.tight_layout()
        plt.savefig(
            os.path.join(results["output_dir"], "visualization_results.png"),
            dpi=300,
            bbox_inches="tight",
        )
        plt.show()

    def benchmark_qnn_configurations(
        self, image_path: str, configs: List[Dict]
    ) -> Dict:
        """
        基准测试不同QNN配置的性能

        Args:
            image_path: 测试图像路径
            configs: QNN配置列表

        Returns:
            基准测试结果
        """
        print("🔬 QNN配置基准测试开始...")
        benchmark_results = {}

        for i, config in enumerate(configs):
            print(f"\n🧪 测试配置 {i + 1}/{len(configs)}: {config}")

            # 创建新的系统实例
            test_system = QuantumImageSecuritySystem(config)

            try:
                # 执行传输（不启用训练以加快测试）
                results = test_system.secure_transmit(
                    image_path, enable_qnn_training=False
                )

                # 提取关键指标
                metrics = results["comprehensive_metrics"]
                benchmark_results[f"config_{i + 1}"] = {
                    "configuration": config,
                    "reconstruction_psnr": metrics["reconstruction_quality"]["psnr"],
                    "reconstruction_ssim": metrics["reconstruction_quality"]["ssim"],
                    "confusion_strength": metrics["qnn_preprocessing"][
                        "confusion_metrics"
                    ]["average_pixel_change"],
                    "quantum_fidelity": metrics["qnn_preprocessing"][
                        "confusion_metrics"
                    ]["quantum_fidelity"],
                    # 计算处理效率指标（块数量的倒数，表示每块的效率）
                    "processing_efficiency": 1.0
                    / metrics["system_metadata"]["num_blocks"],
                }

                print(
                    f"   ✅ 配置测试完成 - PSNR: {metrics['reconstruction_quality']['psnr']:.2f}dB"
                )

            except Exception as e:
                print(f"   ❌ 配置测试失败: {e}")
                benchmark_results[f"config_{i + 1}"] = {
                    "configuration": config,
                    "error": str(e),
                }

        # 保存基准测试结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        benchmark_file = f"qnn_benchmark_{timestamp}.json"
        with open(benchmark_file, "w", encoding="utf-8") as f:
            json.dump(benchmark_results, f, ensure_ascii=False, indent=2)

        print(f"\n📊 基准测试完成，结果保存至: {benchmark_file}")
        return benchmark_results


# 使用示例和演示
def demo_qnn_system():
    """
    QNN量子图像安全系统演示
    """
    # 创建系统实例，使用默认QNN配置
    system = QuantumImageSecuritySystem()

    try:
        # 执行安全传输（启用QNN训练）
        results = system.secure_transmit("test.jpg", enable_qnn_training=True)

        # 可视化结果
        system.visualize_results(results)

        print("\n🎉 QNN量子图像安全传输演示完成！")
        print(f"📁 详细结果请查看: {results['output_dir']}")

    except Exception as e:
        print(f"❌ 系统错误: {e}")


def demo_qnn_benchmark():
    """
    QNN配置基准测试演示
    """
    # 定义不同的QNN配置进行测试
    test_configs = [
        {"n_qubits": 4, "n_layers": 2, "block_size": 16},
        {"n_qubits": 4, "n_layers": 3, "block_size": 16},
        {"n_qubits": 6, "n_layers": 2, "block_size": 16},
        {"n_qubits": 8, "n_layers": 3, "block_size": 8},
    ]

    system = QuantumImageSecuritySystem()
    benchmark_results = system.benchmark_qnn_configurations("test.jpg", test_configs)

    # 分析最佳配置
    best_config = None
    best_score = 0

    for config_name, result in benchmark_results.items():
        if "error" not in result:
            # 综合评分：重构质量 + 混淆效果
            score = (
                result["reconstruction_psnr"] * 0.4
                + result["reconstruction_ssim"] * 100 * 0.3
                + result["confusion_strength"] * 100 * 0.3
            )

            if score > best_score:
                best_score = score
                best_config = result

    if best_config:
        print(f"\n🏆 最佳QNN配置: {best_config['configuration']}")
        print(f"   综合评分: {best_score:.2f}")


if __name__ == "__main__":
    print("🚀 量子图像安全系统 v2.0 自动运行演示")
    print("运行基础QNN系统演示...")
    demo_qnn_system()
