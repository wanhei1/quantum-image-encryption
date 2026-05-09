# ⚛️ 量子图像加密系统

量子-经典混合图像加密系统，结合 QNN（量子神经网络）预处理与 BB84 量子密钥分发，实现安全图像传输。

## 🎯 功能特性

- **BB84 量子密钥分发**：量子比特制备、测量、基矢筛选
- **QNN 图像预处理**：基于量子电路的图像置乱/混淆
- **混合加密**：量子密钥 + AES 分组密码
- **分块加密**：可配置分块大小
- **安全指标**：PSNR、SSIM、量子保真度、像素变化分析
- **完整流程**：图像 → QNN 预处理 → 量子密钥生成 → AES 加密 → 解密 → 重建

## 🔧 技术栈

| 技术 | 说明 |
|------|------|
| WuYue | 量子计算框架 |
| OpenCV | 图像处理 |
| cryptography | AES 加密 |
| Matplotlib | 可视化 |
| NumPy | 数值计算 |

## 📁 项目结构

```
量子计算/
├── v2.py                      # 量子加密主程序
├── QNN_Img_P.py               # QNN 图像预处理
├── demo_complete.py           # 完整演示
├── comparison_analysis.py     # 对比分析
├── final_report_generator.py  # 报告生成
└── v3_quantum_ai.py           # v3 增强版
```

## 🚀 运行方式

```bash
pip install wuyue opencv-python cryptography matplotlib numpy
python demo_complete.py
```
