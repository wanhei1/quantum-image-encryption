#!/usr/bin/env python3
"""
创建测试图像并运行完整的v2系统
"""

import cv2
import numpy as np
from v2 import QuantumImageSecuritySystem


def create_test_image():
    """创建一个测试图像"""
    print("📷 创建测试图像...")

    # 创建一个有意义的测试图像（渐变 + 几何图形）
    width, height = 256, 256
    image = np.zeros((height, width, 3), dtype=np.uint8)

    # 创建渐变背景
    for i in range(height):
        for j in range(width):
            image[i, j] = [
                int(255 * i / height),  # 红色渐变
                int(255 * j / width),  # 绿色渐变
                int(255 * (i + j) / (height + width)),  # 蓝色渐变
            ]

    # 添加一些几何图形
    center = (width // 2, height // 2)

    # 绘制圆
    cv2.circle(image, center, 50, (255, 255, 255), -1)
    cv2.circle(image, center, 40, (0, 0, 0), -1)

    # 绘制矩形
    cv2.rectangle(image, (50, 50), (100, 100), (255, 0, 0), -1)
    cv2.rectangle(image, (150, 150), (200, 200), (0, 255, 0), -1)

    # 保存测试图像
    cv2.imwrite("test.jpg", image)
    print(f"✅ 测试图像已创建并保存为 test.jpg")
    print(f"   图像尺寸: {image.shape}")

    return image


def run_complete_system():
    """运行完整的量子图像安全系统"""
    print("\n🚀 启动完整的量子图像安全系统...")

    try:
        # 创建系统实例
        system = QuantumImageSecuritySystem(
            {
                "n_qubits": 4,
                "n_layers": 2,  # 使用较少层数以加快演示
                "block_size": 16,
            }
        )

        # 执行安全传输（不启用训练以加快演示）
        print("\n⚡ 执行量子安全传输...")
        results = system.secure_transmit("test.jpg", enable_qnn_training=False)

        print("\n📊 传输结果:")
        metrics = results["comprehensive_metrics"]

        print(f"   重构质量 PSNR: {metrics['reconstruction_quality']['psnr']:.2f} dB")
        print(f"   重构质量 SSIM: {metrics['reconstruction_quality']['ssim']:.4f}")
        print(
            f"   QNN混淆强度: {metrics['qnn_preprocessing']['confusion_metrics']['average_pixel_change']:.4f}"
        )
        print(
            f"   量子保真度: {metrics['qnn_preprocessing']['confusion_metrics']['quantum_fidelity']:.4f}"
        )
        print(f"   加密块数量: {metrics['security_metrics']['encryption_blocks']}")
        print(
            f"   量子密钥长度: {metrics['security_metrics']['quantum_key_length']} 字节"
        )

        print(f"\n📁 详细结果已保存到: {results['output_dir']}")

        return True

    except Exception as e:
        print(f"❌ 系统运行失败: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 完整量子图像安全系统演示")
    print("=" * 60)

    # 创建测试图像
    test_image = create_test_image()

    # 运行完整系统
    success = run_complete_system()

    print("\n" + "=" * 60)
    if success:
        print("🎉 量子图像安全系统演示成功完成！")
        print("\n✨ 系统功能验证:")
        print("   ✅ WuYue量子框架集成")
        print("   ✅ QNN量子神经网络图像预处理")
        print("   ✅ BB84量子密钥分发")
        print("   ✅ 量子-经典混合加密")
        print("   ✅ 图像安全传输和重构")
        print("   ✅ 综合安全性评估")
    else:
        print("❌ 系统演示遇到问题，请检查错误信息。")
