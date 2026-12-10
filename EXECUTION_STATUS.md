# 执行状态（2026-12-05）

依据：`实验计划_ISO532-1_vs_ISO532-3.md`。
本文件记录"不需要实验室即可完成"的部分目前做到哪一步、结果如何、以及后续在实验室要做什么。
所有路径均相对 `TimeVaryingLoudness_compare/`。

---

## 1. 总览

| 阶段 | 状态 | 说明 |
| --- | --- | --- |
| 一、获取源码与输入规范 | ✅ 完成 | 两份官方包已下载、解压、校验 SHA256 |
| 二、实现校验 | ✅ **532-1：24/24；532-3：38/38** | 见 §2.3、§2.4 |
| 三、感知实验（计算部分） | ✅ 刺激 + 脚本 + 校准模板完成 | 听音与校准需在实验室做 |
| 四、模型计算 | 🟡 脚本已就绪，**按计划留到主观数据锁定后执行** | 见 §4 |
| 五、统计分析与报告 | 🟡 分析脚本已就绪并用合成数据跑通 | 等真实数据 |

---

## 2. 已完成（不需要实验室）

### 2.1 目录与官方包

```
iso532_1/standards/ISO_532-1/   官方包解压（Annex A.4 源码 / B 测试信号+xlsx / C exe）
iso532_3/standards/ISO_532-3/   官方包解压（tv2018.m / TVL 2018/ / code for tables/）
```

| 文件 | SHA256 |
| --- | --- |
| `iso532_1/standards/iso532-1.zip` | `D17B2C6D66A28550ED145C3E1AE5AF6EE5917B90E584358285686B1FC61EDCA7` |
| `iso532_3/standards/iso532-3.zip` | `8653FDEFC7C638ACA50139D0283D7DAF9B88C410BC920ACF97924EACBDA8B1BF` |

`Annex C/ISO_532-1.xxx` 已按 Readme 改名为 `ISO_532-1.exe`（GUI 同样处理）。

### 2.2 ISO 532-1 跑通

- 预编译 exe 可直接运行（Win11 x64）。
- 稳态 1 kHz 60 dB：**4.0257 sone / 60.09 phon**（参考 4.0192 / 60.07）。
- 时变 1 kHz 10 ms 脉冲：**Nmax 4.3063 / N5 0.7602**（参考 4.2998 / 0.7449）。
- 32-bit float「Pa」输入已验证：自造 1 kHz 60 dB 正弦 → **4.01 sone / 60.0 phon**。
- 标准正文锚点（Annex C）：1 kHz 40 dB → **1.00 sone / 40.0 phon**（完全一致）。

### 2.3 ISO 532-1 全量校验：24/24 通过

产出：`iso532_1/results/verification/verify_532_1.md`（+ `.csv`、`.log`）。

- Annex B.3 稳态 4 个：总响度偏差 ≤ 0.02 sone；特征响度最大偏差 ≤ 0.006 sone/Bark。
- Annex B.4/B.5 时变 20 个：Nmax 偏差 ≤ 0.2%；N(t) 全曲线 **0% 采样点超出 5% 容差**，0 点超出 10% 容差（±2 ms 对齐）。
- N5 仅作参考：exe 输出的 N5 含首尾静音，参考 xlsx 的 N5 不含；两个脉冲信号（TS12/TS13）相差约 5%，属实现细节，不影响标准定义的符合性判据（N(t) 曲线）。

### 2.4 ISO 532-3 跑通 + 批量校验：38/38 通过

- Matlab 参考实现 `tv2018` 可用；官方例 1k100ms 正常出数。
- 为提速写了并行版 `iso532_3/src/tv2018p.m`（仅把逐帧瞬时特征响度循环改 parfor），**与官方实现逐点完全相同**（`dL = dST = dLT = 0`），1 s 信号由 47.7 s 降到 11.7 s。
- 批量脚本 `iso532_3/src/run_532_3.m` 跑完 25 个 Annex B 信号 + 13 个 Annex C 纯音（含断点续跑与 `results/models/summary_532_3.csv`）。
- **Annex B：25/25 全部通过**（|ΔN| ≤ 0.05 sone，|Δphon| ≤ 0.04）。示例：

| 信号 | 实测 L_max | Table B.1 |
| --- | --- | --- |
| TS01 1 kHz 94 dB | 41.583 | 41.6 |
| TS03 1 kHz 60 dB | 4.155 | 4.15 |
| TS16 电吹风 | 42.797 | 42.8 |
| TS25 喷漆罐 | 6.326 | 6.33 |

