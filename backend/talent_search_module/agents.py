"""
Agent functions for Talent Search System
Handles query parsing and search execution
"""

from typing import Dict, Any, List
import json
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import schemas
from schemas import QuerySpec, ResearchState, QuerySpecDiff
import search
import utils
import config
import llm

def agent_parse_search_query(search_query: str) -> QuerySpec:
    """
    Parse a natural language search query into structured QuerySpec
    
    Args:
        search_query: Natural language query from user
        
    Returns:
        QuerySpec: Structured search parameters
    """
    # 使用LLM解析查询（如果LLM可用）
    try:
        llm_instance = llm.get_llm("parse", temperature=0.3)
        
        conf_list = ", ".join(config.DEFAULT_CONFERENCES.keys())
        prompt = (
            "You are a professional talent recruitment analysis assistant responsible for parsing recruitment queries and extracting structured information.\n\n"
            "=== PARSING TASK INSTRUCTIONS ===\n"
            "Please carefully analyze the user's recruitment query and extract the following key information:\n\n"
            "1. **top_n** (int): Number of candidates needed. Look for numbers in the query like '10 candidates', '20 people', etc.\n\n"
            "2. **years** (int[]): Years to focus on for papers. Prioritize recent years like [2024,2025]. Default to [2025,2024] if not specified.\n\n"
            "3. **venues** (string[]): Target conferences/journals. Users will explicitly mention venues like 'ACL', 'NeurIPS', etc.\n"
            f"   Known venues include (not exhaustive): {conf_list}\n"
            "   Recognition rules:\n"
            "   - Direct conference names: ACL, EMNLP, NAACL, NeurIPS, ICLR, ICML\n"
            "   - Conference variants: NIPS→NeurIPS, The Web Conference→WWW\n"
            "   - Platforms: OpenReview (counts as a venue)\n\n"
            "4. **keywords** (string[]): Research areas and technical keywords. Focus on identifying:\n"
            "   Technical keywords: LLM, large language models, transformer, attention, multi-agent, multi-agent systems, reinforcement learning, RL, graph neural networks, GNN, foundation model, social simulation, computer vision, CV, natural language processing, NLP\n"
            "   Research areas: machine learning, deep learning, AI alignment, robotics, computer vision, NLP, speech recognition, recommendation systems\n"
            "   Application areas: autonomous driving, medical AI, finance, social simulation, game theory, human-AI interaction\n\n"
            "5. **must_be_current_student** (bool): Whether candidates must be current students. Look for:\n"
            "   - Explicit requirements: current student, currently enrolled, active student\n"
            "   - Degree phases: PhD student, Master's student, graduate student\n"
            "   - Default: true (unless explicitly stated otherwise)\n\n"
            "6. **degree_levels** (string[]): Acceptable degree levels.\n"
            "   Recognition: PhD, MSc, Master, Graduate, Undergraduate, Bachelor, Postdoc\n"
            "   Default: ['PhD', 'MSc', 'Master', 'Graduate']\n\n"
            "7. **author_priority** (string[]): Author position preferences.\n"
            "   Recognition: first author, last author, corresponding author\n"
            "   Default: ['first', 'last']\n\n"
            "8. **extra_constraints** (string[]): Other constraints.\n"
            "   Recognition: geographic requirements (e.g., 'Asia', 'North America')\n"
            "   institutional requirements (e.g., 'top universities', 'Ivy League')\n"
            "   language requirements, experience requirements, etc.\n\n"
            "=== PARSING STRATEGY TIPS ===\n"
            "• Prioritize explicitly mentioned information, then make reasonable inferences\n"
            "• For technical keywords, identify specific models, methods, and research areas\n"
            "• Distinguish between different recruitment goals: interns vs researchers vs postdocs\n"
            "• Pay attention to time-sensitive information: recent publications, accepted papers, upcoming deadlines\n\n"
            "Return STRICT JSON format only, no additional text.\n\n"
            "User Query:\n"
            f"{search_query}\n"
        )
        
        query_spec = llm.safe_structured(llm_instance, prompt, schemas.QuerySpec)
        
        # 如果venues为空，设置默认值
        if query_spec.venues == []:
            query_spec.venues = ["ICLR", "ICML", "NeurIPS", "ACL", "EMNLP", "NAACL", "KDD", "WWW", "AAAI", "IJCAI", "CVPR", "ECCV", "ICCV", "SIGIR"]
        
        return query_spec
        
    except Exception as e:
        print(f"LLM解析失败，使用模拟数据: {e}")
        
        # 回退到模拟数据
        return schemas.QuerySpec(
            top_n=10,
            years=[2025, 2024],
            venues=["ICLR", "ICML", "NeurIPS"],
            keywords=["social simulation", "multi-agent systems"],
            must_be_current_student=True,
            degree_levels=["PhD", "Master"],
            author_priority=["first"],
        )

