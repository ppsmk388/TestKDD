import streamlit as st
import json
import pandas as pd
from pathlib import Path
import sys
import copy
import plotly.graph_objects as go
import html
# Add the backend module to the path
sys.path.append(str(Path(__file__).parent.parent / "backend" / "talent_search_module"))

try:
    import agents
    from schemas import QuerySpec

    backend_available = True
except ImportError as e:
    print(f"TargetedSearch ImportError: {e}")
    backend_available = False

# Default values
DEFAULT_CONFERENCES = {
    "ICLR": "International Conference on Learning Representations",
    "ICML": "International Conference on Machine Learning",
    "NeurIPS": "Neural Information Processing Systems",
    "ACL": "Association for Computational Linguistics",
    "EMNLP": "Empirical Methods in Natural Language Processing",
    "NAACL": "North American Chapter of the Association for Computational Linguistics",
}
DEFAULT_YEARS = [2025, 2024, 2023]


def squash_top_gap():
    st.markdown(
        """
    <style>
    .appview-container .main .block-container{{
            padding-top: {padding_top}rem;    }}
    </style>
    """,
        unsafe_allow_html=True,
    )


def load_demo_data():
    """Load demo data from JSON file"""
    try:
        demo_file = Path(__file__).parent.parent / "backend" / "demo_data.json"
        with open(demo_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        # Don't call st.error here as it's at module level
        print(f"Error loading demo data: {e}")
        return []


# Chat processing state management
class ChatState:
    IDLE = "idle"
    VALIDATING = "validating"  # New state for search validation
    PREVIEW = "preview"
    SEARCHING = "searching"
    RESULTS = "results"


def get_current_state():
    """Get current chat state based on session state"""
    if st.session_state.get("awaiting_confirmation", False):
        return ChatState.SEARCHING
    elif st.session_state.get("show_results", False):
        return ChatState.RESULTS
    elif st.session_state.get("show_para_preview", False):
        return ChatState.PREVIEW
    elif st.session_state.get("validating_search", False):
        return ChatState.VALIDATING
    else:
        return ChatState.IDLE


def filter_chat_history_for_llm(chat_history):
    """Filter chat history to remove system messages before sending to LLM"""
    if not isinstance(chat_history, list):
        return []
    return [msg for msg in chat_history if msg.get("role") != "system"]


def process_user_message(user_input):
    """Process user message based on current state"""
    current_state = get_current_state()

    if current_state == ChatState.PREVIEW:
        handle_parameter_adjustment(user_input)
    elif current_state == ChatState.RESULTS:
        handle_results_feedback(user_input)
    elif current_state == ChatState.VALIDATING:
        handle_search_validation_response(user_input)
    else:
        handle_new_search_request(user_input)


def handle_parameter_adjustment(user_input):
    """Handle parameter adjustments when in preview state"""
    current_spec = st.session_state.query_spec.copy()
    user_lower = user_input.lower()

    # Handle satisfaction responses first
    if any(
        word in user_lower
        for word in ["satisfied", "good", "looks good", "perfect", "great", "excellent"]
    ):
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "🎉 Wonderful! I'm glad the parameters look good. Click 'Looks Good! Start Search' to proceed with the search.",
            }
        )
        return

    # Handle dissatisfaction or change requests
    if any(
        word in user_lower
        for word in [
            "not satisfied",
            "change",
            "different",
            "adjust",
            "modify",
            "not good",
        ]
    ):
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "I understand you'd like to make some changes. Please tell me specifically what you'd like to adjust. For example:<br>• 'Change the number of candidates to 15'<br>• 'Add computer vision as a research area'<br>• 'Only focus on PhD students'<br>• 'Include more recent years like 2022'",
            }
        )
        return

    # Try backend-powered adjustment
    if backend_available:
        try:
            recent_history = (
                filter_chat_history_for_llm(st.session_state.chat_history[-10:])
                if isinstance(st.session_state.get("chat_history", []), list)
                else []
            )

            # Step 1: classify whether the message is an adjustment
            cls = agents.agent_classify_user_adjustment(
                current_spec, user_input, recent_history
            )
            if isinstance(cls, dict) and not cls.get("is_adjustment", False):
                help_msg = cls.get(
                    "help_instruction",
                    "Please specify what you want to change, e.g., 'set top_n to 15' or 'add venues: ACL'.",
                )
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": help_msg}
                )
                return

            # Step 2: request a partial diff and merge
            diff = agents.agent_diff_search_parameters(
                current_spec, user_input, recent_history
            )
            if diff:
                merged = agents.merge_query_spec_with_diff(current_spec, diff)
                current_spec = merged

                # allow preview extracted search parameters card
                st.session_state.show_preview = False

                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": "✅ I've updated the search parameters based on your request.",
                    }
                )
            else:
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": "I couldn't determine what to change. For example, say 'top_n 15', 'add keywords: graph learning', or 'only venues: ACL, EMNLP'.",
                    }
                )
                return
        except Exception as e:
            # Fallback to simple heuristic adjustments if backend fails
            if not try_simple_adjustment(current_spec, user_input):
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": f"I encountered an error adjusting the parameters: {e}<br>Could you be more specific? For example, tell me what number of candidates you want, or which research areas to add/remove.",
                    }
                )
                return
    else:
        # Backend not available: minimal heuristic fallback
        if not try_simple_adjustment(current_spec, user_input):
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": "I'm not sure how to adjust the parameters based on that request. Could you be more specific? For example, tell me what number of candidates you want, or which research areas to add/remove.",
                }
            )
            return

    # Update the session state with adjusted parameters
    st.session_state.query_spec = current_spec
    st.session_state.show_preview = True
    st.session_state.show_results = False  # Hide old results
    # Reset preview_in_history so the updated parameters get added to chat history
    st.session_state.preview_in_history = False


