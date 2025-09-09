import json
import time
from pathlib import Path
from typing import Dict, List, Any

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components


def detect_theme_base() -> str:
    return st.context.theme.type


# ------------------------ utils (新增的内部小工具，不改原函数名) ------------------------
def _theme_tokens(base: str | None = None) -> dict:
    if not base:
        base = detect_theme_base()
    if base == "dark":
        return dict(
            fg="#e5e7eb", muted="#a8b3c2",
            panel="#101722", border="#263040",
            chip="#1f2937", chip_bd="#334155", brand="#5b4637",
            bar="#94a3b8", line="#c084fc",
            ring_fg="#10b981", ring_bg="#1f2937",
            plotly_template="plotly_dark"
        )
    else:  # light
        return dict(
            fg="#0f172a", muted="#6b7280",
            panel="#ffffff", border="#e5e7eb",
            chip="#f1f5f9", chip_bd="#e5e7eb", brand="#8b5e3c",
            bar="#64748b", line="#7c3aed",
            ring_fg="#16a34a", ring_bg="#e5e7eb",
            plotly_template="plotly_white"
        )


def _clamp01(x: float) -> float:
    try:
        v = float(x)
    except Exception:
        return 0.0
    return 0.0 if v < 0 else (1.0 if v > 1 else v)

def _load_json_from_text_or_file(text: str | None, uploaded) -> Dict[str, Any] | None:
    """
    优先用文件，其次用文本。解析失败返回 None。
    """
    if uploaded is not None:
        try:
            return json.loads(uploaded.read().decode("utf-8"))
        except Exception as e:
            st.error(f"JSON 文件解析失败：{e}")
            return None
    if text and text.strip():
        try:
            return json.loads(text)
        except Exception as e:
            st.error(f"JSON 文本解析失败：{e}")
            return None
    return None

