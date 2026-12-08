# LLM4DR 零样本生成实验

本实验固定 24 道架构问题，使用 Mistral 7B Instruct v0.2 与 Llama 3 8B Instruct 的 Q4_K_M 量化版本。每个模型在每题上使用三个整数种子，计划生成 144 份回答。`sample_24.csv` 保留原表行号、案例 ID 和来源链接，`environment.md` 记录推理参数、运行环境和文件摘要。

## 从原作者的数据生成本地输入

[原论文](https://doi.org/10.1145/3785010)的作者在 [LLM4DR 仓库](https://github.com/Eric0052/LLM4DR)发布了 `Collected_Data.xlsx`。将该工作簿下载到本地，再从这个代码包解压后的根目录运行：

```powershell
python -m pip install -r requirements.txt
python scripts/prepare_cases.py '<本地路径>/Collected_Data.xlsx'
```

脚本先验证源工作簿的 SHA-256，再逐项核对固定清单的案例 ID 和来源链接，最后写出 `cases.jsonl`。

## 运行模型

依 `environment.md` 准备 llama.cpp b12844 Windows Vulkan 运行时和两份权重。运行时解压在 `env/llama-b12844-vulkan/`，模型权重放在 `env/models/mistral.gguf` 和 `env/models/llama3.gguf`。包内带运行时和权重的下载脚本，下载前请核对来源和模型许可。

```powershell
python scripts/smoke.py mistral 0 20261129
python scripts/smoke.py llama3 0 20261129
```

`0` 代表固定清单里的第一题。可用 `--device` 指定设备，`--runtime` 和 `--model-file` 可使用其他位置的本地文件。每次运行在 `logs/` 生成提示词、原始输出、错误日志和元数据。若要跑完整的两模型三轮，用 `python scripts/run_batch.py`，保持默认设备和模型文件路径。

完整历史材料、预览统计和正式评分入口见课程本地证据包。本代码包用于重新提取样本和生成回答。原论文的逐论点标签、精确模型检查点和部分解码设置未公开，现有实验按本地协议进行可复制验证。
