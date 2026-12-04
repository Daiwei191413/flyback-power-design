# 功率级计算

## 1. 母线与输入级

AC 加全波整流和储能电容时，以高线 RMS、规格容差与桥压降估算母线波峰。下式用常功率近似计算低线母线谷值。用最低有效电容、最低线频和相应持续负载，明确整流再充电间隔假设。

```text
Pin = Pout / eta
Vpk_high ≈ sqrt(2) * Vac_max - Vbridge_at_high_line
Vpk_low ≈ sqrt(2) * Vac_min - Vbridge_at_low_line
Vvalley_low ≈ sqrt(Vpk_low² - 2 * Pin * t_discharge / Cbulk)
Cbulk_hold ≥ 2 * Pin * t_hold / (Vstart² - Vend²)
```

`t_discharge` 是两次补能之间的放电时间。保持时间单独用断电瞬间的最低保证初值 `Vstart` 和仍可满足输出的最低电压 `Vend`。根号内不为正时只能说明假设下储能不足，需调整容量或重估补能波形。DC 输入使用电源和线缆压降、公差下的实际母线。结合整流器脉冲电流、输入电容纹波、安全器件额定值、上电相位、热重启和 IFSM 波形/能量检查浪涌。

## 2. 定频工作点

下式用于单开关、单等效输出、稳态每周期工作的初算。原边母线为 `V`，原边感量 `Lp` 用 H，频率 `f` 用 Hz，`n = Np/Ns`，`Vor = n*(Vout+Vf)`。忽略导通压降、漏感与死区损耗，输入等效功率按 `P = Pout/eta`。用实际 Vf 和控制限值复核。副边电流由这个输入能量模型折算，未分配各处损耗，折算出的平均整流电流可能高于 Iout。用实测或已计入损耗且满足输出电流平衡的波形计算 Cout 纹波。不同整流方式、多个次级或同步整流需按实际电流分配修正。

```text
Db = Vor / (V + Vor)
I_boundary = V * Db / (Lp * f)
P_boundary = 0.5 * Lp * I_boundary² * f
Lp_boundary_for_load = (V * Db)² / (2 * f * P)
```

- **当 P < P_boundary，DCM**。先由能量关系得 `Ipk = sqrt(2*P/(Lp*f))`。导通比例 `D1 = Lp*Ipk*f/V`，退磁比例 `D2 = Lp*Ipk*f/Vor`，空闲比例 `D3 = 1−D1−D2`。原边 RMS 为 `Ipk*sqrt(D1/3)`，副边 RMS 为 `n*Ipk*sqrt(D2/3)`。
- **当 P ≈ P_boundary，BCM**。磁化电流刚好归零，余量极小。按 Lp、频率、效率、母线谷值和匝比公差判断哪些工况可能跨界。
- **当 P > P_boundary，CCM**。导通比例为 `Db`，余段副边导通，`ΔI = I_boundary`，`Iavg_on = P/(V*Db)`，`Ipk = Iavg_on+ΔI/2`，`Ivalley = Iavg_on−ΔI/2`。梯形段的均方值为 `(Ipk² + Ipk*Ivalley + Ivalley²)/3`。原、副边 RMS 分别乘相应时间占比后开根号，副边再乘 n。

用目标电压和桥压降找母线范围，在各角点算工作点，再和实际 IC 的 Dmax、最小关断时间、带温度的限流阈值对照。同一设计可以低线满载 CCM、高线轻载 DCM。相同输出在固定母线和定频下，若计划让 DCM 留出 `x` 的空闲时间，可用 `Lp_target = (1−x)² * Lp_boundary_for_load` 初选，继续校核峰值和频率容差。增大 n 会提高 Vor 和 Db。反射电压、器件耐压和峰值电流要迭代求解。

**逆向限流估算。** 先取得带载方向的限流保证值 `Ilim` 与允许的实际最大导通比例 `Dcap`。若 `Dcap < Db`，工作点达不到临界，峰值上界取 `min(Ilim, V*Dcap/(Lp*f))`，代入 DCM 能量式。若 `Dcap ≥ Db` 且 `Ilim ≤ I_boundary`，仍用 DCM 能量式。其余情况下，理想 CCM 上限为 `V*Db*(Ilim−I_boundary/2)`。各点乘该点效率后还需核对热、磁件、保护和控制器的过载时序。频率或有效脉冲数改变、占空比受限、关断过冲、限流档位切换时，不能由这个式子推出跨输入恒功率。

**QR 与跳周期。** QR 初估关注单次充磁、退磁与谷底等待，`Tcycle = ton + tdemag + twait`。DCM 脉冲能量与有效脉冲频率共同决定平均功率。读控制器的谷底选择、时间限值、频率钳位与轻载策略，按工况重建；跳周期或突发包络还会影响低频纹波与音频噪声。

## 3. 变压器与辅助供电

- 按实际磁芯、骨架、材料、温度和气隙数据选择 Ae 与有效窗口。首轮可用 `sum(Nw*Iw_rms/Jw) ≤ Ku*Aw` 检查窗口量级，绕制检查再计入绝缘、线径外皮、边距、出线与层间空间。
- 原边峰值磁通密度一阶估算为 `Bpk ≈ Lp*Ipk/(Np*Ae)`，使用 H、A、m²。设计取低线、过载或其他最坏峰值并结合磁芯温度和剩磁风险。CCM 摆幅取 `ΔB ≈ Lp*ΔI/(Np*Ae)`，峰值与摆幅都要核对。由 `AL_target = Lp/Np²` 对照磁芯带气隙的 AL、温变与公差；简单气隙式只作初估，量产以供应商工艺与抽样为准。
- 匝数取整后回算实际 Vor。按副边整流时段的匝比估算 Vaux，按负载、耦合、压降和芯片 VCC 范围复核。高压自供电、带分流钳位和常规辅助供电的整定条件不同。
- 铜损用各绕组 RMS 和实际 AC 电阻估算，考虑集肤、邻近效应及温升。按厂家材料的损耗曲线和磁通波形评估磁损；测试记录注明变压器感量、漏感的测试频率、激励与其他绕组的开短路条件。

## 复算

在技能文件夹内运行，Windows 也可用已安装的 `py -3` 代替 `python`。未知匝比时省略 `--turns-ratio`，脚本仍给原边和模式。

```text
python scripts/flyback_check.py point --bus-v 373 --reflected-v 100 --lp-uh 550 --frequency-khz 100 --output-w 90 --efficiency 0.85
```

该用例应为 CCM，负载在 373 V 时推出的临界电感约 293.66 µH，原边峰值约 2.06 A。再将 `--lp-uh` 改为 200，得到 DCM，正的 `d_idle` 可用于检查是否留有退磁余量。

原厂参考：[TI《Designing a DCM Flyback Converter》](https://www.ti.com/document-viewer/lit/html/SSZTCW6)、[TI《How to Approach a Power-Supply Design – Part 6》](https://www.ti.com/document-viewer/lit/html/SLVAFK6)。