- **Annex C：13/13 全部通过**（|ΔN| ≤ 0.046 sone，|Δphon| ≤ 0.03；1 kHz 40 dB 恰好 1.000 sone）。
- **Annex C 的电平约定比 Annex B 低 6 dB**：实测 `C1_1 40 dB.wav` 峰值 = 0.002 = 10^((40−94)/20)，即满刻度正弦 = **94 dB SPL**（Annex B 为 100）。首次按 `dBMax=100` 计算时 13 个纯音整体偏高约 1.5 倍；改为 `dBMax=94` 后全部吻合。这是标准包内部的一个坑，已写入计划 §4.2/§5.2 与本文 §5 第 8 条。

### 2.5 刺激与两套模型输入（已生成）

`shared/scripts/make_stimuli.py` → **6 个彼此不同**的现实复杂时变声音（不是电平副本）：

| 文件名 | 声源 | 类别 | 来源（ISO 532-1 Annex B.5） | 时长 | 峰值 SPL | 峰均比 |
| --- | --- | --- | --- | --- | --- | --- |
| `TS14_propeller` | 螺旋桨飞机 | 低频 / 慢调制 | TS14 | 2.0 s | 67.2 | 7.2 dB |
| `TS16_hairdryer` | 电吹风 | 稳态宽带 | TS16 | 2.0 s | 73.1 | 13.1 dB |
| `TS19_doorcreak` | 门吱呀声 | 音调性 / 慢变化 | TS19 | 2.0 s | 74.8 | 14.8 dB |
| `TS20_coins` | 摇晃硬币 | 不规则宽带瞬态 | TS20 | 2.0 s | 81.1 | 21.1 dB |
| `TS21_jackhammer` | 液压破碎锤 | 周期性低频冲击 | TS21 | 2.0 s | 80.8 | 20.8 dB |
| `TS23_typewriter` | 电动打字机 | 快速高频瞬态 | TS23 | 2.0 s | 84.7 | 24.7 dB |

（全部等 RMS 60 dB SPL；15 对两两比较因此全部是不同声音之间的比较。）

产物：

- 母带（48 kHz / 单声道 / float / **数值单位为 Pa**）：`shared/stimuli/master/*.wav`
- 532-1 输入（同上，float = Pa）：`iso532_1/stimuli/in_532_1/*.wav`
- 532-3 输入（32 kHz / 双声道 / 24-bit，满刻度正弦 = 100 dB SPL）：`iso532_3/stimuli/in_532_3/*.wav`
- 清单（窗口位置、RMS、峰值、峰均比、路径）：`shared/stimuli/stimuli_manifest.csv`
- **输入合规性检查**：`shared/scripts/check_inputs.py` → `shared/analysis/input_compliance.md`（532-1 的 10 项、532-3 的 8 项均 6/6 通过；处理时去掉了源录音残留的直流偏移）

> 时长从原计划的 3.0 s 改为 **2.0 s**：一是所选 6 个声音里最短的原始文件为 2.55 s（打字机），2.0 s 窗口留出足够边距；二是 2.0 s 仍满足 532-3 的"≤ 5 s"；三是 20 ms 斜坡（而非 100 ms）避免削掉冲击类刺激的起始瞬态。

**两包同名信号的一致性（已实测确认）**

532-1 包 Annex B.5 与 532-3 包 `code for tables/sounds Annex B/` 中的同一段录音，把 532-1 的 48 kHz 版本重采样到 32 kHz 后逐点相关：

| 刺激 | 两包时长 | 最大归一化互相关 | 时延 |
| --- | --- | --- | --- |
| TS14 螺旋桨 | 13.15 s | 0.99997 | 0 样本 |
| TS16 电吹风 | 4.11 s | 0.992 | 0 样本 |
| TS19 门吱呀 | 2.60 s | 0.999 | 0 样本 |
| TS20 摇晃硬币 | 2.60 s | 0.853 | 0 样本 |
| TS21 破碎锤 | 2.60 s | 0.946 | 0 样本 |
| TS23 打字机 | 2.55 s | 0.931 | 0 样本 |

结论：两包是同一批录音、零时延。互相关随瞬态强度下降（硬币 0.853 最低），因为脉冲信号的能量大量分布在 16 kHz 以上，48→32 kHz 重采样会削掉这部分；两个模型都只用到 15 kHz 以下，因此不影响计算。仍以 532-1 的 48 kHz 版本作为唯一母带、再派生 532-3 输入。

### 2.6 实验与分析脚本（已就绪并测试）

