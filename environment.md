# 实验环境与来源

| 项目 | 可验证值 |
|---|---|
| 论文书目 | Zhou 等，TOSEM 2026，35(8)，文章 225，DOI 10.1145/3785010。 |
| 章节和表号版本 | https://arxiv.org/html/2504.20781v3 |
| 作者制品 | https://github.com/Eric0052/LLM4DR ，历史下载没有绑定提交号。原制品按 SHA-256 校验。 |
| 答案生成日期与真实参数 | 2026-11-30。每个入选 metadata.json 含完整命令数组、当地时区时间、退出码和输出长度。 |
| 运行时 | Windows；llama.cpp b12844 Vulkan；调用 llama-completion.exe。Windows Vulkan 压缩包 39,399,634 字节，SHA-256 d8d16d9d2ab25972aaf0f5d71303b85e834ed3f5065c0bf62a9f546ff3102285。 |
| GPU | 历史进度记录为 Vulkan1，NVIDIA RTX 5070 Ti Laptop GPU（探针中 Vulkan 可见 11944 MiB）。交接当天 nvidia-smi 回报 12227 MiB，驱动 610.88。两者为不同工具口径。 |
| 权重 Mistral | Mistral 7B Instruct v0.2 Q4_K_M。4,369,375,808 字节，SHA-256 a62468bbef4a991a59c574c04f424c0c2241f33b68b5119403b86935b41977ea。 |
| 权重 Llama 3 | Llama 3 8B Instruct Q4_K_M。4,920,733,984 字节，SHA-256 8d2bf4416eb1ffa998c6453fbe70300fe3832fbd0a8c913740923c11118cb13d。 |
| 上下文和参数 | Vulkan1，-ngl 99，-c 8192，-n 1024，temperature 0.7，top-p 1.0，top-k 0，min-p 0，repeat-penalty 1，空的显式 system 参数，模型内置聊天模板见 stderr。 |
| 题目与抽样 | 数据 SHA-256 281bd6673b20e29fca39d19ead8a6f1442a0666fb96c4f41104f690594e0defd，分层 12/6/6，种子 20261129。 |
| 发布结果表 | Results_zero-shot.xlsx SHA-256 d3471b4198d313c148903944747175a02507ce6546417f1849d4e34414e666db。其它策略摘要由统计脚本表头与历史 audit/recall.csv 固定。 |
| 推理整数种子 | 20261129、20261130、20261131。 |
| 统计环境 | 接手时 Python 3.13.13（Anaconda）；标准库随机数与统计，openpyxl 读取作者工作簿。取样索引排序来自固定样本。 |
| 当前核验主机 | Windows 11 构建 26300，Intel Family 6 Model 183，逻辑线程 32 的运行日志证据；当下查询可见系统内存约 15.7 GiB。历史 CPU 商业型号未绑定。 |

严格复现的限制包括原作者精确模型检查点、解码参数、重复协议及逐点标签，公开材料不足以对齐这些设置。本地模型权重的摘要和可选重跑入口可定位，但硬件或量化不同可能影响结果，也可能改变输出再现程度。
