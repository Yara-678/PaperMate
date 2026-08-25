"""LLM 调用模块。

默认兼容 DeepSeek（OpenAI SDK 协议）。可通过环境变量覆盖：
    DEEPSEEK_API_KEY / OPENAI_API_KEY : API Key
    LLM_BASE_URL                      : 接口地址
    LLM_MODEL                         : 模型名
"""
from __future__ import annotations

import os

from openai import OpenAI

DEFAULT_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
DEFAULT_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")


def get_client() -> OpenAI:
    api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("请先设置环境变量 DEEPSEEK_API_KEY（或复制 .env.example 为 .env 并填写）")
    return OpenAI(api_key=api_key, base_url=DEFAULT_BASE_URL)


def summarize_paper(text: str, max_chars: int = 6000) -> str:
    """调用 LLM 生成结构化中文阅读笔记。"""
    client = get_client()
    prompt = (
        "你是一名科研助手。请阅读以下论文文本，输出结构化中文阅读笔记，"
        "包含四个部分：研究问题、方法、创新点、主要结论。"
        "条理清晰，保留关键术语的英文原文。\n\n"
        f"论文文本（截取前 {max_chars} 字符）：\n{text[:max_chars]}"
    )
    resp = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    content = resp.choices[0].message.content or ""
    return content.strip()