| 脚本 | 作用 | 状态 |
| --- | --- | --- |
| `shared/scripts/play_trial.py` | 校准 / 两两比较 / 排序三种模式，键盘作答，自动写 CSV | `--dry-run` 已跑通 60 试次（`--reps 2`）流程与 CSV；`--list-devices`、`--task calibration` 可用 |
| `shared/scripts/analyze.py` | Bradley-Terry 主观尺度 + 模型一致性（Spearman/Kendall/配对一致率）+ bootstrap CI + 图 | `--demo` 与真实 CSV 均已跑通 |
| `shared/scripts/merge_model_values.py` | 合并两模型单值表 | 就绪 |
| `iso532_1/src/run_stimuli_532_1.py` | 6 个刺激的 N5/Nmax/能量平均/立方平均 | 就绪（未跑，见 §4） |
| `iso532_3/src/run_stimuli_532_3.m` | 6 个刺激的 LTmax/STmax/强度类平均 | 就绪（未跑） |
| `iso532_1/src/run_532_1.py` / `verify_532_1.py` | 532-1 批量运行与校验 | ✅ 已用 |
| `iso532_3/src/run_532_3.m` / `verify_532_3.py` | 532-3 批量运行与校验 | run 已用；verify 待批量结束 |

`shared/data/calibration.md`：**已完成的**校准记录（整链 60.27 dB SPL；耳机厂家资料与灵敏度换算；532-3 传递函数取 `ff` 的依据与局限；待补项）。

### 2.7 主观数据质量检查（2 人 × 2 任务，已完成）

| 检查项 | 结果 |
| --- | --- |
| 行数 | 两两比较 120（p01/p02 各 60 = 15 对 × AB/BA × 2 reps）；排序 24（各 2 轮 × 6） |
| 试次/分组 | `trial` 1–60 唯一，`block` = ⌊(trial−1)/10⌋+1 全对，每组 10 试次 |
| 配对平衡 | 每个 `pair_id` 4 次判定，AB 2 次 / BA 2 次，顺序标签与刺激内部序号一致 |
| 重复/越界 | 无重复行；`stim_x ≠ stim_y`；6 个刺激全在集合内；无缺失 |
| 排序 | 每轮 `rank` 恰为 1–6 的排列，`order_shown` 轮内一致且为 6 个刺激的排列，两轮呈现顺序不同（已排除固定位置效应） |
| 内部一致性 | BT 尺度 vs 排序 Spearman ρ = 0.986（p01、p02 均）；p01 两轮排序 ρ = 0.943 |

两处**非结构性**数据特征（不影响分析，记录备查）：

1. p02 有 5 个试次 `rt_ms` ≤ 1 ms —— 作答键在播放/停顿期间就被按下并留在 Windows 控制台输入缓冲区，提示出现时被立刻读出（详见 §5 第 9 条）。这 5 个答案本身与 p02 自身尺度一致，可用；只是反应时无意义。`analyze.py` 不使用 `rt_ms`，故不进入任何统计。
2. p02 使用"3 = 差不多"15 次（p01 仅 1 次），且 15 次全部出现在重听（`replay=1`）之后 —— 属"重听后仍难分 → 判为相近"的策略。6 个刺激等 RMS（60 dB SPL），相近对判"差不多"合理（如 TS21/TS23、TS16/TS19）；其中 3 次是 TS20_coins 与明显更轻的声音判等，与其自身排序尺度不符，属个别噪声，BT 中按 0.5 计权影响有限。

---

## 3. 待你在实验室完成

1. **声学校准**（约 20 min）
   - `python shared/scripts/play_trial.py --list-devices` 找到输出设备编号；
   - `python shared/scripts/play_trial.py --task calibration --device <编号> --gain-db <增益>`；
   - 用声级计/人工耳测耳道处 SPL，调系统音量使读数 = 60.0 dB SPL；
   - 把结果填进 `shared/data/calibration.md`（含 532-3 的 ff/df/ed 选择依据）。
   - 没有测量设备：固定音量，记录"名义电平"，并在报告中声明绝对 SPL 未知。
2. **两名组员互测**（一人主试、一人被试，然后交换）；自述听力正常、无耳科病史。每人 `--reps 2`（60 试次）。
3. **正式听音**（每人约 10–12 min）
   - 两两比较：`python shared/scripts/play_trial.py --task pairwise --participant P01 --device <编号> --gain-db <增益>`
   - 排序：`python shared/scripts/play_trial.py --task ranking --participant P01 ...`
   - 数据自动追加到 `shared/data/task_pairwise.csv` / `task_ranking.csv`。