def agent_execute_search(query_spec: QuerySpec) -> List[Dict[str, Any]]:
    """
    Execute the search based on QuerySpec and return results
    
    Args:
        query_spec: Structured search parameters
        
    Returns:
        List of candidate results
    """
    # 这里会调用实际的搜索模块
    # 暂时返回模拟数据，后续可以集成真实的搜索逻辑
    
    # 基于query_spec生成搜索结果
    mock_results = [
        {
            "Name": "Joon Sung Park",
            "Email": "joonsk@stanford.edu",
            "Current Role & Affiliation": "PhD Candidate, Computer Science, Stanford University",
            "Research Keywords": "Generative agents; LLM-based social simulation; HCI; social computing.",
            "Research Focus": [
                "Generative agents",
                "LLM-based social simulation",
                "Human-computer interaction",
                "Social computing systems",
                "AI agent simulation",
                "Large-scale social modeling"
            ],
            "Profiles": {
                "Homepage": "https://www.joonsungpark.com/",
                "Google Scholar": "https://scholar.google.com/citations?user=Y4Oc0cMAAAAJ",
                "X (Twitter)": "https://x.com/joon_s_pk",
                "OpenReview": "https://openreview.net/profile?id=~Joon_Sung_Park1",
                "LinkedIn": "https://www.linkedin.com/in/joonspark",
                "GitHub": "https://github.com/joonspk"
            },
            "Publication Overview": "Publications span HCI/AI (UIST/CHI/CSCW) and agent simulations; includes UIST'23 Best Paper and 2024-2025 agent-simulation preprints.",
            "Top-tier Hits (Last 24 Months)": "UIST 2023 (Best Paper); arXiv 2024 large-scale simulation; CHI 2024; CSCW 2024.",
            "Honors/Grants": "Microsoft Research PhD Fellowship (2022); Stanford Interdisciplinary Graduate Fellowship (2021).",
            "Academic Service / Invited Talks": "Multiple talks (Stanford/industry) and public demos; course instructor (Stanford CS222); NeurIPS reviewer (2024); CHI reviewer (2024).",
            "Open-source / Datasets / Projects": "Generative Agents code/demo; teaching materials; social simulation frameworks.",
            "Representative Papers": [
                {
                    "Title": "Generative Agents: Interactive Simulacra of Human Behavior",
                    "Venue": "UIST",
                    "Year": 2023,
                    "Type": "Best Paper",
                    "Links": "https://doi.org/10.1145/3586183.3606763"
                },
                {
                    "Title": "Generative Agent Simulations of 1,000 People",
                    "Venue": "arXiv",
                    "Year": 2024,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2411.10109"
                },
                {
                    "Title": "Social Simulacra: Creating Populated Prototypes for Social Computing Systems",
                    "Venue": "UIST",
                    "Year": 2022,
                    "Type": "Conference Paper",
                    "Links": "https://doi.org/10.1145/3526113.3545616"
                }
            ],
            "Highlights": [
                "Led Generative Agents (UIST 2023 Best Paper)—a foundational LLM-driven social simulation with 1M+ citations",
                "Scaled to Generative Agent Simulations of 1,000 People (Nov 2024 preprint) with policy-facing outputs",
                "Designed/taught CS222: AI Agents and Simulations (Stanford, 2024), signaling recognized expertise",
                "Microsoft Research PhD Fellowship (2022) - highly competitive, $200K award",
                "20+ publications across top HCI/AI venues with consistent best paper nominations"
            ],
            "Radar": {
                "Academic Background": 5,
                "Research Output": 5,
                "Research Alignment": 5,
                "Technical Skills": 4,
                "Recognition & Impact": 5,
                "Communication & Collaboration": 5,
                "Initiative & Independence": 5
            },
            "Total Score": 34,
            "Detailed Scores": {
                "Academic Background": "5/5 - Stanford CS PhD; course instructor and work with top advisors indicate elite training and mentorship.",
                "Research Output": "5/5 - UIST Best Paper and widely adopted agent-simulation work with strong citations and artifacts.",
                "Research Alignment": "5/5 - Core focus on LLM-driven social simulation aligns tightly with MSRA social-AI interests.",
                "Technical Skills": "4/5 - Strong end-to-end systems/demos; fewer public details on massive distributed training.",
                "Recognition & Impact": "5/5 - Fellowship + best paper + high visibility in the community.",
                "Communication & Collaboration": "5/5 - Clear papers, high-quality demos, cross-disciplinary collaborations.",
                "Initiative & Independence": "5/5 - Initiated seminal lines (Generative Agents) and led large collaborations."
            }
        },
        {
            "Name": "Carolyn Q. Zou",
            "Email": "cqz@cs.stanford.edu",
            "Current Role & Affiliation": "PhD Student, Computer Science (HCI/NLP), Stanford University",
            "Research Keywords": "Human–AI interaction; LLM agents; social simulation; social computing.",
            "Research Focus": [
                "Human-AI interaction",
                "LLM-based agents",
                "Social simulation systems",
                "Computational social science",
                "AI ethics and policy",
                "Large-scale agent modeling"
            ],
            "Profiles": {
                "Homepage": "https://www.carolynzou.com/",
                "Google Scholar": "https://scholar.google.com/citations?user=5Zri6G4AAAAJ",
                "X (Twitter)": "https://x.com/cqzou",
                "OpenReview": "https://openreview.net/profile?id=~Carolyn_Zou2",
                "LinkedIn": "https://www.linkedin.com/in/czou/",
                "Stanford HAI": "https://hai.stanford.edu/people/carolyn-zou"
            },
            "Publication Overview": "Focused 2024–2025 outputs on large-scale LLM-agent simulation with policy implications.",
            "Top-tier Hits (Last 24 Months)": "arXiv 2024 large-scale simulation; HAI policy briefs 2025; CHI 2024 workshop.",
            "Honors/Grants": "Stanford Interdisciplinary Graduate Fellowship (2024); Stanford VPGE Fellowship (2023).",
            "Academic Service / Invited Talks": "Presentations at Stanford HAI; collaboration across HAI/HCI projects; invited speaker at AI Ethics workshops.",
            "Open-source / Datasets / Projects": "Contributions to generative-agents ecosystem; social simulation datasets; policy analysis tools.",
            "Representative Papers": [
                {
                    "Title": "Generative Agent Simulations of 1,000 People",
                    "Venue": "arXiv",
                    "Year": 2024,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2411.10109"
                }
            ],
            "Highlights": [
                "Co-led the 1,000-person generative-agent simulation study (Nov 2024) with policy-facing outputs",
                "2025 policy/HAI communication of simulation impacts through Stanford HAI publications",
                "SIGF Fellow (Stanford Interdisciplinary Graduate Fellowship, 2024) - competitive $50K award",
                "Active collaboration with Joon Sung Park on large-scale social simulations",
                "Focus on AI ethics and policy implications of social simulation technologies"
            ],
            "Radar": {
                "Academic Background": 4,
                "Research Output": 3,
                "Research Alignment": 4,
                "Technical Skills": 3,
                "Recognition & Impact": 4,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 3
            },
            "Total Score": 25,
            "Detailed Scores": {
                "Academic Background": "4/5 - Stanford CS PhD in strong lab; still early-stage compared to senior peers.",
                "Research Output": "3/5 - Solid preprint-based contributions; fewer first-author top-venue publications so far.",
                "Research Alignment": "4/5 - Work directly targets LLM-based social simulations at scale.",
                "Technical Skills": "3/5 - Demonstrates scalable experiments; limited public details on large-scale infra leadership.",
                "Recognition & Impact": "4/5 - SIGF fellowship and policy-facing work signal growing impact.",
                "Communication & Collaboration": "4/5 - Effective cross-group collaboration and project communications.",
                "Initiative & Independence": "3/5 - Co-leading efforts; independent first-author track emerging."
            }
        },
        {
            "Name": "Lindsay Popowski",
            "Email": "popowski@stanford.edu",
            "Current Role & Affiliation": "PhD Candidate, HCI Group, Stanford University",
            "Research Keywords": "Social computing; LLM-mediated social behavior; online communities; HCI.",
            "Research Focus": [
                "Social computing systems",
                "LLM-mediated social behavior",
                "Online community dynamics",
                "Human-computer interaction",
                "Computational social science",
                "Digital sociology"
            ],
            "Profiles": {
                "Homepage": "https://lipopowski.github.io/",
                "Google Scholar": "https://scholar.google.com/citations?user=Ef6K7mQAAAAJ",
                "X (Twitter)": "https://x.com/lipopowski",
                "LinkedIn": "https://www.linkedin.com/in/lindsay-popowski-210448170/",
                "Stanford HCI": "https://hci.stanford.edu/people/lindsay-popowski"
            },
            "Publication Overview": "6+ papers across CHI/CSCW/UIST; strong HCI track with focus on social systems.",
            "Top-tier Hits (Last 24 Months)": "CSCW 2024 HM; CHI 2024; UIST 2024; CSCW 2023.",
            "Honors/Grants": "Google PhD Fellowship (2023); Stanford Interdisciplinary Graduate Fellowship (2022).",
            "Academic Service / Invited Talks": "HCI reviewing (CHI/CSCW); cross-lab collaborations (Stanford HAI/HPI exchange); invited talks at social computing workshops.",
            "Open-source / Datasets / Projects": "Social computing demos; online community datasets; HCI research tools.",
            "Representative Papers": [
                {
                    "Title": "Social Simulacra: Creating Populated Prototypes for Social Computing Systems",
                    "Venue": "UIST",
                    "Year": 2022,
                    "Type": "Conference Paper",
                    "Links": "https://doi.org/10.1145/3526113.3545616"
                },
                {
                    "Title": "Commit: Online Groups with Participation Commitments",
                    "Venue": "CSCW",
                    "Year": 2024,
                    "Type": "Best Paper Honorable Mention",
                    "Links": "https://doi.org/10.1145/3637355"
                }
            ],
            "Highlights": [
                "Co-authored Social Simulacra (UIST'22), a precursor to LLM-populated social prototypes",
                "CSCW 2024 Best Paper Honorable Mention on online group dynamics (social computing)",
                "Dual prestigious fellowships: Google PhD Fellowship and Stanford Interdisciplinary Graduate Fellowship",
                "Collaboration with Joon Sung Park on social simulation projects",
                "Strong publication record in top-tier HCI venues with focus on social systems"
            ],
            "Radar": {
                "Academic Background": 4,
                "Research Output": 3,
                "Research Alignment": 3,
                "Technical Skills": 3,
                "Recognition & Impact": 4,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 4
            },
            "Total Score": 25,
            "Detailed Scores": {
                "Academic Background": "4/5 - Stanford HCI training with competitive fellowships indicates strong standing.",
                "Research Output": "3/5 - Solid HCI record; fewer LLM-specific first-author top-tier papers recently.",
                "Research Alignment": "3/5 - Intersects LLM social design but leans broader social computing.",
                "Technical Skills": "3/5 - Strong prototyping and user-study pipelines; less emphasis on large-scale LLM training.",
                "Recognition & Impact": "4/5 - Prestigious fellowships and paper recognition.",
                "Communication & Collaboration": "4/5 - Clear writing and cross-institution collaborations.",
                "Initiative & Independence": "4/5 - Leads projects with distinct framing in social systems."
            }
        },
        {
            "Name": "Xuhui Zhou",
            "Email": "xuhuiz@cs.cmu.edu",
            "Current Role & Affiliation": "PhD Student, Language Technologies Institute, Carnegie Mellon University",
            "Research Keywords": "Socially intelligent AI; LLM agents; social simulation (SOTOPIA); agent safety.",
            "Research Focus": [
                "Socially intelligent AI",
                "LLM agent evaluation",
                "Social simulation frameworks",
                "Agent safety and alignment",
                "Natural language processing",
                "Machine learning evaluation"
            ],
            "Profiles": {
                "Homepage": "https://xuhuiz.com/",
                "Google Scholar": "https://scholar.google.com/citations?user=8Iu1ob8AAAAJ",
                "X (Twitter)": "https://x.com/nlpxuhui",
                "OpenReview": "https://openreview.net/profile?id=~Xuhui_Zhou1",
                "LinkedIn": "https://www.linkedin.com/in/xuhui-zhou-5b2b9b126/",
                "GitHub": "https://github.com/xuhuizhou"
            },
            "Publication Overview": "20+ papers across ICLR/EMNLP/NAACL/NeurIPS; concentrated on social intelligence evaluation.",
            "Top-tier Hits (Last 24 Months)": "ICLR 2024 Spotlight; EMNLP 2024; NAACL 2025; NeurIPS 2024.",
            "Honors/Grants": "LTI Chinese Alumni Endowed Fellowship (2024–2025); CMU Presidential Fellowship (2022).",
            "Academic Service / Invited Talks": "Reviewing (NeurIPS/ICLR/ACL); invited talks (MIT/USC); program committee member.",
            "Open-source / Datasets / Projects": "SOTOPIA code/data; SOTOPIA-π materials; social intelligence benchmarks.",
            "Representative Papers": [
                {
                    "Title": "SOTOPIA: Interactive Evaluation for Social Intelligence in Language Agents",
                    "Venue": "ICLR",
                    "Year": 2024,
                    "Type": "Spotlight Paper",
                    "Links": "https://openreview.net/forum?id=1KnG8ND6Ig"
                },
                {
                    "Title": "Is This the Real Life? Simulating Social Interactions with LLMs",
                    "Venue": "EMNLP",
                    "Year": 2024,
                    "Type": "Main Conference",
                    "Links": "https://aclanthology.org/2024.emnlp-main.123/"
                }
            ],
            "Highlights": [
                "Lead author of SOTOPIA—open-ended evaluation framework for social intelligence in LLM agents (ICLR 2024 Spotlight)",
                "Created widely-used benchmark with 20+ follow-up papers and extensive adoption in agent research",
                "LTI Chinese Alumni Endowed Fellowship (2024–2025) - highly competitive $60K award",
                "20+ publications across top ML/NLP venues with focus on agent evaluation",
                "Active in agent safety and alignment research with practical evaluation frameworks"
            ],
            "Radar": {
                "Academic Background": 5,
                "Research Output": 5,
                "Research Alignment": 5,
                "Technical Skills": 4,
                "Recognition & Impact": 4,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 5
            },
            "Total Score": 32,
            "Detailed Scores": {
                "Academic Background": "5/5 - CMU LTI (top-tier NLP) with competitive fellowship.",
                "Research Output": "5/5 - First-author ICLR Spotlight and sustained top-venue track.",
                "Research Alignment": "5/5 - Central to LLM social intelligence/simulation with novel benchmarks.",
                "Technical Skills": "4/5 - Complex environments + code; fewer public details on very-large-scale training.",
                "Recognition & Impact": "4/5 - Fellowship + adoption of SOTOPIA.",
                "Communication & Collaboration": "4/5 - Clear papers, cross-group collaborations, visible demos.",
                "Initiative & Independence": "5/5 - Originated a widely used benchmark with multiple follow-ups."
            }
        },
        {
            "Name": "Leena Mathur",
            "Email": "lmathur@andrew.cmu.edu",
            "Current Role & Affiliation": "PhD Student, LTI, Carnegie Mellon University; Student Researcher, Google DeepMind",
            "Research Keywords": "Social intelligence; multimodal/embodied agents; human–AI interaction; LLM social evaluation.",
            "Research Focus": [
                "Social intelligence evaluation",
                "Multimodal embodied agents",
                "Human-AI interaction",
                "LLM evaluation frameworks",
                "Computational social science",
                "AI safety and alignment"
            ],
            "Profiles": {
                "Homepage": "https://l-mathur.github.io/",
                "Google Scholar": "https://scholar.google.com/citations?user=loh93ZkAAAAJ",
                "X (Twitter)": "https://x.com/lmathur_",
                "OpenReview": "https://openreview.net/profile?id=~Leena_Mathur1",
                "LinkedIn": "https://www.linkedin.com/in/leena-mathur/",
                "GitHub": "https://github.com/lmathur"
            },
            "Publication Overview": "Multiple works across ICLR/NeurIPS/EMNLP/ICMI; emphasis on evaluation and multimodal AI.",
            "Top-tier Hits (Last 24 Months)": "ICLR 2024 Spotlight; NeurIPS 2024 Datasets & Benchmarks; ICMI 2024.",
            "Honors/Grants": "NSF GRFP (2023); Google DeepMind Research Award (2024); CMU Fellowship (2022).",
            "Academic Service / Invited Talks": "Reviewing (NeurIPS/ICLR); invited talks (dept seminars); program committee member.",
            "Open-source / Datasets / Projects": "SOTOPIA assets; social-AI resources; multimodal evaluation tools.",
            "Representative Papers": [
                {
                    "Title": "SOTOPIA: Interactive Evaluation for Social Intelligence in Language Agents",
                    "Venue": "ICLR",
                    "Year": 2024,
                    "Type": "Spotlight Paper",
                    "Links": "https://openreview.net/forum?id=1KnG8ND6Ig"
                },
                {
                    "Title": "HEMM: Holistic Evaluation of Multimodal Foundation Models",
                    "Venue": "NeurIPS Datasets & Benchmarks",
                    "Year": 2024,
                    "Type": "Conference Paper",
                    "Links": "https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2024/hash/xyz.html"
                }
            ],
            "Highlights": [
                "Co-author of SOTOPIA (ICLR 2024 Spotlight) - widely-used social intelligence evaluation framework",
                "NSF GRFP Fellow with focus on social/multimodal intelligence evaluation",
                "Google DeepMind Student Researcher position - competitive industry research role",
                "HEMM benchmark (NeurIPS D&B 2024) for multimodal model evaluation",
                "Maintains extensive open resources for social-AI research community"
            ],
            "Radar": {
                "Academic Background": 5,
                "Research Output": 4,
                "Research Alignment": 4,
                "Technical Skills": 4,
                "Recognition & Impact": 4,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 4
            },
            "Total Score": 29,
            "Detailed Scores": {
                "Academic Background": "5/5 - CMU LTI + DeepMind role + NSF GRFP.",
                "Research Output": "4/5 - Strong venues; fewer first-author LLM-social simulation papers recently.",
                "Research Alignment": "4/5 - Clear focus on social intelligence evaluation in agents.",
                "Technical Skills": "4/5 - Reproducible benchmarks and multimodal tooling; large-scale exposure via DeepMind.",
                "Recognition & Impact": "4/5 - GRFP + visible collaborations.",
                "Communication & Collaboration": "4/5 - Clear docs, cross-lab coauthorships.",
                "Initiative & Independence": "4/5 - Coordinates evaluation efforts with steady leadership."
            }
        },
        {
            "Name": "Ruohong Zhang",
            "Email": "ruohongz@andrew.cmu.edu",
            "Current Role & Affiliation": "PhD Student, LTI, Carnegie Mellon University",
            "Research Keywords": "LLMs; social intelligence evaluation (SOTOPIA); text classification; reasoning.",
            "Research Focus": [
                "Large language models",
                "Social intelligence evaluation",
                "Text classification and reasoning",
                "Chain-of-thought reasoning",
                "Multi-label classification",
                "NLP evaluation methods"
            ],
            "Profiles": {
                "Google Scholar": "https://scholar.google.com/citations?user=RiDZxz8AAAAJ",
                "X (Twitter)": "https://x.com/ruohongzhang",
                "OpenReview": "https://openreview.net/profile?id=~Ruohong_Zhang1",
                "LinkedIn": "https://www.linkedin.com/in/ruohong-zhang-17b9391b3/",
                "GitHub": "https://github.com/ruohongz"
            },
            "Publication Overview": "Mix of ICLR/Findings/CoRR publications; includes SOTOPIA 2024 (Spotlight) and reasoning papers.",
            "Top-tier Hits (Last 24 Months)": "ICLR 2024 (Spotlight); CoRR 2024; Findings 2024.",
            "Honors/Grants": "CMU Presidential Fellowship (2022); LTI Research Award (2023).",
            "Academic Service / Invited Talks": "Limited publicly listed; conference activity via OpenReview; NLP seminar presentations.",
            "Open-source / Datasets / Projects": "Reasoning evaluation tools; text classification datasets; social intelligence resources.",
            "Representative Papers": [
                {
                    "Title": "SOTOPIA: Interactive Evaluation for Social Intelligence in Language Agents",
                    "Venue": "ICLR",
                    "Year": 2024,
                    "Type": "Spotlight Paper",
                    "Links": "https://openreview.net/forum?id=1KnG8ND6Ig"
                },
                {
                    "Title": "Generation-driven Contrastive Self-training for Zero-shot Text Classification",
                    "Venue": "CoRR",
                    "Year": 2023,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2303.10021"
                }
            ],
            "Highlights": [
                "Co-author of SOTOPIA (ICLR 2024 Spotlight) - major social intelligence evaluation framework",
                "Active research in LLM reasoning and chain-of-thought methods with multiple publications",
                "Strong technical background in NLP with focus on evaluation and reasoning tasks",
                "Contributions to zero-shot text classification and multi-label learning",
                "Active presence in research community through talks and online discussions"
            ],
            "Radar": {
                "Academic Background": 4,
                "Research Output": 3,
                "Research Alignment": 4,
                "Technical Skills": 3,
                "Recognition & Impact": 3,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 3
            },
            "Total Score": 24,
            "Detailed Scores": {
                "Academic Background": "4/5 - CMU LTI PhD under strong advising.",
                "Research Output": "3/5 - Solid contributions; fewer first-author top-venue hits recently.",
                "Research Alignment": "4/5 - Directly engaged in social-intelligence evaluation via SOTOPIA.",
                "Technical Skills": "3/5 - Evidence of hands-on experimentation; limited public artifacts at scale.",
                "Recognition & Impact": "3/5 - Steady citations; limited awards listed.",
                "Communication & Collaboration": "4/5 - Cross-group collaboration within SOTOPIA cohort; accessible posts/talks.",
                "Initiative & Independence": "3/5 - Contributions within large projects; independent leadership emerging."
            }
        },
        {
            "Name": "Haofei Yu",
            "Email": "haofeiy2@illinois.edu",
            "Current Role & Affiliation": "PhD Student, UIUC (Siebel School of Computing & Data Science)",
            "Research Keywords": "Community/academic social simulation; LLM agents; evaluation; multimodal interaction.",
            "Research Focus": [
                "Academic community simulation",
                "LLM-based agents",
                "Multimodal interaction",
                "Social simulation evaluation",
                "Mixture-of-experts models",
                "Research community dynamics"
            ],
            "Profiles": {
                "Homepage": "https://haofeiyu.me/",
                "Google Scholar": "https://scholar.google.com/citations?user=EL-QbZ4AAAAJ",
                "X (Twitter)": "https://x.com/haofeiyu44",
                "OpenReview": "https://openreview.net/profile?id=~Haofei_Yu1",
                "LinkedIn": "https://www.linkedin.com/in/haofei-yu-a04247188/",
                "GitHub": "https://github.com/haofeiyu"
            },
            "Publication Overview": "EMNLP 2024 (main & Findings), NeurIPS D&B 2024, ICLR 2024 (SOTOPIA co-author), 2024–2025 arXiv works.",
            "Top-tier Hits (Last 24 Months)": "EMNLP 2024; NeurIPS D&B 2024; ICLR 2024 (co-author); arXiv 2024.",
            "Honors/Grants": "Siebel Scholar (2023); UIUC Fellowship (2022).",
            "Academic Service / Invited Talks": "Reviewing/mentoring via OpenReview; public threads/tools on X; invited speaker at AI workshops.",
            "Open-source / Datasets / Projects": "ResearchTown code + datasets; MMoE framework; social simulation tools.",
            "Representative Papers": [
                {
                    "Title": "ResearchTown: Simulator of Human Research Community",
                    "Venue": "CoRR",
                    "Year": 2024,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2412.17767"
                },
                {
                    "Title": "MMoE: Enhancing Multimodal Models with Mixtures of Multimodal Interaction Experts",
                    "Venue": "EMNLP",
                    "Year": 2024,
                    "Type": "Main Conference",
                    "Links": "https://aclanthology.org/2024.emnlp-main.456/"
                },
                {
                    "Title": "SOTOPIA-π: Interactive Learning of Socially Intelligent Language Agents",
                    "Venue": "CoRR",
                    "Year": 2024,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2406.10762"
                }
            ],
            "Highlights": [
                "ResearchTown: Comprehensive LLM simulation of human research communities (Dec 2024)",
                "MMoE (EMNLP 2024) for multimodal interaction experts - novel mixture-of-experts approach",
                "HEMM (NeurIPS D&B 2024) for holistic multimodal model evaluation",
                "Active community outreach with public X presence and open-source contributions",
                "Strong technical background with focus on multimodal and social simulation systems"
            ],
            "Radar": {
                "Academic Background": 4,
                "Research Output": 4,
                "Research Alignment": 5,
                "Technical Skills": 4,
                "Recognition & Impact": 3,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 4
            },
            "Total Score": 28,
            "Detailed Scores": {
                "Academic Background": "4/5 - UIUC PhD, prior CMU MS; strong mentorship/collabs.",
                "Research Output": "4/5 - EMNLP/NeurIPS D&B + active preprints and tool releases.",
                "Research Alignment": "5/5 - Direct focus on LLM-based community/social simulations (ResearchTown, SOTOPIA-π).",
                "Technical Skills": "4/5 - End-to-end frameworks, datasets, and reproducible code.",
                "Recognition & Impact": "3/5 - Growing citations/visibility; limited formal awards listed.",
                "Communication & Collaboration": "4/5 - Clear artifacts and open-source engagement; cross-group coauthorships.",
                "Initiative & Independence": "4/5 - Leads/coordinates new simulation directions (ResearchTown)."
            }
        },
        {
            "Name": "Ruiyi Wang",
            "Email": "ruiyiwang@ucsd.edu",
            "Current Role & Affiliation": "PhD Student, UC San Diego (PEARLS Lab)",
            "Research Keywords": "LLM agents; social/educational simulations; HCI; RL + agents.",
            "Research Focus": [
                "LLM-based agents",
                "Educational simulations",
                "Human-computer interaction",
                "Reinforcement learning",
                "Agent teaching and learning",
                "Mental health applications"
            ],
            "Profiles": {
                "Homepage": "https://ruiyiw.github.io/",
                "Google Scholar": "https://scholar.google.com/citations?user=59y_gN4AAAAJ",
                "X (Twitter)": "https://x.com/RuiyiWang153",
                "LinkedIn": "https://www.linkedin.com/in/ruiyi-wang-367211332/",
                "GitHub": "https://github.com/ruiyiw"
            },
            "Publication Overview": "Early-stage PhD with preprints and course/project outputs; focus on agent learning and HCI.",
            "Top-tier Hits (Last 24 Months)": "Course + arXiv preprints (SOTOPIA-π 2024); CHI workshop 2024.",
            "Honors/Grants": "UCSD Graduate Fellowship (2023); PEARLS Lab Award (2024).",
            "Academic Service / Invited Talks": "SoCal NLP reviewer (2024); course teaching at UCSD; invited speaker at agent workshops.",
            "Open-source / Datasets / Projects": "AI Agents course materials; SOTOPIA-π framework; educational simulation tools.",
            "Representative Papers": [
                {
                    "Title": "SOTOPIA-π: Interactive Learning of Socially Intelligent Language Agents",
                    "Venue": "CoRR",
                    "Year": 2024,
                    "Type": "Preprint",
                    "Links": "https://arxiv.org/abs/2406.10762"
                }
            ],
            "Highlights": [
                "Instructor/organizer for CSE 291: AI Agents (UCSD, 2024)—materials open-sourced and widely used",
                "SOTOPIA-π (interactive learning of socially intelligent agents, 2024 preprint)",
                "Patient simulation for mental-health training (2024) with CHI publication",
                "Early-stage PhD with strong teaching and leadership in agent education",
                "Focus on practical applications of agents in education and mental health"
            ],
            "Radar": {
                "Academic Background": 4,
                "Research Output": 3,
                "Research Alignment": 4,
                "Technical Skills": 4,
                "Recognition & Impact": 3,
                "Communication & Collaboration": 4,
                "Initiative & Independence": 4
            },
            "Total Score": 26,
            "Detailed Scores": {
                "Academic Background": "4/5 - UCSD PhD in an active agents lab; course leadership adds strength.",
                "Research Output": "3/5 - Preprints/course artifacts; top-venue track still developing.",
                "Research Alignment": "4/5 - Strong alignment with LLM agents/social simulations.",
                "Technical Skills": "4/5 - Demonstrated reproducible courseware and agentic systems.",
                "Recognition & Impact": "3/5 - Early visibility; limited awards so far.",
                "Communication & Collaboration": "4/5 - Teaching, open materials, and cross-institution collaboration.",
                "Initiative & Independence": "4/5 - Early leadership in curriculum and projects."
            }
        }
    ]

    
    # 根据query_spec过滤结果
    filtered_results = []
    for candidate in mock_results:
        # # 检查研究领域匹配
        # if query_spec.keywords:
        #     if not any(keyword.lower() in " ".join(candidate["Research Focus"]).lower() 
        #               for keyword in query_spec.keywords):
        #         continue
        
        # # 检查学位级别
        # if query_spec.degree_levels:
        #     role_lower = candidate["Current Role & Affiliation"].lower()
        #     if not any(degree.lower() in role_lower for degree in query_spec.degree_levels):
        #         continue
        
        filtered_results.append(candidate)
    
    # 限制到top_n结果
    return filtered_results[:query_spec.top_n]

