import streamlit as st
import json
import re
import os
import pandas as pd
from pathlib import Path
from openai import OpenAI

# 复用开源底座 paper-reading-agent 的 PDF 解析模块
from paper_agent.pdf_reader import extract_text

st.set_page_config(page_title="PaperMate 学生科研精读助手", page_icon="🎓", layout="wide")
st.title("🎓 PaperMate 学生科研精读与复现助手")
st.caption("30秒读懂论文 · 复现体检 · 组会3分钟讲稿 · 双论文对比 · 原文证据防幻觉")

def load_feedback():
    path = "feedback.json"
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

with st.sidebar:
    st.header("模型设置")
    api_key = st.text_input("API Key", type="password", value=os.getenv("DEEPSEEK_API_KEY", ""))
    base_url = st.text_input("Base URL", value=os.getenv("LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/"))
    model_name = st.text_input("模型名称", value=os.getenv("LLM_MODEL", "glm-4-flash"))

    st.divider()
    fb_list = load_feedback()
    st.markdown(f"**反馈校准累计：{len(fb_list)} 条**")
    if fb_list:
        for item in fb_list[-3:]:
            st.caption(f"- {item.get('paper','')} / {item.get('field','')}：{item.get('corrected','')[:30]}")

with st.expander("📏 学生精读评判标准", expanded=False):
    st.markdown("""
    - **读懂**：研究问题、方法、数据集、基线、指标、主要结果、创新点、局限。
    - **可复现**：代码/数据/超参/随机种子/算力/消融实验是否提及。
    - **能汇报**：生成 3 分钟组会讲稿和导师可能追问的问题及参考回答。
    - **防幻觉**：方法和结果必须附原文短句，原文没写就标“未提及”。
    """)

EXTRACT_SCHEMA = """
只输出一个合法 JSON 对象，不要 markdown 代码块，不要解释。
{
  "title": "标题/主题，未提及写未提及",
  "problem": "研究问题/目标",
  "method": "核心方法",
  "datasets": ["数据集"],
  "baselines": ["基线"],
  "metrics": ["指标"],
  "main_results": "主要实验结果，未提及写未提及",
  "innovations": ["创新点"],
  "limitations": ["局限性，未提及写未提及"],
  "evidence_quotes": [
    {"field": "method", "quote": "支撑该字段的原文短句"}
  ]
}
规则：
1. 只能根据原文抽取，禁止编造。
2. 原文没有的字段写“未提及”或空数组。
3. evidence_quotes 尽量覆盖 method、main_results；没有就空数组。
"""

def clean_md(text: str) -> str:
    text = (text or "").strip()
    text = re.sub(r"^```(?:markdown|md)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return text

def parse_json_loose(text):
    text = clean_md(text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise ValueError("模型未返回合法JSON")

def chat_json(system, user, api_key, base_url, model_name, retries=2):
    client = OpenAI(api_key=api_key, base_url=base_url)
    last = None
    for _ in range(retries):
        try:
            resp = client.chat.completions.create(
                model=model_name,
                temperature=0.1,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user}
                ]
            )
            return parse_json_loose(resp.choices[0].message.content)
        except Exception as e:
            last = e
    raise RuntimeError(f"调用/解析失败：{last}")

def chat_text(system, user, api_key, base_url, model_name):
    client = OpenAI(api_key=api_key, base_url=base_url)
    resp = client.chat.completions.create(
        model=model_name,
        temperature=0.2,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ]
    )
    content = (resp.choices[0].message.content or "").strip()
    return clean_md(content)

def extract_paper(text, api_key, base_url, model_name):
    return chat_json(
        "你是严谨的科研论文信息抽取器。只依据原文，禁止补充。\n" + EXTRACT_SCHEMA,
        f"论文文本：\n{text[:10000]}",
        api_key, base_url, model_name
    )

