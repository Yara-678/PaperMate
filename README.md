# PaperMate 学生科研精读与复现助手

## 开源底座
基于 zxw-dev/paper-reading-agent 二次开发，复用其 paper_agent/pdf_reader.py 的 PyMuPDF 文本提取模块与项目结构。

## 解决的学生科研痛点
- 论文太多，不知道哪篇值得精读
- 读完不知道方法能不能复现
- 找不到代码/数据/超参/随机种子/消融实验
- 组会不知道怎么 3 分钟讲清楚
- 导师追问不知道怎么回答
- 两篇论文不知道怎么选 baseline
- 怕 AI 瞎编，必须附原文证据

## 自研增强功能
- 30 秒结构化精读卡片
- 原文证据引用 + 原文逐字校验（疑似非原文会警告）
- 复现体检：直接抽代码/数据/超参/随机种子/算力/消融/显著性检验
- 组会 3 分钟讲稿
- 导师可能追问 3 题：参考回答 + 必要时的诚实兜底
- 双论文对比矩阵 + 先读/复现/baseline 建议
- 人工纠错反馈 feedback.json，侧栏展示累计反馈
- Streamlit Web 演示

## 后续打算
- 接入 DeepSeek Harness 插件文档，将 extract_paper/audit_paper/compare 封装为插件 Tool
- 接入贵司模型 Token，提升结构化抽取稳定性