def _normalize_result(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    防御式补缺省，确保渲染不炸。
    """
    data = data or {}
    data.setdefault("candidate", {})
    data.setdefault("character", {})
    data.setdefault("metrics", {})
    data.setdefault("notes", {})
    data.setdefault("time_series", [])
    data.setdefault("representative_paper", {}).setdefault("mention", {})
    # clamp 三条性格条
    ch = data["character"]
    ch["theoretical_vs_applied"] = _clamp01(ch.get("theoretical_vs_applied", 0.5))
    ch["depth_vs_breadth"] = _clamp01(ch.get("depth_vs_breadth", 0.5))
    ch["independent_vs_team"] = _clamp01(ch.get("independent_vs_team", 0.5))
    return data

def apply_resume_evaluation_styles(theme_base: str = "light") -> None:
    if theme_base == "dark":
        css_vars = """
        :root{
          --fg:#e5e7eb; --bg:#0b1017;
          --panel:#101722; --panel-2:#0f172a;
          --line:#263040; --muted:#a8b3c2;
          --accent:#c084fc; --accent-2:#10b981;
          --brand:#5b4637; --chip:#1f2937; --chip-bd:#334155;
          --bar-grad:linear-gradient(90deg,#5f6b87 0%,#0ea5e9 100%);
          --thumb:#f0f3f8;
        }"""
    else:  # light
        css_vars = """
        :root{
          --fg:#0f172a; --bg:#f6f7fb;
          --panel:#ffffff; --panel-2:#f8fafc;
          --line:#e5e7eb; --muted:#6b7280;
          --accent:#7c3aed; --accent-2:#16a34a;
          --brand:#8b5e3c; --chip:#f1f5f9; --chip-bd:#e5e7eb;
          --bar-grad:linear-gradient(90deg,#9fb3ff 0%,#38bdf8 100%);
          --thumb:#0f172a;
        }"""

    st.markdown(f"""
<style>
{css_vars}
html,body{{background:transparent;color:var(--fg)}}

/* Card */
.te-card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;
  box-shadow:0 10px 28px rgba(0,0,0,.12);color:var(--fg)}}
.card-head{{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}}
.card-title{{display:flex;align-items:center;gap:8px;font-weight:800;font-size:18px}}
.card-ico{{width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;border-radius:6px;
  background:var(--chip);border:1px solid var(--chip-bd)}}
.share-pill{{display:inline-flex;gap:8px;align-items:center;background:var(--brand);color:#fff;border:0;
  padding:6px 12px;border-radius:999px;font-size:12px;cursor:pointer;opacity:.95}}
.share-pill:hover{{opacity:1}}
.card-foot{{margin-top:10px;text-align:center;font-size:12px;color:var(--muted)}}
.te-card.equal{{height:100%;display:flex;flex-direction:column}}
.te-card.equal .card-foot{{margin-top:auto}}

/* vertical stack 间距 */
.stack-gap{{height:14px}}

/* Character bars */
.char-row{{display:grid;grid-template-columns:170px 1fr 170px;gap:10px;align-items:center;margin:12px 0}}
.char-track{{height:14px;border-radius:999px;background:#2b3340;position:relative;overflow:hidden}}
.char-track:before{{content:"";position:absolute;inset:0;background:var(--bar-grad);opacity:.9}}
.char-label{{font-size:16px;color:var(--fg);opacity:.95}}
.char-thumb{{position:absolute;top:-4px;width:4px;height:22px;background:var(--thumb);border-radius:3px;
  box-shadow:0 0 0 2px rgba(0,0,0,.15)}}

/* KPI grids */
.kpi-3{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:6px 0 8px}}
.kpi-3 .val{{font-size:24px;font-weight:800}}
.kpi-3 .lab{{font-size:12px;color:var(--muted)}}

.kpi-6{{display:grid;grid-template-columns:repeat(6,1fr);border-top:1px solid var(--line);
  border-bottom:1px solid var(--line);margin:12px 0 8px}}
.kpi-6 .cell{{padding:14px 6px;text-align:center;border-right:1px solid var(--line)}}
.kpi-6 .cell:last-child{{border-right:none}}
.kpi-6 .v{{font-size:22px;font-weight:800}}
.kpi-6 .l{{font-size:12px;color:var(--muted);margin-top:4px}}

/* Paper / Roast blocks */
.paper-head{{display:flex;gap:14px;align-items:center;padding:12px;border-left:4px solid #a77a4a;
  background:var(--panel-2);border-radius:12px;border:1px solid var(--chip-bd)}}
.sub-card{{background:var(--panel-2);border:1px solid var(--chip-bd);border-radius:12px;padding:16px}}
.roast-body{{background:var(--panel-2);border:1px solid var(--chip-bd);border-radius:12px;padding:16px;line-height:1.65}}

/* Note */
.note{{margin:0 0 10px;background:var(--chip);border:1px solid var(--chip-bd);border-radius:10px;padding:10px 12px;font-size:14px;color:var(--fg)}}

/* Overlay */
.eval-overlay{{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:9999;display:flex;align-items:center;justify-content:center}}
.eval-modal{{width:560px;max-width:92vw;background:#111827;color:#e5e7eb;border-radius:14px;border:1px solid #374151;
  box-shadow:0 20px 80px rgba(0,0,0,.35)}}
.eval-modal-header{{padding:18px 20px;border-bottom:1px solid #374151;display:flex;align-items:center;justify-content:space-between}}
.eval-modal-title{{font-size:22px;font-weight:800}}
.eval-steps{{max-height:360px;overflow-y:auto;padding:8px 20px 18px}}
.eval-step{{display:flex;align-items:center;gap:10px;padding:10px 0;font-size:14px;border-bottom:1px dashed rgba(255,255,255,.06)}}
.eval-step:last-child{{border-bottom:none}}
.eval-dot{{width:10px;height:10px;border-radius:999px;background:#4b5563}}
.eval-step.done .eval-dot{{background:#10b981}}
.eval-step.active .eval-dot{{background:#60a5fa}}
</style>
    """, unsafe_allow_html=True)

# ========== 流程弹窗 ==========
def _render_analyzing_overlay(steps, active_idx:int)->str:
    items=[]
    for i,txt in enumerate(steps):
        state="done" if i<active_idx else ("active" if i==active_idx else "")
        items.append(f'<div class="eval-step {state}"><div class="eval-dot"></div><div>{txt}</div></div>')
    return (
      '<div class="eval-overlay"><div class="eval-modal">'
      '<div class="eval-modal-header"><div class="eval-modal-title">Analyzing</div><div>✖</div></div>'
      f'<div class="eval-steps">{"".join(items)}</div></div></div>'
    )

# ========== 基础条形（用于 Character）==========
def character_bar(label_left:str, label_right:str, position_ratio:float)->None:
    p = max(0.0, min(1.0, float(position_ratio or 0)))
    st.markdown(f"""
<div class="char-row">
  <div class="char-label">{label_left}</div>
  <div class="char-track"><div class="char-thumb" style="left:{p*100:.2f}%"></div></div>
  <div class="char-label" style="text-align:right">{label_right}</div>
</div>
""", unsafe_allow_html=True)

# ========== Researcher Character（整卡）==========
def researcher_character_card(character: dict, summary: str) -> None:
    t = _clamp01(character.get("theoretical_vs_applied", 0.5))
    d = _clamp01(character.get("depth_vs_breadth", 0.5))
    i = _clamp01(character.get("independent_vs_team", 0.5))

    html = f"""
<div class="te-card">
  <div class="card-head">
    <div class="card-title"><span class="ico">🔎</span>Researcher Character</div>
  </div>

  <div class="char-row">
    <div class="char-label">Theoretical Research</div>
    <div class="char-track"><div class="char-thumb" style="left:{t*100:.2f}%;"></div></div>
    <div class="char-label" style="text-align:right;">Applied Research</div>
  </div>

  <div class="char-row">
    <div class="char-label">Academic Depth</div>
    <div class="char-track"><div class="char-thumb" style="left:{d*100:.2f}%;"></div></div>
    <div class="char-label" style="text-align:right;">Academic Breadth</div>
  </div>

  <div class="char-row">
    <div class="char-label">Independent Research</div>
    <div class="char-track"><div class="char-thumb" style="left:{i*100:.2f}%;"></div></div>
    <div class="char-label" style="text-align:right;">Team Collaboration</div>
  </div>

  <div class="note" style="margin-top:8px;font-size:16px">{summary}</div>
</div>
"""
    # with st.expander(label="Researcher Character", expanded=True):
    st.markdown(html, unsafe_allow_html=True)


# ========== Representative Paper（整卡）==========
def representative_paper_card(paper: dict) -> None:
    title = paper.get("title", "Representative Paper")
    pid = paper.get("id", "")
    citations = paper.get("citations", 0)
    author_pos = paper.get("author_position", "-")
    m = paper.get("mention", {})
    m_title = m.get("title", "")
    m_date = m.get("date", "")
    m_sum = m.get("summary", "")

    st.markdown(f"""
<div class="te-card equal">
  <div class="card-head">
    <div class="card-title"><span class="card-ico">📑</span>Representative Paper</div>
  </div>

  <div class="paper-head">
    <div style="width:40px;height:40px;border-radius:12px;background:#f59e0b33;display:flex;align-items:center;justify-content:center">👤</div>
    <div>
      <div style="font-weight:800;font-size:20px">{pid}</div>
      <div style="font-weight:800;font-size:20px;margin-top:4px">{title}</div>
      <div class="paper-meta">💬 Citations : {citations}&nbsp;&nbsp; ✍️ Author Position : {author_pos}</div>
    </div>
  </div>

  <div class="sub-card" style="margin-top:16px">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
      <div style="font-weight:800">{m_title}</div>
      <div style="opacity:.85">{m_date}</div>
    </div>
    <div>{m_sum}</div>
  </div>
</div>
""", unsafe_allow_html=True)


# ========== Roast（整卡）==========
def roast_card(text: str) -> None:
    st.markdown(f"""
<div class="te-card equal">
  <div class="card-head">
    <div class="card-title"><span class="card-ico">🧯</span>Roast</div>
  </div>

  <div class="roast-body">{text}</div>
</div>
""", unsafe_allow_html=True)


# ========== Papers（整卡：上面 3 KPI + 下方大图）==========
def papers_chart_card(series: list, metrics: dict) -> None:
    T = _theme_tokens()
    years = [str(d.get("year")) for d in series]
    papers = [int(d.get("papers", 0) or 0) for d in series]
    cites  = [int(d.get("citations", 0) or 0) for d in series]
    # Use the actual total from metrics if available, otherwise sum
    tot_papers = int(metrics.get("total_papers", sum(papers)))
    tot_cites = int(metrics.get("total_citations", 56016))  # Default to the provided value
    h_index = int(metrics.get("h_index", 98))

    # 帮助函数：hex 转 rgba 字符串（带透明度）
    def _hex_rgba(hex_color: str, alpha: float) -> str:
        h = hex_color.lstrip('#')
        if len(h) == 3:
            h = ''.join([c*2 for c in h])
        try:
            r = int(h[0:2], 16); g = int(h[2:4], 16); b = int(h[4:6], 16)
        except Exception:
            r, g, b = 124, 58, 237  # fallback
        return f"rgba({r},{g},{b},{alpha})"

    # 构建图表：更清晰的对比色、柔和网格、面积填充
    fig = go.Figure()
    fig.add_bar(
        x=years,
        y=papers,
        name="Papers",
        marker_color=T["bar"],
        marker_line_width=0,
        opacity=0.55,
    )
    # area under citations
    fig.add_trace(
        go.Scatter(
            x=years,
            y=cites,
            mode="lines",
            line=dict(color="rgba(0,0,0,0)", width=0),
            fill="tozeroy",
            fillcolor=_hex_rgba(T["line"], 0.18),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=years,
            y=cites,
            name="Citations",
            mode="lines+markers",
            line=dict(color=T["line"], width=4),
            marker=dict(size=8, color=T["line"]),
        )
    )
    fig.update_xaxes(type="category", showgrid=False)
    ymax = max([0] + papers + cites)
    fig.update_yaxes(
        range=[0, max(100, int(ymax * 1.25))],
        gridcolor=_hex_rgba(T["muted"], 0.18),
        zeroline=False,
        tickformat=",",  # Format large numbers with commas
    )

    # 透明画布 + 主题字体色
    fig.update_layout(
        margin=dict(l=18, r=18, t=10, b=12),
        height=320,
        template=T["plotly_template"],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0.0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=T["fg"]),
    )
    fig_html = fig.to_html(include_plotlyjs="cdn", full_html=False,
                           config={"displayModeBar": False})

    # 采用与其它卡片一致的样式（te-card 等），在 iframe 内复刻同名类
    # 并内置 light/dark 两套 CSS 变量，通过 html[data-theme] 切换
    LT = _theme_tokens("light")
    DT = _theme_tokens("dark")
    theme_base = detect_theme_base()
    components.html(f"""
<!doctype html><html data-theme=\"{theme_base}\"><head><meta charset=\"utf-8\" />
<style>
  :root,[data-theme='light']{{
    --fg:{LT['fg']}; --muted:{LT['muted']};
    --panel:{LT['panel']}; --line:{LT['border']};
    --chip:{LT['chip']}; --chip-bd:{LT['chip_bd']}; --brand:{LT['brand']};
  }}
  [data-theme='dark']{{
    --fg:{DT['fg']}; --muted:{DT['muted']};
    --panel:{DT['panel']}; --line:{DT['border']};
    --chip:{DT['chip']}; --chip-bd:{DT['chip_bd']}; --brand:{DT['brand']};
  }}
  * {{ box-sizing: border-box; }}
  body {{ background: transparent; color: var(--fg); margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial; }}
  .te-card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 10px 28px rgba(0,0,0,.12);color:var(--fg)}}
  .card-head{{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}}
  .card-title{{display:flex;align-items:center;gap:8px;font-weight:800;font-size:18px}}
  .card-ico{{width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;border-radius:6px;background:var(--chip);border:1px solid var(--chip-bd)}}
  .kpi-3{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:6px 0 8px}}
  .kpi-3 .val{{font-size:24px;font-weight:800}}
  .kpi-3 .lab{{font-size:12px;color:var(--muted)}}
  .plot{{padding:0 6px 4px 6px}}
</style></head>
<body>
  <div class=\"te-card\">
    <div class=\"card-head\">
      <div class=\"card-title\"><span class=\"card-ico\">📚</span>Papers</div>
    </div>
    <div class=\"kpi-3\">
      <div style=\"text-align:center\"><div class=\"val\">{tot_papers:,}</div><div class=\"lab\">Total Papers</div></div>
      <div style=\"text-align:center\"><div class=\"val\">{tot_cites:,}</div><div class=\"lab\">Total Citations</div></div>
      <div style=\"text-align:center\"><div class=\"val\">{h_index}</div><div class=\"lab\">H Index</div></div>
    </div>
    <div class=\"plot\">{fig_html}</div>
  </div>
 </body></html>
""", height=450, scrolling=False)


# ========== Insight（整卡：提示 + 6 指标 + 环形图）==========
def insights_card(metrics: dict) -> None:
    T = _theme_tokens()
    tp  = int(metrics.get("total_papers", 0) or 0)
    tt  = int(metrics.get("top_tier_papers", 0) or 0)
    fa  = int(metrics.get("first_author_papers", 0) or 0)
    la  = int(metrics.get("last_author_papers", 0) or 0)
    fac = int(metrics.get("first_author_citations", 0) or 0)
    co  = int(metrics.get("total_coauthors", 0) or 0)

    # 环形：中心文字 + 透明画布，与卡片风格一致
    rest = max(0, tp - tt)
    pie = go.Figure(data=[go.Pie(
        values=[tt, rest],
        hole=0.74,
        marker=dict(colors=[T["ring_fg"], T["ring_bg"]]),
        textinfo="none",
        sort=False
    )])
    pie.update_layout(
        showlegend=False,
        margin=dict(l=10, r=10, t=10, b=10),
        height=240,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=T["fg"]),
        annotations=[
            dict(text=f"<b>{tt}</b><br>Top Tier", x=0.5, y=0.5, showarrow=False, font=dict(size=16, color=T["fg"]))
        ],
    )
    pie_html = pie.to_html(include_plotlyjs="cdn", full_html=False,
                           config={"displayModeBar": False})

    note = st.session_state.get("analysis_scope_note", "Only analyze 500 most influential academic paper.")
    LT = _theme_tokens("light")
    DT = _theme_tokens("dark")
    theme_base = detect_theme_base()
    components.html(f"""
<!doctype html><html data-theme=\"{theme_base}\"><head><meta charset=\"utf-8\" />
<style>
  :root,[data-theme='light']{{
    --fg:{LT['fg']}; --muted:{LT['muted']};
    --panel:{LT['panel']}; --line:{LT['border']};
    --chip:{LT['chip']}; --chip-bd:{LT['chip_bd']}; --brand:{LT['brand']};
  }}
  [data-theme='dark']{{
    --fg:{DT['fg']}; --muted:{DT['muted']};
    --panel:{DT['panel']}; --line:{DT['border']};
    --chip:{DT['chip']}; --chip-bd:{DT['chip_bd']}; --brand:{DT['brand']};
  }}
  * {{ box-sizing: border-box; }}
  body {{ background: transparent; color: var(--fg); margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial; }}
  .te-card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 10px 28px rgba(0,0,0,.12);color:var(--fg)}}
  .card-head{{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}}
  .card-title{{display:flex;align-items:center;gap:8px;font-weight:800;font-size:18px}}
  .card-ico{{width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;border-radius:6px;background:var(--chip);border:1px solid var(--chip-bd)}}
  .note{{margin:0 0 10px;background:var(--chip);border:1px solid var(--chip-bd);border-radius:10px;padding:10px 12px;font-size:14px;color:var(--fg)}}
  .kpi-6{{display:grid;grid-template-columns:repeat(6,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:12px 0 8px}}
  .kpi-6 .cell{{text-align:center;padding:14px 6px;border-right:1px solid var(--line)}}
  .kpi-6 .cell:last-child{{border-right:none}}
  .kpi-6 .v{{font-size:22px;font-weight:800}}
  .kpi-6 .l{{font-size:12px;color:var(--muted);margin-top:4px}}
  .ring{{padding: 6px 6px}}
</style></head>
<body>
  <div class=\"te-card\">
    <div class=\"card-head\">
      <div class=\"card-title\"><span class=\"card-ico\">💡</span>Insight</div>
    </div>
    <div class=\"note\">⚠️ {note}</div>
    <div class=\"kpi-6\">
      <div class=\"cell\"><div class=\"v\">{tp}</div><div class=\"l\">Total Papers</div></div>
      <div class=\"cell\"><div class=\"v\">{tt}</div><div class=\"l\">Top Tier Papers</div></div>
      <div class=\"cell\"><div class=\"v\">{fa}</div><div class=\"l\">First Author Papers</div></div>
      <div class=\"cell\"><div class=\"v\">{fac}</div><div class=\"l\">First Author Citations</div></div>
      <div class=\"cell\"><div class=\"v\">{co}</div><div class=\"l\">Total Coauthors</div></div>
      <div class=\"cell\"><div class=\"v\">{la}</div><div class=\"l\">Last Author Papers</div></div>
    </div>
    <div class=\"ring\">{pie_html}</div>
  </div>
</body></html>
""", scrolling=False, height=480)





# ------------------------ 数据构造（保留你的函数名） ------------------------

def build_demo_result(candidate_name: str) -> Dict:
    """
    Comprehensive demo data for Dr. Hui Xiong
    """
    return {
        "candidate": {"name": candidate_name},
        "character": {
            "theoretical_vs_applied": 0.7,  # More applied focus
            "depth_vs_breadth": 0.8,  # Strong breadth
            "independent_vs_team": 0.6,  # Team-oriented
        },
        "character_summary": (
            "Dr. Hui Xiong's research spans multiple fields such as Artificial Intelligence, data mining, and mobile computing, with a significant number of top-tier publications in diverse venues like KDD, AAAI, and Science, indicating a balanced focus on both depth and breadth. The researcher's work, including a highly cited survey on transfer learning, suggests a practical orientation with applications in business intelligence and mobile computing, supported by industry affiliations with Baidu and HKUST. With 49.2% of papers as the last author and a high total number of papers, Dr. Xiong demonstrates a strong team-oriented approach, often collaborating with large teams across interdisciplinary projects."
        ),
        "representative_paper": {
            "id": "Proceedings of the IEEE 109 (1), 43-76, 2020",
            "title": "A comprehensive survey on transfer learning",
            "citations": 7827,
            "author_position": "3+",
            "mention": {
                "title": "Enhancing Machine Learning Potentials through Transfer Learning",
                "date": "2025-06-26",
                "summary": "The academic article discusses the use of transfer learning to enhance machine-learning-based potentials, referencing 'A comprehensive survey on transfer learning.' It provides comparative results for models trained with and without transfer learning, highlighting improvements in data efficiency and structural stability using the transfer learning approach in material simulations.",
            },
        },
        "roast": (
            "Dr. Hui Xiong is a distinguished scholar with an impressive academic footprint, evidenced by his high H-index of 98 and over 56,000 citations, underscoring his influential contributions to artificial intelligence and data mining. His prolific output, with 500 publications and notable presence in top-tier conferences like KDD and AAAI, reflects his outstanding productivity and impact. However, there is room for enhancement in terms of first-authorship, as only 3.6% of his papers are first-author, which could suggest a need for greater leadership in project initiation. Additionally, a focus on diversifying publication venues could further broaden his research influence. Yet, with his substantial collaboration network and a remarkable citation growth rate, Dr. Xiong is poised for continued impact and innovation in his field. His trajectory hints at a promising future filled with groundbreaking advancements and scholarly excellence."
        ),
        "time_series": [
            {"year": 2015, "papers": 15, "citations": 900},
            {"year": 2016, "papers": 26, "citations": 1100},
            {"year": 2017, "papers": 23, "citations": 1300},
            {"year": 2018, "papers": 24, "citations": 1600},
            {"year": 2019, "papers": 39, "citations": 1800},
            {"year": 2020, "papers": 46, "citations": 2200},
            {"year": 2021, "papers": 47, "citations": 3600},
            {"year": 2022, "papers": 38, "citations": 5600},
            {"year": 2023, "papers": 44, "citations": 8200},
            {"year": 2024, "papers": 38, "citations": 11200},
            {"year": 2025, "papers": 12, "citations": 9300},
        ],
        "metrics": {
            "total_papers": 500,
            "top_tier_papers": 123,  # KDD + AAAI + Science
            "first_author_papers": 18,  # 3.6% of 500
            "last_author_papers": 246,  # 49.2% of 500
            "first_author_citations": 1250,
            "total_coauthors": 245,
            "h_index": 98,
        },
        "notes": {"analysis_scope": "Analysis based on complete publication history and citation data."},
    }


# ------------------------ 页面主渲染（函数名不动） ------------------------

def render_resume_evaluation_page() -> None:
    # 先探测主题，再注入样式
    theme_base = detect_theme_base()
    apply_resume_evaluation_styles(theme_base)

    col1, col2 = st.columns([1, 1])

    # ------- 左侧：输入与分析流程 -------
    with col1:
        st.subheader("Input Method")
        mode = st.radio("Choose Input:", ["PDF File", "Person Link"])
        json_text = uploaded_file = pdf_file = person_link = None

        if mode == "PDF File":
            pdf_file = st.file_uploader("Upload PDF Resume", type=["pdf"])
        elif mode == "Person Link":
            person_link = st.text_input("Enter Person Profile Link", placeholder="https://scholar.google.com/... or https://www.linkedin.com/...")

        st.subheader("Evaluation Parameters")
        _ = st.text_area("Role requirements (optional)", placeholder="Describe the role to tailor the evaluation...")

        if st.button("🔍 Evaluate Candidate", type="primary"):
            # Always load demo data for now
            steps = [
                "No recent cache found, retrieving fresh data...",
                "Analyzing PDF content...",
                "Extracting researcher profile...",
                "Searching academic databases...",
                "Analyzing publication history...",
                "Calculating metrics and insights...",
                "Generating comprehensive evaluation...",
            ]
            overlay = st.empty()
            prog = st.progress(0)
            for i in range(len(steps)):
                overlay.markdown(_render_analyzing_overlay(steps, i), unsafe_allow_html=True)
                time.sleep(0.45)
                prog.progress(int((i + 1) * 100 / len(steps)))

            # Load the comprehensive demo data
            raw = build_demo_result("Dr. Hui Xiong")
            data = _normalize_result(raw)
            st.session_state["resume_eval_v2"] = data
            st.session_state["analysis_scope_note"] = data.get("notes", {}).get("analysis_scope", "")
            overlay.empty()
            st.toast("Evaluation complete!", icon="✅")

    # ------- 右侧：单列竖排 Card -------
    with col2:
        st.subheader("Evaluation Results")
        data = st.session_state.get("resume_eval_v2")
        if not data:
            st.info("左侧选择输入并点击 Evaluate Candidate 即可预览")
            return

        # 1) Character（整卡）
        researcher_character_card(data["character"], data.get("character_summary", ""))

        st.markdown('<div class="stack-gap"></div>', unsafe_allow_html=True)

        # 2) Representative Paper（整卡）
        representative_paper_card(data.get("representative_paper", {}))

        st.markdown('<div class="stack-gap"></div>', unsafe_allow_html=True)

        # 3) Roast（整卡）
        roast_card(data.get("roast", ""))

        st.markdown('<div class="stack-gap"></div>', unsafe_allow_html=True)

        # 4) Papers（整卡）
        papers_chart_card(data.get("time_series", []), data.get("metrics", {}))

        # 5) Insight（整卡）
        insights_card(data.get("metrics", {}))


