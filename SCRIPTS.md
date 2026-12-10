# 脚本清单与用法

所有命令都在 `TimeVaryingLoudness_compare/` 下执行。Python 为 `C:\Python314\python.exe`（PATH 上的 `python`），MATLAB 为 `matlab`（需在 PATH 上；否则换成 `matlab.exe` 全路径）。

---

## 一、刺激与输入（`shared/scripts/`）

### `make_stimuli.py`

生成 6 个实验刺激和两套模型输入。

```powershell
python shared\scripts\make_stimuli.py
```

- 输入：`iso532_1/standards/ISO_532-1/Annex B.5/` 的 TS14/16/19/20/21/23
- 输出：
  - `shared/stimuli/master/*.wav`（48 kHz / 单声道 / float / **Pa**，母带）
  - `iso532_1/stimuli/in_532_1/*.wav`（与母带逐字节相同）
  - `iso532_3/stimuli/in_532_3/*.wav`（32 kHz / 双声道 / 24-bit，满刻度正弦 = 100 dB SPL）
  - `shared/stimuli/stimuli_manifest.csv`
- 可复现：窗口选择、20 ms 斜坡、去直流、等 RMS 60 dB 都在脚本里

### `check_inputs.py`

逐项检查 18 个输入文件是否满足两标准的文件级要求。

```powershell
python shared\scripts\check_inputs.py
```

- 输出：`shared/analysis/input_compliance.md`（532-1 10 项、532-3 8 项，各项 6/6）
- 检查内容：采样率、声道、编码、WAV 块结构、RMS 与标称偏差、削波、直流、diotic、余量

### `fig_stimuli.py`

```powershell
python shared\scripts\fig_stimuli.py
```

- 输出：`shared/analysis/fig_stimuli.png`（6 个刺激的波形 + 20 ms RMS 包络）

---

## 二、听音实验（`shared/scripts/play_trial.py`）

```powershell
python shared\scripts\play_trial.py --list-devices
python shared\scripts\play_trial.py --task calibration --device 4 --gain-db 0
python shared\scripts\play_trial.py --task pairwise --participant P01 --device 4 --gain-db 0
python shared\scripts\play_trial.py --task ranking  --participant P01 --device 4 --gain-db 0
```

| 参数 | 说明 | 默认 |
| --- | --- | --- |
| `--task` | `calibration` / `pairwise` / `ranking` | `pairwise` |
| `--participant` | 被试编号（P01、P02） | `P00` |
| `--session` | 场次编号 | `1` |
| `--gain-db` | 数字增益（只影响播放电平，不影响模型输入） | `0` |
| `--device` | 输出设备编号（`--list-devices` 查；**填整数**，如 `4`）或名称子串 | 配置/系统默认 |
| `--reps` | 整套 30 个顺序试次重复几遍；2 → 60 试次 | `2` |
| `--seed` | 试次随机种子 | `20261205` |
| `--cal-seconds` / `--cal-repeat` | 校准音时长 / 播放次数 | `5.0` / `3` |
| `--dry-run` | 不放音、随机作答，写 `_selftest_*.csv` | 关 |
| `--list-devices` | 列出输出设备：编号、最大输出声道、默认采样率、**48 kHz / 44.1 kHz 是否可播**、宿主 API、名称 | — |

输出：

- `shared/data/listening_trials.csv`（列：timestamp, participant, session, trial, block, pair_id, stim_x, stim_y, order, choice, rt_ms, replay, is_repeat）
- `shared/data/ranking_task.csv`（列：timestamp, participant, session, round, stimulus, rank, order_shown）

注意：

- 按键 `1` = 第一个更响，`2` = 第二个更响，`3` = 差不多，`r` = 重听一次，`q` = 退出并保存。
- 屏幕只显示"第一个/第二个声音""第 1~6 个声音"，不显示声源与电平。
- 数据是**追加**写入；同一被试不要重复跑同一场（会重复记录）。
- **设备编号**：同一副耳机在列表里会出现多次（MME / DirectSound / WASAPI / WDM-KS）。`--device` 填**整数序号**，脚本会当索引传给 sounddevice（写名称只做子串匹配，同名设备多时不可靠）。建议优先选 **Windows WASAPI** 那条（默认 48 kHz，不会隐藏重采样）；MME 那条可用但可能被系统重采样到 44.1 kHz。
- `--list-devices` 的 `48k` / `44k` 列：`yes` = 可直接单声道播放；`2ch` = 只能双声道（脚本会自动复制成双声道）；`no` = 不支持或设备被独占。换成其它声卡时先看这一列。
- **播放配置**：`--task calibration` 结束时会自动把 `device` 与 `gain_db` 写入 `shared/data/playback_config.json`；之后的 `pairwise` / `ranking` 不写这两个参数也会自动沿用。校准后如果想换设备/增益，必须**重新校准**（目标读数仍是 60.0 dB SPL）。`--no-save-config` 可关闭自动保存。

---

## 三、ISO 532-1（`iso532_1/src/`）

### `run_532_1.py` — 跑官方测试信号

```powershell
python iso532_1\src\run_532_1.py            # 全部 24 个
python iso532_1\src\run_532_1.py TS03 TS10  # 指定
```

- 输入：`iso532_1/standards/ISO_532-1/Annex B.3~B.5` 的 wav（48 kHz/16-bit/单声道）+ 校准文件
- 输出：`iso532_1/results/models/<NAME>/{loudness.csv, specloudness.csv, run.json}` 与 `summary_532_1.csv`
- 每个信号在 `iso532_1/work/<NAME>/` 里独立运行（exe 输出落在当前目录）