def try_simple_adjustment(current_spec, user_input):
    """Try simple heuristic adjustments. Returns True if successful."""
    import re

    user_lower = user_input.lower()

    # Handle number adjustments
    number_match = re.search(r"(\d+)\s*(?:candidates?|people|results?)", user_lower)
    if number_match:
        new_count = int(number_match.group(1))
        current_spec["top_n"] = new_count
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": f"✅ Updated! I'll now search for {new_count} candidates. Here are the updated parameters:",
            }
        )
        return True

    return False


def handle_results_feedback(user_input):
    """Handle feedback when search results are shown"""
    user_lower = user_input.lower()

    # Handle satisfaction responses
    if any(
        word in user_lower
        for word in ["satisfied", "good", "looks good", "perfect", "great", "excellent"]
    ):
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "🎉 Wonderful! I'm glad you're satisfied with the search results. If you need to run another search with different criteria, just let me know what you're looking for!",
            }
        )
        return

    # Handle requests for new search
    if any(
        word in user_lower for word in ["new search", "different search", "start over"]
    ):
        # Reset to idle state
        st.session_state.show_results = False
        st.session_state.show_preview = False
        st.session_state.query_spec = None
        st.session_state.search_results = None
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "Sure! I've cleared the previous search. Please tell me what kind of talent you're looking for in your new search.",
            }
        )
        return

    # Handle general dissatisfaction - treat as new search request
    if any(
        word in user_lower
        for word in [
            "not satisfied",
            "change",
            "different",
            "adjust",
            "modify",
            "not good",
        ]
    ):
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "I understand the current results don't meet your needs. Let me help you create a new search. Please describe what you're looking for, and I'll extract new search parameters.",
            }
        )
        # Reset to allow new search
        st.session_state.show_results = False
        st.session_state.show_preview = False
        st.session_state.query_spec = None
        st.session_state.search_results = None
        return

    # Otherwise treat as a new search request
    handle_new_search_request(user_input)


def handle_search_validation_response(user_input):
    """Handle user response when in validation state"""
    # User is responding to validation feedback, treat as new search request
    st.session_state.validating_search = False
    handle_new_search_request(user_input)
    
    
def render_research_focus(research_focus:list, current_theme:str, text_color:str):
    if not research_focus:
        return

    # 主题自适配的颜色
    if current_theme == "dark":
        chip_bg     = "rgba(59,130,246,.15)"   # 蓝色半透明
        chip_border = "rgba(59,130,246,.35)"
        chip_fg     = "#e5e7eb"
        link_color  = "#93c5fd"
        section_fg  = "#e5e7eb"
        muted       = "#94a3b8"
    else:
        chip_bg     = "#eef2ff"
        chip_border = "#c7d2fe"
        chip_fg     = "#0f172a"
        link_color  = "#2563eb"
        section_fg  = "#0f172a"
        muted       = "#475569"

    chips_html = "".join(
        f'<span class="rf-chip">{html.escape(item)}</span>'
        for item in research_focus
    )

    st.markdown(
        f"""
        <style>
        .rf-wrap {{
            display:flex; flex-wrap:wrap; gap:.4rem;
            margin:.2rem 0 .5rem 0;
            overflow-wrap: break-word;
            word-wrap: break-word;
            hyphens: auto;
        }}
        .rf-chip {{
            display:inline-block;
            padding:.2rem .6rem;
            border-radius:9999px;
            background:{chip_bg};
            border:1px solid {chip_border};
            color:{chip_fg};
            font-size:.8rem; font-weight:600;
            line-height:1.2;
            white-space:nowrap;
            max-width: 100%;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        .rf-chip:hover {{ border-color:{link_color}; }}
        .section-title {{
            color:{section_fg};
            font-weight:700;
            margin-bottom: .3rem;
        }}
        .section-title span {{ color:{muted}; font-weight:700; }}

        /* Responsive breakpoints */
        @media (max-width: 768px) {{
            .rf-wrap {{ gap:.3rem; }}
            .rf-chip {{ font-size:.75rem; padding:.18rem .5rem; }}
        }}
        @media (max-width: 480px) {{
            .rf-wrap {{ gap:.25rem; }}
            .rf-chip {{ font-size:.7rem; padding:.15rem .4rem; }}
        }}
        </style>

        <div class="section-title">🔬 Research Focus:</div>
        <div class="rf-wrap">{chips_html}</div>
        """,
        unsafe_allow_html=True,
    )