def audit_paper(text, extracted, api_key, base_url, model_name):
    sys = """你是带学生做科研的学长。根据论文原文和结构化信息，直接输出清晰的中文 Markdown。不要代码块，不要 # 号，不要输出```。
请严格按下面结构写：

**一句话结论**
（值不值得精读，1句话）

**论文解决什么问题**
（2-3句话）

**方法与复现判断**
（方法是否讲清楚，能不能复现，1-2句话）

**复现体检**
- 代码：直接写原文/摘要里怎么说的（如“已开源在 GitHub / 论文未提及”）
- 数据：写具体数据集名
- 超参：直接写原文给出的关键超参；没给就写“论文未提及，需查附录/代码”
- 随机种子：有就写，没有写“论文未提及”
- 算力：有就写，没有写“论文未提及”
- 消融实验：直接写验证了什么；没有写“论文未提及”
- 显著性检验：有就写，没有写“论文未提及”

**组会导师可能追问（3题 + 参考回答）**
1. 问题：……
   参考回答：……（优先用原文信息直接回答）
2. 问题：……
   参考回答：……
3. 问题：……
   参考回答：……
要求：3个问题要不同角度（方法细节、实验公平性/对比、局限/改进），不要连续问超参/种子/算力。只有该题原文确实没有依据时，才在回答末尾加一句“这部分论文没展开，我会查附录/开源代码再确认”。

**如果我要改进，可以从这 2 点入手**
- ……
- ……

禁止编造具体数字；原文有就直说，没有就明确写“论文未提及”。"""
    user = f"【论文原文】\n{text[:10000]}\n\n【结构化信息】\n{json.dumps(extracted, ensure_ascii=False)}"
    return chat_text(sys, user, api_key, base_url, model_name)

def make_presentation_script(extracted, api_key, base_url, model_name):
    sys = "你是科研组会汇报助手。根据结构化信息写一份 3 分钟学生组会讲稿（纯 Markdown，不要代码块，不要 # 号），包含：背景、研究问题、方法、数据集/基线、主要结果、创新点、局限、我下一步想做什么，以及 2 个导师可能追问和参考回答。语气像学生汇报，禁止编造。"
    user = json.dumps(extracted, ensure_ascii=False)
    return chat_text(sys, user, api_key, base_url, model_name)

def quote_in_text(quote, text):
    if not quote:
        return False
    q = re.sub(r"\s+", "", quote)
    t = re.sub(r"\s+", "", text)
    return q in t

def render_card(data, text, label):
    st.subheader(label)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**标题/主题**：{data.get('title','未提及')}")
        st.markdown(f"**研究问题**：{data.get('problem','未提及')}")
        st.markdown(f"**核心方法**：{data.get('method','未提及')}")
        st.markdown(f"**主要结果**：{data.get('main_results','未提及')}")
    with c2:
        st.markdown("**数据集**：" + ("、".join(data.get("datasets", [])) or "未提及"))
        st.markdown("**基线**：" + ("、".join(data.get("baselines", [])) or "未提及"))
        st.markdown("**指标**：" + ("、".join(data.get("metrics", [])) or "未提及"))
        st.markdown("**局限性**：" + ("、".join(data.get("limitations", [])) or "未提及"))
    st.markdown("**创新点**：" + ("；".join(data.get("innovations", [])) or "未提及"))

    st.markdown("**原文证据引用（防幻觉校验）**：")
    quotes = data.get("evidence_quotes", [])
    if quotes:
        for q in quotes:
            quote = q.get("quote", "")
            field = q.get("field", "")
            if quote_in_text(quote, text):
                st.info(f"[{field}] “{quote}” ✅ 已核对在原文中")
            else:
                st.warning(f"[{field}] “{quote}” ⚠️ 疑似非原文逐字引用，请人工复核")
    else:
        st.warning("原文未返回可引用短句，请人工复核。")

def card_md(name, data):
    return f"""## {name}
- 标题/主题：{data.get('title','未提及')}
- 研究问题：{data.get('problem','未提及')}
- 核心方法：{data.get('method','未提及')}
- 数据集：{'、'.join(data.get('datasets', [])) or '未提及'}
- 基线：{'、'.join(data.get('baselines', [])) or '未提及'}
- 指标：{'、'.join(data.get('metrics', [])) or '未提及'}
- 主要结果：{data.get('main_results','未提及')}
- 创新点：{'；'.join(data.get('innovations', [])) or '未提及'}
- 局限性：{'；'.join(data.get('limitations', [])) or '未提及'}
"""