### `verify_532_1.py` — 与官方 xlsx 比对

```powershell
python iso532_1\src\verify_532_1.py
```

- 输出：`iso532_1/results/verification/verify_532_1.md`（+ `.csv`）
- 判据：5.1/6.1 的 max(5%, 0.1 sone)，N(t) 全曲线 ±2 ms 容差、最多 1% 点放宽
- 附带 Annex C 锚点检查（1 kHz 40 dB → 1.00 sone）

### `run_stimuli_532_1.py` — 6 个实验刺激的单值响度

```powershell
python iso532_1\src\run_stimuli_532_1.py
```

- 输入：`iso532_1/stimuli/in_532_1/*.wav`
- 输出：`shared/analysis/model_single_values_532_1.csv`（N5 / Nmax / N_energy / N_cubic）
- **等主观数据锁定后再跑**（保持盲法）

### `wavio.py`

内部工具（最小 WAV 写入/信息），不被单独调用；532-1 的 exe 只接受 `fmt `+`data` 两个块，所以不能用 libsndfile 直接写。

---

## 四、ISO 532-3（`iso532_3/src/`）

MATLAB 命令统一形式：

```powershell
matlab -batch "addpath('iso532_3\src'); <函数调用>"
```

### `run_532_3.m` — 跑官方测试信号

```powershell
matlab -batch "addpath('iso532_3\src'); run_532_3"          # 25 个 Annex B + 13 个 Annex C
matlab -batch "addpath('iso532_3\src'); run_532_3('annexB')"
matlab -batch "addpath('iso532_3\src'); run_532_3('annexC')"
```

- 输出：`iso532_3/results/models/<NAME>/{result.mat, loudness.csv}` 与 `summary_532_3.csv`
- Annex B 用 `dBMax=100`；Annex C 用 `dBMax=94`（两套文件电平约定不同，见计划 §5.2）
- 断点续跑：已有 `result.mat` 的信号会跳过

### `verify_532_3.py` — 与 Table B.1 / Annex C 比对

```powershell
python iso532_3\src\verify_532_3.py
```

- 输出：`iso532_3/results/verification/verify_532_3.md`（+ `.csv`）
- 自定阈值：|ΔN| ≤ max(5%, 0.1 sone)、|Δphon| ≤ max(2%, 0.5 phon)（Annex B/C 为资料性，标准未给容差）

### `run_stimuli_532_3.m` — 6 个实验刺激的单值响度

```powershell
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
```

- 输入：`iso532_3/stimuli/in_532_3/*.wav`（`dBMax=100`，`ff_32000.mat`）
- 输出：`shared/analysis/model_single_values_532_3.csv`（LTmax / STmax / LTmean_e）与 `stim_<name>_532_3.mat`
- 同样**等主观数据锁定后再跑**

### `tv2018p.m` / `FilteredSignal2MonauralInstantaneousSpecificLoudnessP.m`

官方 `tv2018.m` 的并行版（只把逐帧循环改成 parfor，去掉画图/写 txt）。与官方版**逐点相同**（`dL=dST=dLT=0`），1 s 信号 47.7 s → 11.7 s。函数签名：

```matlab
[L, ST, LT, instL, instR] = tv2018p(filename, dBMax, filterName)
```

`filterName`：`ff_32000.mat`（自由场）/ `df_32000.mat`（扩散场）/ `ed_32000.mat`（仅中耳）。

---

## 五、合并与分析（`shared/scripts/`）

### `merge_model_values.py`

```powershell
python shared\scripts\merge_model_values.py
```

- 合并 `model_single_values_532_1.csv` 与 `..._532_3.csv` → `shared/analysis/model_single_values.csv`

### `analyze.py`

```powershell
python shared\scripts\analyze.py
python shared\scripts\analyze.py --demo            # 合成数据自测
python shared\scripts\analyze.py --bootstrap-unit trial   # 强制按试次重抽样
```

- 输入：`shared/data/listening_trials.csv`、`shared/data/ranking_task.csv`、`shared/analysis/model_single_values.csv`
- 输出：`shared/analysis/analysis.md`、`bt_scale.csv`、`pairwise_agreement.csv`、`fig_bt_scale.png`
- 内容：Bradley-Terry 主观尺度（含 95% CI）、分人尺度、两听者一致性、模型配对一致率 / Spearman / Kendall
- 2 人设计下 bootstrap 自动按**试次**重抽样（`--bootstrap-unit auto`）

---

## 六、典型运行顺序

```powershell
# 一次性：生成刺激 + 合规检查
python shared\scripts\make_stimuli.py
python shared\scripts\check_inputs.py

# 实验室：校准 → 两名被试各一场
python shared\scripts\play_trial.py --list-devices
python shared\scripts\play_trial.py --task calibration --device 4 --gain-db 0
python shared\scripts\play_trial.py --task pairwise --participant P01 --device 4 --gain-db 0
python shared\scripts\play_trial.py --task ranking  --participant P01 --device 4 --gain-db 0
python shared\scripts\play_trial.py --task pairwise --participant P02 --device 4 --gain-db 0
python shared\scripts\play_trial.py --task ranking  --participant P02 --device 4 --gain-db 0

# 数据锁定后：模型 → 合并 → 分析
python iso532_1\src\run_stimuli_532_1.py
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
python shared\scripts\merge_model_values.py
python shared\scripts\analyze.py
```

校验（实现验证）只在需要复查时跑：

```powershell
python iso532_1\src\run_532_1.py
python iso532_1\src\verify_532_1.py
matlab -batch "addpath('iso532_3\src'); run_532_3"
python iso532_3\src\verify_532_3.py
```