def render_profiles(profiles:dict, current_theme:str, text_color:str):
    # 过滤空链接
    items = [(k, v.strip()) for k, v in (profiles or {}).items() if v and v.strip()]
    if not items:
        return

    icons = {
        "Homepage":"🏠", "Google Scholar":"📚", "X (Twitter)":"🐦",
        "LinkedIn":"💼", "GitHub":"💻", "OpenReview":"📝", "Stanford HAI":"🎓"
    }

    if current_theme == "dark":
        link_color = "#93c5fd"; link_hover = "#bfdbfe"; bullet = "#64748b"
    else:
        link_color = "#2563eb"; link_hover = "#1d4ed8"; bullet = "#94a3b8"

    links_html = "".join(
        f'<li><a href="{html.escape(url)}" target="_blank">'
        f'<span class="pr-ico">{icons.get(platform,"🔗")}</span>'
        f'{html.escape(platform)}</a></li>'
        for platform, url in items
    )

    st.markdown(
        f"""
        <style>
        .pr-title {{
            font-weight:700;
            margin:.2rem 0 .3rem 0;
            padding: 0;
        }}
        .pr-grid {{
            display:grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap:.3rem .5rem;
            margin:.2rem 0 .4rem 0;
            padding:0;
            list-style:none;
            width: 100%;
            box-sizing: border-box;
        }}
        .pr-grid li {{
            break-inside:avoid;
            padding:0;
            margin:0;
            min-width: 0; /* Allow flex items to shrink below content size */
        }}
        .pr-grid a {{
            color:{link_color};
            text-decoration:none;
            font-size:.85rem; font-weight:500;
            display:inline-flex; align-items:center; gap:.3rem;
            padding: .2rem .3rem;
            border-radius: 6px;
            transition: background-color 0.2s ease;
            word-break: break-word;
            overflow-wrap: break-word;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 100%;
        }}
        .pr-grid a:hover {{
            text-decoration:underline;
            color:{link_hover};
            background-color: rgba(0,0,0,0.05);
        }}
        .pr-ico {{
            width:1rem;
            text-align:center;
            flex-shrink: 0;
        }}

        /* Enhanced responsive breakpoints */
        @media (max-width: 768px) {{
            .pr-grid {{ grid-template-columns: repeat(2, 1fr); gap:.25rem .4rem; }}
            .pr-grid a {{ font-size:.8rem; gap:.25rem; }}
            .pr-ico {{ width:.9rem; }}
        }}
        @media (max-width: 480px) {{
            .pr-grid {{ grid-template-columns: 1fr; gap:.2rem .3rem; }}
            .pr-grid a {{ font-size:.75rem; gap:.2rem; }}
            .pr-ico {{ width:.8rem; }}
        }}
        @media (max-width: 360px) {{
            .pr-grid a {{ font-size:.7rem; }}
            .pr-ico {{ width:.7rem; }}
        }}
        </style>

        <div class="pr-title">🔗 Profiles:</div>
        <ul class="pr-grid">{links_html}</ul>
        """,
        unsafe_allow_html=True,
    )


def handle_new_search_request(user_input):
    """Handle new search requests"""
    if backend_available:
        # First validate if the input contains searchable content
        validation_result = agents.agent_validate_search_request(
            user_input,
            filter_chat_history_for_llm(st.session_state.get("chat_history", [])),
        )

        if not validation_result["is_valid_search"]:
            # Input doesn't contain enough searchable content
            st.session_state.validating_search = True
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": f"I need more specific information to help you find the right talent. {validation_result['suggestion']}<br><br>"
                    f"<strong>Missing elements:</strong> {', '.join(validation_result['missing_elements'])}<br>"
                    f"Please provide more details about what you're looking for.",
                }
            )
            return

        # Input is valid, proceed with parsing
        query_spec = agents.agent_parse_search_query(user_input)

        if query_spec:
            # Store the parsed query spec
            st.session_state.query_spec = query_spec.dict()
            st.session_state.show_preview = True
            st.session_state.search_query = user_input
            st.session_state.preview_in_history = False
            st.session_state.show_results = False  # Clear any previous results
            st.session_state.validating_search = False  # Clear validation state

            # Add AI response
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": "Great! I've analyzed your request and extracted the search parameters below. Please review them and let me know if they look correct, or if you'd like me to adjust anything.",
                }
            )
        else:
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": "I had trouble understanding your request. Could you please provide more details about the type of talent you're looking for? For example:<br>• Research areas of interest<br>• Degree level (PhD, Master's, etc.)<br>• Number of candidates needed<br>• Preferred conferences or publication venues",
                }
            )
    else:
        # Fallback to mock data
        mock_spec = {
            "top_n": 10,
            "years": [2025, 2024, 2023],
            "venues": ["ICLR", "ICML", "NeurIPS", "ACL", "EMNLP", "NAACL"],
            "keywords": ["machine learning", "artificial intelligence"],
            "must_be_current_student": True,
            "degree_levels": ["PhD", "Master"],
            "author_priority": ["first", "last"],
            "extra_constraints": [],
        }

        st.session_state.query_spec = mock_spec
        st.session_state.show_preview = True
        st.session_state.search_query = user_input
        st.session_state.preview_in_history = False
        st.session_state.show_results = False  # Clear any previous results

        # Add AI response
        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": "Great! I've analyzed your request and extracted the search parameters below. Please review them and let me know if they look correct, or if you'd like me to adjust anything.",
            }
        )


