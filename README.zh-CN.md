# Hybrid Analog-Digital 光子器件逆向设计

这个发布版把原始研究归档中的核心算法整理成可拓展的 Python 包，覆盖连续图案到二值像素的模拟-数字转换（ATD）、直接二值搜索（DBS）、目标函数回调、指标计算以及一个不依赖商业软件的离线冒烟测试。核心 ATD、DBS 和 pipeline 不绑定某一种器件，论文中的双波段波分复用器只是一个参考案例。

## 运行离线示例

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python examples/offline_demo.py
python -m pytest
```

示例使用确定性的替代目标函数来检查代码逻辑和数据流。它不会替代三维电磁仿真，也不会重新产生论文中的实验结果。

## 论文算法主线

1. 使用 20 nm 网格进行带伴随梯度的拓扑优化。
2. 按扫描顺序逐个处理 120 nm 像素块，比较两种材料状态的 FOM2，得到可制造的二值图案。
3. 用 DBS 逐像素翻转降低 FOM2。参考配置采用 ATD 行优先扫描、DBS 列优先扫描和 0.5% 相对收敛阈值。

论文中的目标函数使用线性功率比。`hybrid_analog_digital.metrics` 提供该论文案例的 FOM1、FOM2 以及 dB 转换函数，核心优化流程可以接入其他器件目标函数。

## 全波仿真

需要 Lumerical FDTD、Python API、兼容的 `lumopt` 和本地 FSP 模板。使用方式见 [`integrations/lumerical/README.md`](integrations/lumerical/README.md)。FSP 二进制文件没有复制到发布目录，原因是文件体积大，且可能携带本机或商业软件资产。

## 验证范围

当前 CI 验证公式、ATD/DBS 逻辑、扫描顺序可重复性和离线端到端流程。三维 FDTD、制造版图和实验 BER 需要在外部软件和实验数据可用时单独验证。具体证据边界和已发现的旧脚本问题见 [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)。

## 许可证

本仓库的源代码采用 MIT 许可证，完整条款见 [`LICENSE`](LICENSE)。Lumerical 工程文件、商业软件资产、原始测量数据和其他第三方材料不包含在本授权范围内。