def save_feedback(paper_name, field, original, corrected):
    path = "feedback.json"
    data = []
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
    data.append({
        "paper": paper_name,
        "field": field,
        "original": original,
        "corrected": corrected
    })
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return len(data)

def render_feedback_box(paper_name, data):
    with st.expander("🛠 人工纠错 / 反馈校准", expanded=False):
        field = st.selectbox(
            "哪个字段有问题？",
            ["title","problem","method","datasets","baselines","metrics","main_results","innovations","limitations"],
            key=f"fb_field_{paper_name}"
        )
        corrected = st.text_input("正确内容应是什么？", key=f"fb_text_{paper_name}")
        if st.button("提交修正", key=f"fb_btn_{paper_name}"):
            total = save_feedback(paper_name, field, data.get(field), corrected)
            st.success(f"已记录反馈（累计 {total} 条），用于后续 prompt/字段迭代校准。")

SAMPLE_A = """本文针对小样本图像分类问题，提出了一种基于原型校准的元学习方法 ProtoCal。我们在 miniImageNet 和 CIFAR-FS 数据集上进行实验，并与 MAML、ProtoNet、RelationNet 等基线对比。评价指标为 5-way 1-shot 和 5-way 5-shot 准确率。实验表明 ProtoCal 在 miniImageNet 5-way 1-shot 上达到 64.2%，比 ProtoNet 提升 2.1 个百分点。创新点包括原型校准模块和自适应距离度量。局限性是计算开销较大，且尚未在跨域场景验证。代码暂未开源，超参数详见附录。"""

SAMPLE_B = """本文研究少样本图像分类，提出基于对比学习的元训练框架 CL-Meta。在 miniImageNet、TieredImageNet 上实验，对比 MAML、ProtoNet、Baseline++。指标为 5-way 1-shot/5-shot 准确率。CL-Meta 在 miniImageNet 5-way 1-shot 达到 65.0%，5-shot 达到 81.2%。创新点是对比损失和任务增强策略。未提及明显局限性。代码已开源。"""

tab1, tab2 = st.tabs(["📄 单篇精读 + 复现体检", "⚖️ 双论文对比"])

with tab1:
    st.markdown("### 论文 A 输入")
    up1 = st.file_uploader("上传论文 A PDF（可选）", type=["pdf"], key="up1")
    text_from_pdf = ""
    if up1:
        tmp_path = Path("uploaded_a.pdf")
        tmp_path.write_bytes(up1.read())
        text_from_pdf, _ = extract_text(str(tmp_path))
        st.success(f"已调用开源底座 pdf_reader 提取 PDF 文本（{len(text_from_pdf)} 字符）")
    text_a = st.text_area(
        "或直接粘贴摘要/实验段落",
        value=(text_from_pdf[:8000] if text_from_pdf else SAMPLE_A),
        height=220,
        key="ta"
    )

    if st.button("开始精读 + 复现体检 + 组会问题", type="primary"):
        if not api_key:
            st.error("请先填 API Key")
        elif not text_a.strip():
            st.error("请提供论文文本")
        else:
            with st.spinner("抽取结构化信息..."):
                try:
                    ext_a = extract_paper(text_a, api_key, base_url, model_name)
                    render_card(ext_a, text_a, "论文 A 精读卡片")
                    render_feedback_box("论文A", ext_a)
                except Exception as e:
                    st.error(f"抽取失败：{e}")
                    ext_a = None

            if ext_a:
                with st.spinner("生成复现体检与组会追问..."):
                    try:
                        audit = audit_paper(text_a, ext_a, api_key, base_url, model_name)
                        st.subheader("🧪 复现体检 & 导师可能追问")
                        st.markdown(clean_md(audit))
                    except Exception as e:
                        st.error(f"复现体检生成失败：{e}")
                        audit = ""

                with st.spinner("生成组会讲稿..."):
                    try:
                        script = make_presentation_script(ext_a, api_key, base_url, model_name)
                        st.subheader("🎤 组会 3 分钟讲稿")
                        script_fixed = re.sub(r"^#+\s*", "", clean_md(script), flags=re.M)
                        st.markdown(script_fixed)
                    except Exception as e:
                        st.error(f"组会讲稿生成失败：{e}")
                        script = ""

                md = card_md("论文 A", ext_a) + "\n\n" + audit + "\n\n" + script
                st.download_button("下载完整 Markdown 报告", data=md, file_name="paper_a_full_report.md", mime="text/markdown")

