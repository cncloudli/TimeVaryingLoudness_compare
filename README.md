# TimeVaryingLoudness_compare

ISO 532-1（Zwicker 时变响度）与 ISO 532-3（Moore-Glasberg-Schlittenlacher）时变响度测量准确度对比实验。

课程作业：心理声学与听觉计算模型（课件第 25 面「作业」），截止 12 月 16 日 24:00。

## 先看这三个文件

| 文件 | 内容 |
| --- | --- |
| `实验计划_ISO532-1_vs_ISO532-3.md` | 完整实验计划（目标、三阶段方案、输入规范、校验判据、刺激设计、统计分析、时间表） |
| `EXECUTION_STATUS.md` | **当前进度**：已完成什么、结果如何、下一步在实验室做什么 |
| `SCRIPTS.md` | **所有脚本的用法**（刺激、听音、两标准运行/校验、模型收集、分析） |

## 目录

```
iso532_1/    ISO 532-1 独立工作区（官方 C 实现 + Windows exe）
iso532_3/    ISO 532-3 独立工作区（官方 Matlab 参考实现 tv2018.m）
shared/      跨标准共用：母带、脚本、听音数据、分析结果
report/      最终报告（模板见 report_template.md）
```

两个工作区互不引用；跨区数据只走 `shared/`（详见计划 §10 的分区规则）。

## 快速开始

```powershell
# 1) 读音量（设备编号）
python shared\scripts\play_trial.py --list-devices

# 2) 声学校准（用声级计/人工耳测 60 dB SPL，结果填 shared\data\calibration.md）
python shared\scripts\play_trial.py --task calibration --device 4 --gain-db 20

# 3) 两两比较（每人 60 试次 = 2 轮，约 10–12 分钟）
#    校准后 device/gain 已存入 playback_config.json，无需再写
python shared\scripts\play_trial.py --task pairwise --participant P01

# 4) 排序任务（两轮）
python shared\scripts\play_trial.py --task ranking --participant P01

# 5) 主观数据锁定后，再跑模型（保持盲法）
python iso532_1\src\run_stimuli_532_1.py
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
python shared\scripts\merge_model_values.py
python shared\scripts\analyze.py
```

## 已完成的校验

- ISO 532-1：24/24 个标准信号通过（判据见标准 5.1/6.1）。`iso532_1/results/verification/verify_532_1.md`
- ISO 532-3：38/38 通过（Annex B 25 个对照 Table B.1、Annex C 13 个纯音对照 C.1）。`iso532_3/results/verification/verify_532_3.md`

## 注意

- 532-1 的 exe 只接受只含 `fmt `+`data` 两个块的 WAV（本仓库脚本都会这样写）。
- 532-3 用 `matlab -batch` 调用，要求 `matlab` 在本机 PATH 上（装 MATLAB 时默认会加）；否则把命令里的 `matlab` 换成本机的 `matlab.exe` 全路径即可。
- 532-3 的 `tv2018.m` 含 `addpath(genpath(pwd))`，必须在 `iso532_3/standards/ISO_532-3/` 下运行。
- 听音用 `--gain-db` 只改变播放电平，不影响模型输入（模型永远用母带的 Pa 值）。
- Windows 终端若中文显示乱码，先执行 `chcp 65001`（脚本按 UTF-8 输出）。
