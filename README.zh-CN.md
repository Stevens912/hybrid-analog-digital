# Hybrid Analog-Digital 光子器件逆向设计

[![CI](https://github.com/Stevens912/hybrid-analog-digital/actions/workflows/tests.yml/badge.svg)](https://github.com/Stevens912/hybrid-analog-digital/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

![Hybrid Analog-Digital 工作流](docs/algorithm_overview.svg)

这是一个与仿真器无关的光子器件拓扑优化 Python 框架。它先用模拟-数字转换（ATD）把连续模拟版图转换为可制造的二值像素，再用直接二值搜索（DBS）逐像素优化。只要提供器件仿真器的目标函数，同一套核心代码就可以用于波长滤波器、分束器、模式转换器、偏振器件和其他二值光子结构。论文中的 1.55 和 2 μm 双波段波长（解）复用器只是一个参考案例。

核心代码不绑定某一种器件或全波求解器。仓库提供 Lumerical 适配器，也可以通过同一个目标函数接口接入其他求解器。

模拟器无关的核心包支持 Python 3.10 及以上版本，运行时只依赖 NumPy。

## 运行离线示例

直接从 GitHub 安装并运行示例。

```powershell
python -m pip install "git+https://github.com/Stevens912/hybrid-analog-digital.git"
hybrid-analog-digital-demo
```

如果需要开发代码，可以从仓库目录执行可编辑安装。
如果 Windows 提示找不到命令，可以运行 `python -m hybrid_analog_digital.demo`，或者把 Python 的 `Scripts` 目录加入 `PATH`。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python examples/offline_demo.py
python -m pytest
```

示例使用确定性的替代目标函数来检查代码逻辑和数据流。它不会替代三维电磁仿真，也不会重新产生论文中的实验结果。源代码目录下也可以运行 `python examples/offline_demo.py`。

## 接入自己的器件目标函数

核心接口只要求提供连续模拟图案、模拟网格到二值像素的块大小，以及一个目标函数回调。回调接收二维 0/1 图案并返回有限标量，数值越小越好。

```python
import numpy as np
from hybrid_analog_digital import run_hybrid

target = np.array([[0, 1], [1, 0]], dtype=np.uint8)
analog = np.repeat(np.repeat(target, 2, axis=0), 2, axis=1).astype(float)

def objective(pattern):
    return float(np.mean((pattern - target) ** 2))

result = run_hybrid(
    analog=analog,
    evaluate=objective,
    block_shape=(2, 2),
    dbs_max_sweeps=4,
    seed=0,
)
binary_pattern = result.dbs.solution
```

完整的小例子见 [`examples/minimal_custom_objective.py`](examples/minimal_custom_objective.py)。

`result.atd.pattern` 是 ATD 完成后的二值图案。`result.dbs.solution` 是 DBS 输出的最终图案。`result.dbs.sweeps` 保存每轮代价、接受翻转数量和收敛信息。

## 常用接口

| 用途 | 导入方式 |
| --- | --- |
| ATD 加 DBS 主流程 | `from hybrid_analog_digital import run_hybrid` |
| 单独运行 ATD | `from hybrid_analog_digital import analog_to_digital` |
| 单独运行 DBS | `from hybrid_analog_digital import direct_binary_search` |
| 论文 FOM1 和 FOM2 | `from hybrid_analog_digital import fom1, fom2` |
| 图案读写 | `from hybrid_analog_digital import load_pattern, save_pattern_csv, save_pattern_npy` |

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

