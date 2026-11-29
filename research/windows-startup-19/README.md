# Windows SSD 启动优化：19 项保留设计

本分支保存 2026-10 的 19 项启动优化及其单独实测记录，基于原实验的
Electron 版本，不是向最新 main 移植。H1、H2 沿用已有提交，其余 17 项
各有一个独立提交。Chromium / Node / libuv / Ada 的实现以 Electron
依赖补丁形式进入 `patches/chromium` / `patches/node`，并登记在 `.patches`。
Windows EXE / DLL 拆分和后台预读为既有父提交。

## 结果与边界

- 历史完整 H31 对原始基线的两次独立 READY P50 复验缩短约 41.53%–41.62%；
  50% 目标未达成。各项收益不能相加。
- 下表来自“原始基线＋仅一项”对照。每版 5 次预热＋10 次正式，19 项共
  570 次有效计划启动（380 次正式）。所有 19 项历史功能门禁通过。
- READY P50 本批区间支持更快的是 H1、H9、H13；其余项收益仍不确定。
  P90 / 首帧百分比为点估计；负数表示点估计变慢，不等于确认回退。
- 每项只有一轮 10 对正式样本的同批对照；区间未经 19 项多重比较校正。
  H1 / H11 用冻结原始运行版仅替换 default_app.asar；原生项用匹配重建对照。
- 本次整理核对源码身份和补丁重放，没有重新编译或重新进行性能测量。
  `source-parity.json` 记录与冻结 H31 的规范化源码比对。
- GPU 断连修复为对照和候选共有的验证支持，独立提交，不计为优化收益。

| 设计 | 改动 | READY P50 | READY P90 | 首帧 P50 / P90 | P50 判断 | 实现提交 | 建议上游 |
|---|---|---:|---:|---:|---|---|---|
| [H1](single-design-patches/H1.patch) | 默认启动器按需获取 Electron API | +8.23% | +10.26% | +3.82% / +8.42% | 本批支持更快 | `8812cdf3e7` | electron/electron |
| [H2](single-design-patches/H2.patch) | 精简网络接口查询 | +2.85% | -1.14% | +1.27% / +0.79% | 收益不确定 | `93dc1922ef` | chromium/src |
| [H3](single-design-patches/H3.patch) | 字幕事件采用 agile 回调 | +2.99% | +2.30% | +1.31% / +4.03% | 收益不确定 | `12012dda4421` | chromium/src |
| [H4](single-design-patches/H4.patch) | 分离时钟与 libuv 子系统初始化 | -1.41% | -12.39% | +3.37% / +1.24% | 收益不确定 | `8b7afd34e83d` | libuv/libuv |
| [H5](single-design-patches/H5.patch) | 按需探测 TCP 能力 | +1.38% | -10.40% | +2.58% / +5.93% | 收益不确定 | `878533a4b53f` | libuv/libuv |
| [H6](single-design-patches/H6.patch) | 文字缩放事件采用 agile 回调 | -0.16% | -3.18% | -0.84% / -7.95% | 收益不确定 | `bf041d101767` | chromium/src |
| [H7](single-design-patches/H7.patch) | 共享只读 builtin 源码表 | -1.81% | -1.51% | +0.24% / -1.73% | 收益不确定 | `8b1d4b2e14fb` | electron/electron |
| [H8](single-design-patches/H8.patch) | 避免 util 命名空间枚举 | +0.44% | +1.11% | +2.66% / +2.89% | 收益不确定 | `127a3aa1408b` | electron/electron |
| [H9](single-design-patches/H9.patch) | fs.promises 辅助模块按需加载 | +2.33% | +4.03% | +2.90% / +2.91% | 本批支持更快 | `7b999796bdaa` | nodejs/node |
| [H10](single-design-patches/H10.patch) | child_process 首次加载时包装 | +1.82% | -10.24% | +1.35% / -1.18% | 收益不确定 | `09ea7548ec08` | electron/electron |
| [H11](single-design-patches/H11.patch) | 默认启动器避免无用 fs 导出 | +0.62% | +0.95% | +0.39% / -0.13% | 收益不确定 | `5e0340278c7c` | electron/electron |
| [H12](single-design-patches/H12.patch) | stdin / protocol / fetch 的 stream 按需加载 | +0.26% | -2.80% | -1.31% / +0.84% | 收益不确定 | `5cd0d272d4bc` | electron/electron |
| [H13](single-design-patches/H13.patch) | TSF 首个输入消费者前初始化 | +21.99% | +16.66% | +6.64% / +8.21% | 本批支持更快 | `f9adfec55b18` | chromium/src |
| [H16](single-design-patches/H16.patch) | 浏览器辅助绑定按需加载 | -2.09% | -18.20% | -1.04% / -4.86% | 收益不确定 | `fcf3a5c91118` | electron/electron |
| [H17](single-design-patches/H17.patch) | 命令行解析优先系统 API set | -3.19% | -5.43% | -1.87% / -3.74% | 收益不确定 | `481fc5e6a7b3` | electron/electron |
| [H23](single-design-patches/H23.patch) | 固定 Huffman 表编译期生成 | +0.82% | -5.37% | -0.96% / -1.89% | 收益不确定 | `6074e8cde79b` | ada-url/ada / ada-url/idna |
| [H24](single-design-patches/H24.patch) | 优先预读 .rdata | -0.10% | +22.63% | +1.44% / +6.60% | 收益不确定 | `3487b648c7d4` | electron/electron |
| [H30](single-design-patches/H30.patch) | 字体管理器按需构造 | -0.63% | -6.54% | -0.88% / -9.32% | 收益不确定 | `1b4af32f60a4` | chromium/src / electron/electron |
| [H31](single-design-patches/H31.patch) | 后台预热 CommonAppData 查询 | -0.01% | -0.64% | +0.87% / +1.16% | 收益不确定 | `e73a95b73c11` | electron/electron |

## 如何使用和检查

按本分支 `DEPS` 版本准备完整 Electron checkout，并通过 Electron 原有的
`script/git-import-patches` / patch 同步流程应用依赖补丁。单独克隆此仓库
不会自动包含 Chromium / Node 的完整源码。

`single-design-patches/` 是原始基线加一项的历史差分，路径以 Chromium
`src` 为根；它们用于审阅 / 独立复现，不应再次叠加到已经包含全部设计的分支。
H30 的生产 helper、GN 来源和已保存的独立单元测试随 Chromium 补丁一起保存。
H3、H5、H7 的已保存回归测试也随各自依赖补丁保存。

- [全部单项指标与近似区间](results.json)
- [19 项上游路线、可能性和补齐项](upstream-assessment.json)：评估日期
  2026-10-06，属于工程判断，没有逐项在最新上游重放，不能当作维护者承诺。
- [H1–H56 尝试与失败 / 停放记录](attempts.json)：保留历史分类和限制；
  停放 / 诊断 / 功能失败实验没有启用到生产补丁序列。
- [源代码身份与依赖重放核验](source-parity.json)

运行二进制、PDB、用户 profile、原始桌面 / 输入布局日志不放入仓库。
更新的内存优化实验及用户后来在其他工作区的改动不属于本次提交范围。
