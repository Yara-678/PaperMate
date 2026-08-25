# paper-reading-agent

一个基于 LLM 的论文阅读 Agent：输入 PDF，自动提取全文并生成结构化中文阅读笔记。

## 功能

- 解析本地 PDF，提取正文文本
- 调用 LLM（默认 DeepSeek）生成中文阅读笔记
- 笔记包含：研究问题、方法、创新点、主要结论
- 自动保存为带时间戳的 Markdown 文件

## 快速开始

```bash
# 1. 创建虚拟环境（可选但推荐）
python -m venv .venv
.venv\Scripts\activate   # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key（二选一）
#   方式一：环境变量
set DEEPSEEK_API_KEY=sk-xxx
#   方式二：复制 .env.example 为 .env 并填入 Key

# 4. 运行
python main.py "论文.pdf" --title "论文标题"
```

## 目录结构

```
paper-reading-agent/
├── main.py                  # 入口
├── paper_agent/
│   ├── pdf_reader.py        # PDF 文本提取
│   ├── llm_client.py        # LLM 调用
│   └── note_writer.py       # 笔记写入
├── requirements.txt
├── .env.example
└── README.md
```

## Roadmap

- [ ] 支持 arXiv/DOI 链接直接下载
- [ ] 提取图表并插入笔记
- [ ] RAG：本地论文库检索问答
- [ ] Web 界面

## 说明

本项目仅用于个人学习和科研辅助，请遵守论文版权。
