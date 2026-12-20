# LLM4DR 零样本课程复现

本仓库记录对论文 *Using LLMs in Generating Design Rationale for Software Architecture Decisions* 的部分可复制验证。实验范围是 RQ1 的零样本生成。样本按原数据来源比例固定为 24 题（Stack Overflow 12、GitHub issue 6、GitHub discussion 6）。本地运行 Mistral 7B Instruct v0.2 和 Llama 3 8B Instruct 的 Q4_K_M 权重，每题每模型使用三个固定整数种子，共 144 次历史运行。[论文](https://doi.org/10.1145/3785010) · [作者制品](https://github.com/Eric0052/LLM4DR)

## 查验已有实验

| 要核对的内容 | 入口 |
|---|---|
| 24 题的原始来源和顺序 | [样本清单](sample_24.csv) |
| 144 份历史回答、提示词、运行日志和参数 | [按题号打开原件](evidence/browse.md) · [机器可读索引](evidence/runs.csv) |
| 干净目录重跑与关键运行截图 | [运行记录及截图](evidence/README.md) |
| 环境、权重摘要和参数 | [实验环境](environment.md) |
| 生成和核验代码 | [样本提取](scripts/prepare_cases.py) · [单题](scripts/smoke.py) · [批量](scripts/run_batch.py) · [离线核验](scripts/verify_evidence.py) |

下载或克隆仓库后，在仓库根目录运行。Python 3.11 或以上即可，离线核验只用标准库。

```powershell
python scripts/verify_evidence.py
```

脚本校验仓库文件摘要，逐条检查 144 份历史原始回答及其配套日志、样本和种子是否齐全，并把两个模型的单题重跑与对应历史回答作字节对比。可用 `python -m unittest discover -s tests` 验证单题入口对非完整回答、异常退出和超时的处理。

## 重新生成回答

从[作者制品](https://github.com/Eric0052/LLM4DR)下载 `Collected_Data.xlsx`。脚本校验原工作簿 SHA-256、原表行号、案例 ID 和来源链接，然后提取固定样本。

```powershell
python -m pip install -r requirements.txt
python scripts/prepare_cases.py '<本地路径>/Collected_Data.xlsx'
```

按[实验环境](environment.md)准备 Windows Vulkan 运行时和两份 GGUF。已有文件可直接复用。首次下载时，可用以下命令下载固定版本并验证摘要。

```powershell
python scripts/download_runtime.py
Expand-Archive env/llama-b12844-vulkan.zip -DestinationPath env/llama-b12844-vulkan
python scripts/download_weights.py mistral
python scripts/download_weights.py llama3
```

```powershell
python scripts/smoke.py mistral 0 20261129
python scripts/smoke.py llama3 0 20261129
python scripts/run_batch.py
```

`0` 表示样本清单第一题。两条推理入口均支持 `--runtime`、`--cases`、`--device`、`--gpu-layers` 和 `--logs-dir`。单题可用 `--model-file` 指定权重；批量可用 `--model-dir` 指定权重目录、`--model` 只跑一个模型。设备序号依实际运行环境而定，先用本机运行时的 `--list-devices` 查看。新记录写入独立的 `logs/smoke-*/`，包括提示、原始 stdout、原始 stderr 和参数。每次完整批次预计 144 次运行，失败时停止并保留现场，后续启动会重新运行所选范围。

## 复现范围与材料来源

作者公开制品可用于提取固定样本。逐论点标签、精确模型检查点和部分解码设置缺少可逐项对齐的公开信息，故这里采用本地协议。2026-11-30 的 144 份历史回答构成固定运行样本。后续单题重跑用于验证脚本和环境，重跑范围为 Q01 的两个模型、同一整数种子。课程报告的逐论点覆盖率已由本人按统一口径完成人工确认；个人评分记录不随仓库公开。

历史实验文件按原始字节保存，运行元数据按教师核验所需字段导出。本仓库已公开；人工评级、个人记录、第三方工作簿副本、运行时二进制及模型权重保存在各自原有位置，不随本仓库公开。
