# ClassCarry

[English](README.md) · [完整规格](docs/spec.md) · [故障修复](docs/REPAIR.md)

**课程表只说明上什么课；ClassCarry 会证明书包到底装不装得下。**

ClassCarry 是一个完全离线的命令行工具。你提供课程、每件物品重量、物品初始位置、
课前能否访问储物柜、放学后能否访问储物柜、作业需求，以及自己设定的书包重量上限；
它会计算精确的最轻搬运方案。如果约束冲突，它会明确说明“为什么不可行”，不会偷偷
漏掉教材，也不会把搜索超限误报成不可行。

它与普通“明天带什么”的清单不同：

- 家、书包、储物柜三个位置会跨天保留；
- 只能在课程表允许的时间交换储物柜物品；
- 每节课和每项作业都必须真的拿得到所需物品；
- 依次最小化峰值总重量、累计负重分数、搬动物品次数；
- 无账号、无云端、无联网、无运行时第三方依赖。

## 直接运行

先安装 [uv](https://docs.astral.sh/uv/)，然后：

    git clone https://github.com/KanadeK/classcarry.git
    cd classcarry
    uv sync --locked
    uv run classcarry validate examples/feasible-week.json
    uv run classcarry plan examples/feasible-week.json --output-dir out

成功后会生成：

- `out/plan.json`：机器可读的完整步骤和目标值；
- `out/transfers.csv`：可导入表格的软件安全搬运清单；
- `out/report.html`：无需服务器、无脚本的本地报告。

程序不会覆盖已有输出目录。

## 四个可验收示例

| 文件 | 预期 |
| --- | --- |
| [feasible-week.json](examples/feasible-week.json) | 五天完整方案，峰值 2,000 克，退出 0 |
| [over-limit.json](examples/over-limit.json) | 必需物品集合超重，退出 1 |
| [stranded-homework.json](examples/stranded-homework.json) | 作业夹被锁在学校，退出 1 |
| [invalid-unknown-item.json](examples/invalid-unknown-item.json) | 引用了未声明物品，退出 2 |

退出码 3 表示精确搜索超过 `--max-states`，结论是“尚未完成”，不是“不可行”。

## 安装发布版

v0.1.0 通过 GitHub Release 发布 wheel、源码包和示例 ZIP：

    uv tool install https://github.com/KanadeK/classcarry/releases/download/v0.1.0/classcarry-0.1.0-py3-none-any.whl
    classcarry --version

本版本不发布到 PyPI，避免文档给出并不存在的安装渠道。

## 开发验收

    uv run python scripts/check.py

这条命令会检查锁文件、格式、静态分析、严格类型、分支覆盖率、文档链接、真实示例、
依赖漏洞、wheel/sdist 内容、示例 ZIP，以及安装 wheel 后的实际运行。

遇到失败请从 [故障修复指南](docs/REPAIR.md) 的第一条失败命令开始处理。

## 边界

ClassCarry 不提供医疗建议，也不会替用户计算“安全重量”。`max_total_weight_g` 是用户
从软件之外自行确定的规划参数。产品差异与竞品抽样见
[调研记录](docs/COMPETITOR_SCAN.md)。

MIT License，详见 [LICENSE](LICENSE)。