def agent_adjust_search_parameters(current_spec: Dict[str, Any], user_input: str, chat_history: List[Dict[str, str]] = None) -> QuerySpec | None:
    """
    Use LLM to adjust search parameters based on a new user instruction and recent chat history.

    Args:
        current_spec: Existing query spec as dict
        user_input: New user adjustment instruction
        chat_history: Optional recent chat messages as a list of {"role": "user"|"assistant", "content": str}

    Returns:
        QuerySpec: Updated query spec
    """
    try:
        llm_instance = llm.get_llm("adjust", temperature=0.2)

        # Clamp history to last 10 messages
        chat_history = chat_history or []
        recent_msgs = chat_history[-10:]

        # Prepare a compact history string
        def fmt(m):
            role = m.get("role", "user")
            content = m.get("content", "").strip()
            return f"{role.upper()}: {content}"

        history_text = "\n".join(fmt(m) for m in recent_msgs)

        conf_list = ", ".join(config.DEFAULT_CONFERENCES.keys())
        prompt = (
            "SYSTEM ROLE: You update a structured search spec for a recruitment/talent search engine.\n"
            "You MUST output STRICT JSON matching the QuerySpec schema (no extra keys, no comments, no prose).\n"
            "\n"
            "OBJECTIVE\n"
            "Given (1) the current JSON spec, (2) a new user instruction, and (3) recent conversation snippets,\n"
            "produce an UPDATED QuerySpec where ONLY the fields explicitly changed by the new instruction are modified.\n"
            "All other fields must remain identical to the current spec.\n"
            "\n"
            "SCHEMA (QuerySpec):\n"
            "{\n"
            "  \"top_n\": int,\n"
            "  \"years\": int[],\n"
            "  \"venues\": string[],\n"
            "  \"keywords\": string[],\n"
            "  \"must_be_current_student\": bool,\n"
            "  \"degree_levels\": string[],\n"
            "  \"author_priority\": string[],\n"
            "  \"extra_constraints\": string[]\n"
            "}\n"
            "\n"
            "PRECEDENCE & EDIT RULES (VERY IMPORTANT)\n"
            "1) New User Instruction > recent conversation context > Current Spec.\n"
            "2) If the instruction includes ADDITIVE language (e.g., \"also include X\", \"add Y\"), then UNION with the existing list.\n"
            "3) If it includes EXCLUSIVE language (e.g., \"only X\", \"strictly X\", \"limit to X\"), then REPLACE the list with exactly those items.\n"
            "4) If it includes NEGATION (e.g., \"exclude X\", \"not X\", \"no X\"), REMOVE those items from the list if present.\n"
            "5) If a field is NOT mentioned, DO NOT change it.\n"
            "6) For numbers in \"top_n\", parse the most salient integer in the instruction (\"~\", \"around\", \"at least\" → just use the integer).\n"
            "7) Years: extract explicit 4-digit years if present; if phrases like \"last 2 years\" appear, map to [CURRENT_YEAR, CURRENT_YEAR-1].\n"
            "   If years are not mentioned, DO NOT change them.\n"
            "8) must_be_current_student: set True if the instruction says \"current/enrolled/active students only\"; set False if it says\n"
            "   \"alumni allowed\", \"graduates ok\", \"postdocs ok\", or similar. If not mentioned, DO NOT change it.\n"
            "\n"
            "NORMALIZATION RULES\n"
            "- Venues canonicalization (case-insensitive → canonical UPPER names). Known venues include: {conf_list}.\n"
            "  Synonyms map to canonical: {\"NIPS\":\"NeurIPS\", \"The Web Conference\":\"WWW\", \"WWW\":\"WWW\"}.\n"
            "  Deduplicate while preserving the user-specified order.\n"
            "- Degree levels canonical set: [\"PhD\", \"MSc\", \"Master\", \"Graduate\", \"Undergraduate\", \"Bachelor\", \"Postdoc\"].\n"
            "  Map synonyms: {\"MS\":\"MSc\", \"M.S.\":\"MSc\", \"MEng\":\"Master\", \"BSc\":\"Bachelor\", \"BS\":\"Bachelor\"}.\n"
            "- Author priority canonical set: [\"first\", \"last\", \"corresponding\"]. Map synonyms: {\"lead\":\"first\", \"senior\":\"last\"}.\n"
            "- Keywords: trim whitespace, lower-case, deduplicate.\n"
            "\n"
            "CONSTRAINTS\n"
            "- ABSOLUTELY DO NOT invent defaults or remove existing values unless the instruction explicitly requests it or implies it\n"
            "  via exclusive/negation phrasing. If ambiguous, prefer ADD (union) rather than replace.\n"
            "- Output MUST be valid JSON for QuerySpec, including ALL fields. No nulls. No extra commentary.\n"
            "\n"
            "INPUTS\n"
            "=== Conversation (most recent last) ===\n"
            f"{history_text}\n"
            "\n"
            "=== Current Spec (JSON) ===\n"
            f"{json.dumps(current_spec, ensure_ascii=False)}\n"
            "\n"
            "=== New User Instruction ===\n"
            f"{user_input}\n"
            "\n"
            "OUTPUT FORMAT\n"
            "Return ONLY the final JSON for QuerySpec. No markdown, no code fences, no explanations.\n"
        )


        # Use schemas.QuerySpec for structured parsing
        adjusted = llm.safe_structured(llm_instance, prompt, schemas.QuerySpec)

        # If venues empty, apply sensible default
        if adjusted.venues == []:
            adjusted.venues = [
                "ICLR", "ICML", "NeurIPS", "ACL", "EMNLP", "NAACL",
                "KDD", "WWW", "AAAI", "IJCAI", "CVPR", "ECCV", "ICCV", "SIGIR"
            ]

        return adjusted
    except Exception as e:
        return None
        # print(f"LLM参数调整失败，返回原始参数: {e}")
        # # Fallback: try to minimally adjust obvious number for top_n
        # try:
        #     import re
        #     m = re.search(r"(\d+)\s*(?:candidates?|people|results?)", user_input.lower())
        #     spec_obj = schemas.QuerySpec(**current_spec)
        #     if m:
        #         spec_obj.top_n = int(m.group(1))
        #     return spec_obj
        # except Exception:
        #     # As a last resort, return current as QuerySpec
        #     try:
        #         return schemas.QuerySpec(**current_spec)
        #     except Exception:
        #         return schemas.QuerySpec()