with tab2:
    st.markdown("### 输入论文 A 和论文 B")
    cA, cB = st.columns(2)
    with cA:
        textA2 = st.text_area("论文 A 文本", value=SAMPLE_A, height=200, key="cA")
    with cB:
        textB2 = st.text_area("论文 B 文本", value=SAMPLE_B, height=200, key="cB")

    if st.button("帮我选：两篇论文对比矩阵", type="primary"):
        if not api_key:
            st.error("请先填 API Key")
        elif not textA2.strip() or not textB2.strip():
            st.error("请同时提供两篇论文文本")
        else:
            with st.spinner("抽取两篇论文..."):
                try:
                    da = extract_paper(textA2, api_key, base_url, model_name)
                    db = extract_paper(textB2, api_key, base_url, model_name)
                    render_card(da, textA2, "论文 A")
                    render_card(db, textB2, "论文 B")
                    render_feedback_box("论文A_对比", da)
                    render_feedback_box("论文B_对比", db)

                    rows = [
                        {"维度": "研究问题", "论文A": da.get("problem","未提及"), "论文B": db.get("problem","未提及")},
                        {"维度": "核心方法", "论文A": da.get("method","未提及"), "论文B": db.get("method","未提及")},
                        {"维度": "数据集", "论文A": "、".join(da.get("datasets", [])) or "未提及", "论文B": "、".join(db.get("datasets", [])) or "未提及"},
                        {"维度": "基线", "论文A": "、".join(da.get("baselines", [])) or "未提及", "论文B": "、".join(db.get("baselines", [])) or "未提及"},
                        {"维度": "指标", "论文A": "、".join(da.get("metrics", [])) or "未提及", "论文B": "、".join(db.get("metrics", [])) or "未提及"},
                        {"维度": "主要结果", "论文A": da.get("main_results","未提及"), "论文B": db.get("main_results","未提及")},
                        {"维度": "创新点", "论文A": "；".join(da.get("innovations", [])) or "未提及", "论文B": "；".join(db.get("innovations", [])) or "未提及"},
                        {"维度": "局限性", "论文A": "；".join(da.get("limitations", [])) or "未提及", "论文B": "；".join(db.get("limitations", [])) or "未提及"},
                    ]
                    st.subheader("⚖️ 对比矩阵")
                    st.dataframe(pd.DataFrame(rows), use_container_width=True)

                    compare_sys = """你是带本科生/研究生的科研学长。请根据两篇论文抽取信息，直接输出纯 Markdown，不要代码块，禁止复述所有字段：
1. 一句话结论：学生先读哪篇、为什么
2. 哪篇更适合当 baseline，为什么
3. 两篇真正的方法差异（不超过3条）
4. 各自适合什么研究方向/什么阶段读
5. 复现风险对比（代码/数据/超参/算力谁更透明）
禁止编造原文未提及的信息。"""
                    compare_user = f"论文A抽取：{json.dumps(da, ensure_ascii=False)}\n论文B抽取：{json.dumps(db, ensure_ascii=False)}"
                    comp = chat_text(compare_sys, compare_user, api_key, base_url, model_name)
                    st.subheader("对比结论")
                    st.markdown(clean_md(comp))

                    md_compare = card_md("论文 A", da) + "\n\n" + card_md("论文 B", db) + "\n\n" + comp
                    st.download_button("下载对比 Markdown", data=md_compare, file_name="paper_compare.md", mime="text/markdown")
                except Exception as e:
                    st.error(f"对比失败：{e}")