def render_targeted_search_page():
    """Render the enhanced targeted search page with MSRA demo"""
    current_theme = st.context.theme.type

    # Theme-specific styling
    if current_theme == "dark":
        header_style = "background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white;"
        card_style = "background: #1e293b; border: 2px solid #334155; color: #f1f5f9;"
        tag_style = "background: #1e40af; color: #dbeafe; border: 1px solid #3b82f6;"
        text_color = "#f1f5f9"
        success_bg = "#065f46"
        success_border = "#10b981"
        preview_bg = "#1e293b"
        preview_border = "#334155"

        user_message_background = "#5F656D"
        assistant_message_background = "rgb(44 47 53)"
        system_message_background = "#CF8627"
    else:
        header_style = "background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white;"
        card_style = "background: white; border: 2px solid #e1e5e9; color: #000000;"
        tag_style = "background: #e3f2fd; color: #1976d2; border: 1px solid #bbdefb;"
        text_color = "#495057"
        success_bg = "#d4edda"
        success_border = "#28a745"
        preview_bg = "#f8f9fa"
        preview_border = "#dee2e6"

        user_message_background = "#e3f2fd"
        assistant_message_background = "#f3e5f5"
        system_message_background = "#f8f9fa"
    squash_top_gap()

    # Main layout - Left side for search and preview, right side for results
    col1, col2 = st.columns([1, 1.4])

    with col1:
        # Initialize chat history if not exists
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        if "awaiting_confirmation" not in st.session_state:
            st.session_state.awaiting_confirmation = False
        if "preview_in_history" not in st.session_state:
            st.session_state.preview_in_history = False

        # Chat History Display
        chat_container = st.container()

        with chat_container:
            # Display chat history
            for i, message in enumerate(st.session_state.chat_history):
                if message["role"] == "user":
                    # User message
                    st.markdown(
                        f"""
                    <div style="
                        background: {user_message_background};
                        border-radius: 15px 15px 5px 15px;
                        padding: 1rem;
                        margin: 0.5rem 0 0.5rem 2rem;
                        border-left: 4px solid {user_message_background};
                    ">
                        <strong>👤 You:</strong><br>
                        {message["content"]}
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                elif message["role"] == "assistant":
                    # Assistant message
                    st.markdown(
                        f"""
                    <div style="
                        border-radius: 15px 15px 15px 5px;
                        padding: 1rem;
                        margin: 0.5rem 2rem 0.5rem 0;
                        border-left: 4px
                    ">
                        <strong>🤖 AI Assistant:</strong><br>
                        {message["content"]}
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                elif message["role"] == "system":
                    # System message (search parameters, progress, etc.) - neutral styling
                    st.markdown(
                        f"""
                    <div style="
                        margin: 0.5rem 0;
                    ">
                        {message["content"]}
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

        # Show search parameters if available
        if st.session_state.get("show_preview", False) and st.session_state.get(
            "query_spec"
        ):
            query_spec = st.session_state.query_spec

            # Display extracted parameters in a nice format
            params_html = "<h4>📊 Extracted Search Parameters:</h4>"

            if query_spec.get("top_n"):
                params_html += (
                    f"<p><strong>👥 Candidates:</strong> {query_spec['top_n']}</p>"
                )

            kw_bg = "#536833"
            kw_border = "#334155"
            kw_color = "#dbeafe"
            if query_spec.get("keywords"):
                # Theme-specific tag styling for research areas
                if current_theme == "dark":
                    kw_bg = "#536833"
                    kw_border = "#334155"
                    kw_color = "#dbeafe"
                else:
                    kw_bg = "#e3f2fd"
                    kw_border = "#bbdefb"
                    kw_color = "#1976d2"
                keywords_str = ", ".join(
                    [
                        f"<span style='background: {kw_bg}; color: {kw_color}; border: 1px solid {kw_border}; padding: 2px 6px; border-radius: 10px; font-size: 0.9em;'>{k}</span>"
                        for k in query_spec["keywords"]
                    ]
                )
                params_html += (
                    f"<p><strong>🔬 Research Areas:</strong> {keywords_str}</p>"
                )

            if query_spec.get("degree_levels"):
                degrees_str = ", ".join(
                    [
                        f"<span style='background: {kw_bg}; color: {kw_color}; border: 1px solid {kw_border}; padding: 2px 6px; border-radius: 10px; font-size: 0.9em;'>{d}</span>"
                        for d in query_spec["degree_levels"]
                    ]
                )
                params_html += f"<p><strong>🎓 Degrees:</strong> {degrees_str}</p>"

            # Add preview to chat history once so it persists
            if not st.session_state.get("preview_in_history", False):
                st.session_state.preview_in_history = True

                st.session_state.chat_history.append(
                    {
                        "role": "system",
                        "content": f"""
                    <div style="
                        background: {preview_bg};
                        border: 1px solid {preview_border};
                        border-radius: 10px;
                        padding: 1rem;
                        margin: 0.5rem 0;
                    ">
                        {params_html}
                    </div>
                    """,
                    }
                )

            # Always render the preview card
            preview_card_html = f"""
            <div style="
                background: {preview_bg};
                border: 1px solid {preview_border};
                border-radius: 10px;
                padding: 1rem;
                margin: 0.5rem 0;
            ">
                {params_html}
            </div>
            """

            # show the preview card in html
            st.markdown(preview_card_html, unsafe_allow_html=True)

            # default session state set show_para_preview = True
            st.session_state.show_para_preview = True

            # Confirmation buttons (always visible while awaiting confirmation)
            if not st.session_state.get("awaiting_confirmation", False):
                col_confirm1, col_confirm2 = st.columns(2)
                with col_confirm1:
                    if st.button(
                        "✅ Looks Good! Start Search",
                        type="primary",
                        use_container_width=True,
                    ):
                        # Add confirmation to chat
                        st.session_state.chat_history.append(
                            {
                                "role": "user",
                                "content": "✅ Yes, these parameters look good. Please start the search!",
                            }
                        )
                        st.session_state.awaiting_confirmation = True
                        st.session_state.show_preview = False

                        st.session_state.show_para_preview = False

                        st.rerun()

                with col_confirm2:
                    if st.button(
                        "🔄 Let me adjust something",
                        type="secondary",
                        use_container_width=True,
                    ):
                        # Add adjustment request to chat
                        st.session_state.chat_history.append(
                            {
                                "role": "user",
                                "content": "🔄 I'd like to make some adjustments to these parameters.",
                            }
                        )
                        st.session_state.chat_history.append(
                            {
                                "role": "assistant",
                                "content": "Sure! Please tell me what you'd like to change. You can say things like:<br>• 'Change the number of candidates to 15'<br>• 'Add computer vision as a research area'<br>• 'Remove Master's degree and only focus on PhD'<br>• 'Include papers from 2022 as well'",
                            }
                        )
                        # Keep in preview state so next message will be handled as adjustment
                        # Ensure we don't re-add the preview card to chat history
                        st.session_state.preview_in_history = False

                        st.session_state.show_preview = False

                        st.session_state.show_para_preview = True
                        st.rerun()

        # Execute search if confirmed
        if st.session_state.get("awaiting_confirmation", False):
            # Add AI response and start search
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": "🚀 Perfect! Starting the targeted search now. This may take a few moments...",
                }
            )

            # Show search progress
            with st.spinner("🔄 Running targeted search..."):
                progress_bar = st.progress(0)
                status_text = st.empty()

                try:
                    if backend_available:
                        # Use backend module
                        status_text.text("🔍 Analyzing search parameters...")
                        progress_bar.progress(25)

                        # Convert to QuerySpec
                        query_spec = st.session_state.query_spec
                        cp_query_spec = query_spec.copy()
                        search_query_spec = QuerySpec(**cp_query_spec)

                        status_text.text("📊 Searching academic databases...")
                        progress_bar.progress(50)

                        # Execute search using backend module
                        results = agents.agent_execute_search(search_query_spec)

                        if results is not None:
                            status_text.text("🏆 Ranking and filtering candidates...")
                            progress_bar.progress(75)

                            # Store results and update state
                            st.session_state.search_results = results
                            st.session_state.show_preview = False
                            st.session_state.show_results = True
                            st.session_state.awaiting_confirmation = False

                            status_text.text("✅ Search complete!")
                            progress_bar.progress(100)

                            # Generate AI summary of results
                            try:
                                if backend_available:
                                    # Use backend to generate summary
                                    summary = agents.agent_generate_search_summary(
                                        results, query_spec
                                    )
                                    if summary:
                                        st.session_state.search_summary = summary
                                    else:
                                        st.session_state.search_summary = f"I found {len(results)} candidates that match your criteria. The results include researchers from various institutions working on your specified areas of interest."
                                else:
                                    # Generate a mock summary
                                    top_areas = []
                                    for candidate in results[:3]:
                                        areas = candidate.get("Research Focus", [])
                                        top_areas.extend(areas[:2])

                                    unique_areas = list(set(top_areas))[:4]
                                    areas_text = (
                                        ", ".join(unique_areas)
                                        if unique_areas
                                        else "machine learning and AI"
                                    )

                                    st.session_state.search_summary = f"Great! I found {len(results)} promising candidates for you. The search returned researchers specializing in {areas_text}. Most candidates are PhD students or recent graduates from top universities, with strong publication records at premier conferences. The results include both rising stars and established researchers who could be excellent fits for your requirements."
                            except Exception as e:
                                st.session_state.search_summary = f"I found {len(results)} candidates that match your criteria. Please review the detailed results on the right."

                            # Add completion message with summary to chat
                            st.session_state.chat_history.append(
                                {
                                    "role": "assistant",
                                    "content": f"✅ Search Completed!\n\n📊 Summary:{st.session_state.search_summary}\n\nYou can review all {len(results)} candidates in the results panel on the right. Are you satisfied with these results, or would you like me to adjust the search parameters?",
                                }
                            )

                            st.rerun()
                        else:
                            st.error("Search failed. Please try again.")
                            progress_bar.empty()
                            status_text.empty()
                    else:
                        # Fallback to mock data
                        import time

                        status_messages = [
                            "🔍 Analyzing search parameters...",
                            "📊 Searching academic databases...",
                            "🏆 Ranking and filtering candidates...",
                            "✅ Search complete!",
                        ]

                        for i in range(4):
                            progress_bar.progress((i + 1) * 25)
                            status_text.text(status_messages[i])
                            time.sleep(0.8)

                        # Load demo data and store in session state
                        demo_data = load_demo_data()
                        st.session_state.search_results = demo_data
                        st.session_state.show_preview = False
                        st.session_state.show_results = True
                        st.session_state.awaiting_confirmation = False

                        # Generate AI summary of results
                        try:
                            # Generate a mock summary for demo data
                            top_areas = []
                            for candidate in demo_data[:3]:
                                areas = candidate.get("Research Focus", [])
                                top_areas.extend(areas[:2])

                            unique_areas = list(set(top_areas))[:4]
                            areas_text = (
                                ", ".join(unique_areas)
                                if unique_areas
                                else "machine learning and AI"
                            )

                            st.session_state.search_summary = f"Excellent! I found {len(demo_data)} promising candidates for you. The search returned researchers specializing in {areas_text}. Most candidates are PhD students or recent graduates from top universities, with strong publication records at premier conferences. The results include both rising stars and established researchers who could be excellent fits for your requirements."
                        except Exception as e:
                            st.session_state.search_summary = f"I found {len(demo_data)} candidates that match your criteria. Please review the detailed results on the right."

                        # Add completion message with summary to chat
                        st.session_state.chat_history.append(
                            {
                                "role": "assistant",
                                "content": f"✅ **Search Completed!**\n\n📊 **Summary:** {st.session_state.search_summary}\n\nYou can review all {len(demo_data)} candidates in the results panel on the right. Are you satisfied with these results, or would you like me to adjust the search parameters?",
                            }
                        )

                        st.rerun()

                except Exception as e:
                    st.error(f"Error during search: {e}")
                    progress_bar.empty()
                    status_text.empty()

        # Chat Input
        st.markdown("---")

        # Text input for new messages
        if not st.session_state.get("awaiting_confirmation", False):
            # If previous send requested a clear, do it BEFORE widget instantiation
            if st.session_state.get("clear_chat_input", False):
                st.session_state.chat_input = ""
                st.session_state.clear_chat_input = False

            user_input = st.text_area(
                "💬 Your message:",
                height=400,
                placeholder="Describe the talent you're looking for, or ask me to adjust the search parameters...",
                key="chat_input",
            )

            col_send1, col_send2 = st.columns([2, 1])

            with col_send1:
                if st.button(
                    "📤 Send Message", type="primary", use_container_width=True
                ):
                    if user_input and user_input.strip():
                        cp_user_input = copy.deepcopy(user_input)

                        # request clearing the input on next rerun (must happen before widget instantiation)
                        st.session_state.clear_chat_input = True

                        # Add user message to chat history
                        st.session_state.chat_history.append(
                            {"role": "user", "content": cp_user_input}
                        )

                        # Check if OpenAI API key is set
                        if not st.session_state.get("openai_api_key"):
                            st.session_state.chat_history.append(
                                {
                                    "role": "assistant",
                                    "content": "⚠️ **OpenAI API Key Required**<br>Please enter your OpenAI API key in the sidebar settings (🛠️ Settings → API Configuration) to use the AI-powered search features.",
                                }
                            )
                            st.rerun()

                        # Process the message
                        with st.spinner("🤖 AI is thinking..."):
                            try:
                                process_user_message(cp_user_input)
                                st.rerun()

                            except Exception as e:
                                st.session_state.chat_history.append(
                                    {
                                        "role": "assistant",
                                        "content": f"I encountered an error while processing your request: {e}<br>Please try again or rephrase your query.",
                                    }
                                )
                                st.rerun()
                    else:
                        st.warning("Please enter a message!")

            with col_send2:
                if st.button(
                    "🔄 Clear Chat", type="secondary", use_container_width=True
                ):
                    st.session_state.chat_history = []
                    st.session_state.show_preview = False
                    st.session_state.query_spec = None
                    st.session_state.search_query = None
                    st.session_state.awaiting_confirmation = False
                    st.session_state.show_para_preview = False
                    st.session_state.show_results = False
                    st.session_state.validating_search = False

                    if "preview_in_history" in st.session_state:
                        del st.session_state.preview_in_history
                    if "candidate_count" in st.session_state:
                        del st.session_state.candidate_count
                    st.rerun()

    with col2:
        # Results Section - Right side for search results
        st.markdown("### 📊 Search Results")

        # Check if we should show results
        if st.session_state.get("show_results", False) and st.session_state.get(
            "search_results"
        ):
            results = st.session_state.search_results

            # Handle both DataFrame and list types
            if isinstance(results, pd.DataFrame):
                results = results.to_dict("records") if not results.empty else []

            if results and len(results) > 0:
                # # AI Summary Section at the top
                # if st.session_state.get("search_summary"):
                #     st.markdown(
                #         f"""
                #     <div style="
                #         background: {preview_bg};
                #         border: 2px solid {preview_border};
                #         border-radius: 15px;
                #         padding: 1.5rem;
                #         margin: 0 0 1.5rem 0;
                #     ">
                #         <h4 style="margin: 0 0 1rem 0; color: {text_color};">🤖 AI Analysis Summary</h4>
                #         <p style="margin: 0; color: {text_color}; line-height: 1.6;">
                #             {st.session_state.search_summary}
                #         </p>
                #     </div>
                #     """,
                #         unsafe_allow_html=True,
                #     )

                # Display each candidate
                for i, candidate in enumerate(results, 1):
                    name = candidate.get("Name", "Unknown")
                    role = candidate.get("Current Role & Affiliation", "N/A")
                    research_focus = candidate.get("Research Focus", [])
                    profiles = candidate.get("Profiles", {})
                    total_score = candidate.get("Total Score", "N/A")

                    # Create candidate card with three-column layout
                    with st.expander(f"#{i} {name}", expanded=True):
                        # Three-column layout: Left (name/role/score), Middle (radar), Right (research focus/profiles)
                        left_col, middle_col, right_col = st.columns([1.2, 1.5, 1.3])

                        # Left Column: Name, Role, and Final Score
                        with left_col:
                            st.markdown(f"### {name}")
                            st.markdown(f"**📍 Role:** {role}")

                            # Final Score with enhanced styling
                            if total_score != "N/A":
                                score_percentage = (total_score / 35) * 100
                                score_color = "#10b981" if score_percentage >= 80 else "#f59e0b" if score_percentage >= 60 else "#ef4444"

                                st.markdown(
                                    f"""
                                <div style="
                                    background: {'#065f46' if current_theme == 'dark' else '#d1fae5'};
                                    border: 2px solid {score_color};
                                    border-radius: 12px;
                                    padding: 1rem;
                                    text-align: center;
                                    margin: 1rem 0;
                                    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
                                ">
                                    <div style="font-size: 0.9rem; color: {text_color}; margin-bottom: 0.5rem;">Final Score</div>
                                    <div style="font-size: 2rem; font-weight: bold; color: {score_color};">{total_score}/35</div>
                                    <div style="font-size: 0.8rem; color: {text_color}; margin-top: 0.5rem;">({score_percentage:.1f}%)</div>
                                </div>
                                """,
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.markdown(
                                    f"""
                                <div style="
                                    background: {'#374151' if current_theme == 'dark' else '#f3f4f6'};
                                    border: 2px solid {'#6b7280' if current_theme == 'dark' else '#d1d5db'};
                                    border-radius: 12px;
                                    padding: 1rem;
                                    text-align: center;
                                    margin: 1rem 0;
                                ">
                                    <div style="font-size: 0.9rem; color: {text_color};">Final Score</div>
                                    <div style="font-size: 2rem; font-weight: bold; color: {'#9ca3af' if current_theme == 'dark' else '#6b7280'};">N/A</div>
                                </div>
                                """,
                                    unsafe_allow_html=True,
                                )

                        # Middle Column: Radar Chart (smaller and better text)
                        with middle_col:
                            radar = candidate.get("Radar")
                            if isinstance(radar, dict) and len(radar) > 0:
                                categories = list(radar.keys())
                                values = [radar[k] for k in categories]

                                # Enhanced label wrapping for better readability
                                def _wrap_label(text):
                                    if len(text) > 12:
                                        # Split on common separators first
                                        if " & " in text:
                                            return text.replace(" & ", " &<br>")
                                        elif " " in text:
                                            words = text.split(" ")
                                            if len(words) > 1:
                                                mid = len(words) // 2
                                                return " ".join(words[:mid]) + "<br>" + " ".join(words[mid:])
                                    return text

                                display_categories = [_wrap_label(c) for c in categories]
                                # Close the loop for radar chart
                                categories_closed = display_categories + [display_categories[0]]
                                values_closed = values + [values[0]]
                            
                                fig = go.Figure()
                                fig.add_trace(
                                    go.Scatterpolar(
                                        r=values_closed,
                                        theta=categories_closed,
                                        fill="toself",
                                        name="Profile",
                                        line=dict(color="#667eea", width=2),
                                        fillcolor="rgba(102, 126, 234, 0.2)"
                                    )
                                )
                                # Add padding to prevent text from being covered
                                pad = 0.08  # 8% padding

                                fig.update_layout(
                                    font=dict(size=13, family="Arial, sans-serif"),
                                    hoverlabel=dict(font_size=16, font_family="Arial, sans-serif"),
                                    # height=300,
                                    # width=360,  # Fixed width to prevent squeezing
                                    margin=dict(l=70, r=70, t=40, b=55),  # Increased margins
                                    polar=dict(
                                        # Shrink polar plot domain to avoid edge crowding
                                        domain=dict(x=[pad, 1 - pad], y=[pad + 0.02, 1 - pad]),
                                        radialaxis=dict(
                                            visible=True,
                                            range=[0, 5],
                                            ticks="outside",
                                            ticklen=6,
                                            tickfont=dict(size=12, color=text_color),
                                            gridcolor="rgba(0,0,0,0.1)",
                                            linecolor="rgba(0,0,0,0.2)"
                                        ),
                                        angularaxis=dict(
                                            tickfont=dict(size=12, color=text_color),
                                            rotation=90,
                                            direction="clockwise",
                                            layer="above traces"  # Labels always above traces
                                        ),
                                        bgcolor="rgba(0,0,0,0)"
                                    ),
                                    showlegend=False,
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    plot_bgcolor="rgba(0,0,0,0)"
                                )
                                st.plotly_chart(
                                    fig,
                                    use_container_width=False,  # Fixed width to prevent text squeezing
                                    config={
                                        "displayModeBar": True,
                                        "displaylogo": False,
                                        "scrollZoom": True,  # Enabled zoom functionality
                                        "doubleClick": "reset",
                                        "modeBarButtonsToAdd": ["zoomIn", "zoomOut", "resetScale"],
                                        "modeBarButtonsToRemove": ["pan", "select", "lasso", "autoScale"]
                                    },
                                )
                            else:
                                st.markdown(
                                    """
                                <div style="
                                    height: 300px;
                                    display: flex;
                                    align-items: center;
                                    justify-content: center;
                                    background: rgba(0,0,0,0.05);
                                    border-radius: 10px;
                                    color: #6b7280;
                                    font-style: italic;
                                ">
                                    No radar data available
                                </div>
                                """,
                                    unsafe_allow_html=True,
                                )

                        # Right Column: Research Focus and Profiles
                        with right_col:
                            # Research Focus
                            render_research_focus(research_focus, current_theme, text_color)

                            # Profiles
                            render_profiles(profiles, current_theme, text_color)

                        # Add notable achievements at the bottom spanning all columns
                        notable = candidate.get("Notable", "")
                        if notable:
                            st.markdown("---")
                            st.markdown(
                                f"""
                            <div style="
                                background: {success_bg};
                                color: {'#dbeafe' if current_theme == 'dark' else '#155724'};
                                padding: 1rem;
                                border-radius: 10px;
                                border-left: 4px solid {success_border};
                                margin: 1rem 0;
                                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                            ">
                                <strong>🌟 Notable Achievements:</strong><br>
                                {notable}
                            </div>
                            """,
                                unsafe_allow_html=True,
                            )

                # Export options
                st.markdown("### 📤 Export Results")

                col2_1, col2_2 = st.columns(2)

                with col2_1:
                    if st.button(
                        "📊 Export as CSV", type="secondary", use_container_width=True
                    ):
                        # Convert to DataFrame for CSV export
                        df_data = []
                        for candidate in results:
                            df_data.append(
                                {
                                    "Name": candidate.get("Name", ""),
                                    "Current Role & Affiliation": candidate.get(
                                        "Current Role & Affiliation", ""
                                    ),
                                    "Research Focus": ", ".join(
                                        candidate.get("Research Focus", [])
                                    ),
                                    "Notable": candidate.get("Notable", ""),
                                    "Homepage": candidate.get("Profiles", {}).get(
                                        "Homepage", ""
                                    ),
                                    "Google Scholar": candidate.get("Profiles", {}).get(
                                        "Google Scholar", ""
                                    ),
                                    "GitHub": candidate.get("Profiles", {}).get(
                                        "GitHub", ""
                                    ),
                                    "LinkedIn": candidate.get("Profiles", {}).get(
                                        "LinkedIn", ""
                                    ),
                                }
                            )

                        df = pd.DataFrame(df_data)
                        csv = df.to_csv(index=False)
                        st.download_button(
                            label="💾 Download CSV",
                            data=csv,
                            file_name="msra_targeted_search_results.csv",
                            mime="text/csv",
                            use_container_width=True,
                        )

                with col2_2:
                    if st.button(
                        "📋 Export as JSON", type="secondary", use_container_width=True
                    ):
                        json_data = json.dumps(results, indent=2, ensure_ascii=False)
                        st.download_button(
                            label="💾 Download JSON",
                            data=json_data,
                            file_name="msra_targeted_search_results.json",
                            mime="application/json",
                            use_container_width=True,
                        )

                # Analytics section
                st.markdown("---")
                st.markdown("### 📈 Search Analytics")

                col3_1, col3_2, col3_3, col3_4 = st.columns(4)

                with col3_1:
                    st.metric("Total Candidates", len(results))

                with col3_2:
                    # Count PhD candidates
                    phd_count = sum(
                        1
                        for r in results
                        if "ph" in r.get("Current Role & Affiliation").lower()
                    )
                    st.metric("PhD Candidates", phd_count)

                with col3_3:
                    # Count candidates with GitHub
                    github_count = sum(
                        1 for r in results if r.get("Profiles", {}).get("GitHub", "")
                    )
                    st.metric("With GitHub", github_count)

                with col3_4:
                    # Count candidates with publications
                    pub_count = sum(1 for r in results if r.get("Notable", ""))
                    st.metric("With Notable Work", pub_count)

        else:
            # Empty state - show when no results yet
            st.info(
                "🔍 Click 'Run Search Preview' to analyze your query and configure search parameters"
            )
            st.markdown(
                """
            <div style="text-align: center; padding: 2rem;">
                <div style="font-size: 3rem; margin-bottom: 1rem;">🎯</div>
                <p style="color: #6c757d;">This demo will show example results from our MSRA talent database</p>
            </div>
            """,
                unsafe_allow_html=True,
            )


def apply_targeted_search_styles():
    """Apply custom CSS for targeted search page"""
    st.markdown(
        """
    <style>
    /* Enhanced button styling for targeted search */
    .stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        border: none !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1) !important;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(0,0,0,0.2) !important;
    }
    
    /* Primary button with gradient */
    .stButton > button[data-testid="baseButton-primary"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
    }
    
    /* Secondary button styling */
    .stButton > button[data-testid="baseButton-secondary"] {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%) !important;
        color: white !important;
    }
    
    /* Progress bar styling */
    .stProgress > div > div > div {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    }
    
    /* Text area styling */
    .stTextArea > div > div > textarea {
        border-radius: 10px !important;
        border: 2px solid #e1e5e9 !important;
        transition: all 0.3s ease !important;
    }
    
    .stTextArea > div > div > textarea:focus {
        border-color: #667eea !important;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1) !important;
    }
    
    /* Multiselect styling */
    .stMultiSelect > div > div > div {
        border-radius: 10px !important;
        border: 2px solid #e1e5e9 !important;
    }
    
    /* Slider styling */
    .stSlider > div > div > div > div {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    }
    
    /* Slider track styling */
    .stSlider > div > div > div {
        background: #e1e5e9 !important;
        border-radius: 10px !important;
    }
    
    /* Slider thumb styling */
    .stSlider > div > div > div > div {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: 2px solid white !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3) !important;
    }
    
    /* Slider tick bar min/max labels styling for both themes */
    [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {
        background: rgba(255, 255, 255, 0.9) !important;
        color: #1e293b !important;
        padding: 4px 8px !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.875rem !important;
        border: 1px solid rgba(0, 0, 0, 0.1) !important;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1) !important;
        backdrop-filter: blur(10px) !important;
    }
    
    /* Dark theme specific styling for slider labels */
    [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {
        background: rgba(255, 255, 255, 0.95) !important;
        color: #0f172a !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1) !important;
    }
    
    /* Light theme specific styling for slider labels */
    [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {
        background: rgba(255, 255, 255, 0.95) !important;
        color: #1e293b !important;
        border: 1px solid rgba(0, 0, 0, 0.1) !important;
        text-shadow: 0 1px 2px rgba(255, 255, 255, 0.8) !important;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )
