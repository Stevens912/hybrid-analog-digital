# Archive map

The original project folder contains several generations of scripts and simulation outputs. The release uses the following sources as its reference.

The `WDM` strings in this table are historical archive filenames. The public package name, import path, and reusable API use `Hybrid Analog-Digital` terminology because the workflow is intended for multiple photonic device classes.

| Release item | Archive source | Reason |
| --- | --- | --- |
| 3 x 3 topology setup | `Topological_Optimization/3x3-new-not-orginal_only_for_T/WDM.py` | Uses a 3 x 3 um design region and 1.2 um output spacing |
| Relative Lumerical base script | `Topological_Optimization/3x3-new-not-orginal_only_for_T/WDM.lsf` | Contains the 3-D SOI geometry and the two output monitors |
| ATD logic | `Topological_Optimization/新建文件夹 (3)/A2D/version1/transform_WDM.py` | Contains the sequential two-state comparison loop |
| DBS logic and pixel convention | `Topological_Optimization/3x3-new-not-orginal_only_for_T/WDM_x3000_y3000_f0100_m0000_0/DBS/bad-----not----finished/WDM_DBS.py` | Uses 25 x 25 pixels and a 0.5% threshold |
| Initial 3 x 3 pattern | `Topological_Optimization/3x3-new-not-orginal_only_for_T/WDM_x3000_y3000_f0100_m0000_0/A2D/initial_DBS.npz` | 625-entry binary seed |
| Example final 3 x 3 pattern | `Topological_Optimization/3x3-new-not-orginal_only_for_T/WDM_x3000_y3000_f0100_m0000_0/DBS/original/data1/data.npz` | `best_solution.npy` was exported to text for inspection |
| Paper evidence | `论文撰写和图片/JLT/revision/JLT_jpg_dengxuyu_v3 jw dxy.pdf` | Supplied manuscript with algorithm and experimental claims |

The release intentionally excludes the large FSP projects, multi-gigabyte DBS histories, raw figures, and personal working documents. They remain in the original archive.