4. **数据锁定后**再跑模型（保持盲法）：
   ```powershell
   python iso532_1\src\run_stimuli_532_1.py
   matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
   python shared\scripts\merge_model_values.py
   python shared\scripts\analyze.py
   ```
5. 报告撰写（`report/`）。

---

## 4. 为什么模型计算先不跑

计划 §6.4 约定"先收主观数据、后算模型"，以避免确认偏误。因此：

- 6 个实验刺激的模型结果**尚未计算**（脚本已就绪）；
- 已计算的只有**标准测试信号**（校验用途），不涉及实验刺激的主观预期。

若时间紧张，可以提前跑，但必须在报告中说明盲法未严格执行。

---

## 5. 关键发现与坑（写报告/复现时直接用）

1. **532-1 的 exe 只认最小 WAV 头**：libsndfile/scipy 写出的文件若含 `fact`、`PEAK` 块会报 `invalid header`。本仓库所有 WAV 由 `wavio.py` / `make_stimuli.py` 手写 44 字节头（fmt+data）。
2. **532-1 浮点输入的数值单位是 Pa**，不是归一化波形；0 dBFS 相当于 100 dB SPL（满刻度正弦）。
3. **532-3 的 `dBMax` 是"满刻度正弦的 RMS SPL"**；包内测试信号对应 100，故派生输入按 `p / (20e-6·10^5·√2)` 缩放。
4. **`tv2018.m` 含 `addpath(genpath(pwd))`**：必须在 `iso532_3/standards/ISO_532-3/` 下运行，不能在项目根目录跑（否则把 `iso532_1/` 也加进 MATLAB 路径）。
5. **532-3 包内 Annex B 信号时长与正文不符**（正文说 5 s，实测 10–15 s），且 `Testsignal1` 是单声道；以包内文件为准并记录。
6. **`AnnexB.m` 对所有信号都用 `ff_32000.mat`**，但 Table B.1 注明信号 15 为扩散场；本次批量对 TS15 改用 `df_32000.mat`。
7. **N5 的"含静音/不含静音"差异**：exe 的 N5 含首尾静音，标准参考值不含；脉冲信号上差约 5%。标准的符合性判据是 N(t) 曲线，不是 N5。
8. **532-3 的 Annex B 与 Annex C 用了不同的电平约定**：Annex B 文件满刻度正弦 = 100 dB SPL（`dBMax = 100`）；Annex C 纯音文件 = 94 dB SPL（`dBMax = 94`）。用错会整体偏 6 dB（约 1.5 倍 sone）。
8. **并行版与官方版逐点一致**（dL=dST=dLT=0），报告里要声明"仅并行化逐帧循环，未改动算法"。
9. **Windows 控制台的按键会排队**：`sd.play(blocking=True)` 期间控制台不读键盘，按下的键留在输入缓冲区，提示一出现就被 `msvcrt.getwch()` 立刻取走 —— 表现为 `rt_ms = 0`、且答案其实是播放中随手按的。`wait_key()` 现在在打印提示后先清空缓冲区（`while msvcrt.kbhit(): msvcrt.getwch()`），历史数据里 p02 的 5 个 `rt ≤ 1 ms` 试次即此现象。

---

## 6. 目录现状（相对路径）

```
iso532_1/
  standards/ISO_532-1/        官方包（含已改名的 ISO_532-1.exe）
  src/                        run_532_1.py, verify_532_1.py, run_stimuli_532_1.py, wavio.py
  stimuli/in_532_1/           6 个输入（float Pa）
  work/                       各信号运行目录（含锚点 anchor_1k40）
  results/models/             25 个信号的 Loudness.csv / SpecLoudness.csv / run.json
  results/verification/       verify_532_1.md/.csv/.log
iso532_3/
  standards/ISO_532-3/        官方包（tv2018.m 等）
  src/                        tv2018p.m, FilteredSignal...P.m, run_532_3.m, verify_532_3.py, run_stimuli_532_3.m
  stimuli/in_532_3/           6 个输入（32 kHz 双声道 24-bit）
  work/                       各信号运行目录 + check_equivalence/
  results/models/             result.mat / loudness.csv / summary_532_3.csv
  results/verification/       verify_532_3.md/.csv（38/38）
shared/
  stimuli/master/             6 个母带（float Pa）
  stimuli/stimuli_manifest.csv
  scripts/                    make_stimuli.py, play_trial.py, analyze.py, merge_model_values.py
  data/                       calibration.md（已填）；听音 CSV（不入 git）
  analysis/                   （空；模型值与统计结果将写入）
report/                       待写
```