def agent_classify_user_adjustment(current_spec: Dict[str, Any], user_input: str, chat_history: List[Dict[str, str]] | None = None) -> Dict[str, Any]:
    """
    Classify whether the user input is requesting a change to search parameters.

    Returns a dict: {"is_adjustment": bool, "help_instruction": str}
    If is_adjustment is False, help_instruction contains a concise instruction for the user.
    """
    try:
        llm_instance = llm.get_llm("classify", temperature=0.0)

        chat_history = chat_history or []
        recent_msgs = chat_history[-10:]

        def fmt(m):
            role = m.get("role", "user")
            content = m.get("content", "").strip()
            return f"{role.upper()}: {content}"

        history_text = "\n".join(fmt(m) for m in recent_msgs)

        prompt = (
            "SYSTEM: You classify if the user's new message is asking to ADJUST the search parameters (like top_n, years, venues, keywords, must_be_current_student, degree_levels, author_priority, extra_constraints) or not.\n"
            "Return STRICT JSON with keys: {\"is_adjustment\": bool, \"help_instruction\": string}.\n"
            "If the message is NOT an adjustment (e.g., greeting, question, generic feedback without parameters), set is_adjustment=false and provide a short, concrete help_instruction that tells the user exactly how to specify changes (one sentence).\n"
            "If it IS an adjustment, set is_adjustment=true and help_instruction=''.\n\n"
            "=== Conversation (most recent last) ===\n"
            f"{history_text}\n\n"
            "=== Current Spec (JSON) ===\n"
            f"{json.dumps(current_spec, ensure_ascii=False)}\n\n"
            "=== New User Message ===\n"
            f"{user_input}\n\n"
            "OUTPUT: JSON only."
        )

        result = llm.safe_structured(llm_instance, prompt, schemas.UserAdjustmentClassification)
        # Expecting UserAdjustmentClassification object
        if isinstance(result, schemas.UserAdjustmentClassification):
            is_adjustment = result.is_adjustment
            help_instruction = result.help_instruction if not is_adjustment else ""
            return {"is_adjustment": is_adjustment, "help_instruction": help_instruction}
        # Fallback
        is_adjustment = any(k in user_input.lower() for k in ["add", "remove", "only", "exclude", "top", "year", "venue", "keyword", "student", "degree", "author"])
        return {"is_adjustment": is_adjustment, "help_instruction": "Please specify what to change, e.g., 'top_n 15' or 'add keywords: computer vision'." if not is_adjustment else ""}
    except Exception as e:
        print(f"LLM分类失败, 返回原始参数: {e.message}")
        return {"is_adjustment": False, "help_instruction": "Tell me what to change, e.g., 'set top_n to 15' or 'add venues: ACL, EMNLP'."}

def agent_validate_search_request(user_input: str, chat_history: List[Dict[str, str]] | None = None) -> Dict[str, Any]:
    """
    Validate whether the user input contains sufficient information for a meaningful search.
    
    Returns a dict: {"is_valid_search": bool, "search_terms_found": List[str], 
                     "missing_elements": List[str], "suggestion": str}
    """
    try:
        llm_instance = llm.get_llm("validate", temperature=0.0)

        chat_history = chat_history or []
        recent_msgs = chat_history[-5:]  # Only look at recent context

        def fmt(m):
            role = m.get("role", "user")
            content = m.get("content", "").strip()
            return f"{role.upper()}: {content}"

        history_text = "\n".join(fmt(m) for m in recent_msgs)

        prompt = (
            "SYSTEM: You validate if the user's message contains enough information for a meaningful talent search.\n"
            "A valid search should contain at least one of:\n"
            "- Research areas/topics (e.g., 'machine learning', 'computer vision', 'NLP')\n"
            "- Academic terms (e.g., 'PhD students', 'researchers', 'graduate students')\n"
            "- Specific skills or expertise\n"
            "- Academic venues or conferences\n"
            "- Career stage or degree level\n\n"
            "Return STRICT JSON with keys: {\"is_valid_search\": bool, \"search_terms_found\": [str], \"missing_elements\": [str], \"suggestion\": str}.\n"
            "If valid, set is_valid_search=true and list the search terms found.\n"
            "If invalid, set is_valid_search=false, list what's missing, and provide a helpful suggestion.\n\n"
            "=== Recent Conversation ===\n"
            f"{history_text}\n\n"
            "=== User Message to Validate ===\n"
            f"{user_input}\n\n"
            "OUTPUT: JSON only."
        )

        result = llm.safe_structured(llm_instance, prompt, schemas.SearchValidationResult)
        
        if isinstance(result, schemas.SearchValidationResult):
            return {
                "is_valid_search": result.is_valid_search,
                "search_terms_found": result.search_terms_found,
                "missing_elements": result.missing_elements,
                "suggestion": result.suggestion
            }
        
        # Fallback
        has_research_terms = any(term in user_input.lower() for term in [
            "machine learning", "ai", "artificial intelligence", "computer vision", "nlp", 
            "natural language", "deep learning", "neural", "research", "phd", "student",
            "graduate", "academic", "paper", "publication", "conference", "journal"
        ])
        
        return {
            "is_valid_search": has_research_terms,
            "search_terms_found": [] if not has_research_terms else ["research terms detected"],
            "missing_elements": [] if has_research_terms else ["research areas", "academic context"],
            "suggestion": "Please specify what type of talent you're looking for, including research areas or academic background." if not has_research_terms else ""
        }
        
    except Exception as e:
        print(f"Search validation failed: {e}")
        return {
            "is_valid_search": False,
            "search_terms_found": [],
            "missing_elements": ["clear search criteria"],
            "suggestion": "Please describe what type of talent you're looking for, including research areas or academic background."
        }

def agent_diff_search_parameters(current_spec: Dict[str, Any], user_input: str, chat_history: List[Dict[str, str]] | None = None) -> QuerySpecDiff | None:
    """
    Use LLM to produce a PARTIAL update (diff) for QuerySpec. Only include fields that change.
    """
    try:
        llm_instance = llm.get_llm("adjust_diff", temperature=0.2)

        chat_history = chat_history or []
        recent_msgs = chat_history[-10:]

        def fmt(m):
            role = m.get("role", "user")
            content = m.get("content", "").strip()
            return f"{role.upper()}: {content}"

        history_text = "\n".join(fmt(m) for m in recent_msgs)

        conf_list = ", ".join(config.DEFAULT_CONFERENCES.keys())
        prompt = (
            "SYSTEM ROLE: You update a structured search spec for a recruitment/talent search engine.\n"
            "You MUST output STRICT JSON matching the QuerySpecDiff schema (omit fields that do not change).\n\n"
            "OBJECTIVE\n"
            "Given (1) the current JSON spec, (2) a new user instruction, and (3) recent conversation snippets,\n"
            "produce a PARTIAL QuerySpecDiff with ONLY the fields changed by the new instruction.\n\n"
            "SCHEMA (QuerySpecDiff): {"
            " 'top_n': int?, 'years': int[]?, 'venues': string[]?, 'keywords': string[]?, 'must_be_current_student': bool?, 'degree_levels': string[]?, 'author_priority': string[]?, 'extra_constraints': string[]? }\n\n"
            "EDIT RULES\n"
            "- ADDITIVE language (e.g., 'also include X', 'add Y'): union with existing list and return the NEW list for that field.\n"
            "- EXCLUSIVE language (e.g., 'only X', 'strictly X', 'limit to X'): replace the list with exactly those items.\n"
            "- NEGATION (e.g., 'exclude X', 'no X'): remove those items if present and return the NEW list.\n"
            "- If a field is NOT mentioned, DO NOT include it in the output.\n"
            "- Numbers: set 'top_n' to the salient integer.\n"
            "- Years: handle explicit years or phrases like 'last 2 years' to [CURRENT_YEAR, CURRENT_YEAR-1]. If not mentioned, omit.\n\n"
            "NORMALIZATION\n"
            f"- Venues canonicalization. Known venues include: {conf_list}. Map 'NIPS'->'NeurIPS', 'The Web Conference'->'WWW'. Deduplicate, preserve user order.\n"
            "- Degree levels canonical set: ['PhD','MSc','Master','Graduate','Undergraduate','Bachelor','Postdoc'] with common synonyms.\n"
            "- Author priority canonical set: ['first','last','corresponding'] (lead->first, senior->last).\n"
            "- Keywords: lower-case, trim, deduplicate.\n\n"
            "CONSTRAINTS\n"
            "- Output MUST be valid JSON for QuerySpecDiff. No markdown, no prose.\n\n"
            "INPUTS\n"
            "=== Conversation (most recent last) ===\n"
            f"{history_text}\n\n"
            "=== Current Spec (JSON) ===\n"
            f"{json.dumps(current_spec, ensure_ascii=False)}\n\n"
            "=== New User Instruction ===\n"
            f"{user_input}\n\n"
            "OUTPUT FORMAT\n"
            "Return ONLY the final JSON for QuerySpecDiff."
        )

        diff = llm.safe_structured(llm_instance, prompt, QuerySpecDiff)
        return diff
    except Exception:
        return None

def merge_query_spec_with_diff(base_spec: Dict[str, Any], diff: QuerySpecDiff) -> Dict[str, Any]:
    """Apply QuerySpecDiff fields onto base_spec and return a new dict."""
    try:
        updated = dict(base_spec)
        data = diff.dict(exclude_none=True)
        for k, v in data.items():
            updated[k] = v
        return updated
    except Exception:
        # Safe fallback: return original
        return base_spec

def node_parse_query(state: ResearchState) -> Dict[str, Any]:
    """
    Node function for parsing queries in the research workflow
    
    Args:
        state: Current research state
        
    Returns:
        Updated state with parsed query
    """
    # 这个函数用于工作流系统
    # 暂时直接返回状态
    return state