import streamlit as st
import json
import pandas as pd
import time

# Default groups data
DEFAULT_GROUPS = {
    "domestic": {
        "name": "Domestic",
        "sources": [
            {"name": "机器之心", "url": "https://www.jiqizhixin.com/", "type": "news", "description": "AI科技媒体"},
            {"name": "新智源", "url": "https://link.baai.ac.cn/@AI_era", "type": "news", "description": "AI时代资讯"},
            {"name": "量子位", "url": "https://www.qbitai.com/", "type": "news", "description": "AI科技资讯"}
        ],
        "description": "Chinese AI news and media platforms",
        "color": "#667eea"
    },
    "international": {
        "name": "International",
        "sources": [
            {"name": "Synced Review", "url": "https://syncedreview.com/", "type": "news", "description": "AI Technology & Industry Review"},
            {"name": "Huggingface Trending Papers", "url": "https://huggingface.co/papers/trending", "type": "research", "description": "Trending ML papers on Hugging Face"},
            {"name": "Huggingface Blog", "url": "https://huggingface.co/blog", "type": "blog", "description": "Hugging Face blog and updates"},
            {"name": "AI Weekly", "url": "https://aiweekly.co/", "type": "newsletter", "description": "Weekly AI news and insights"},
            {"name": "TechCrunch AI", "url": "https://techcrunch.com/category/artificial-intelligence/", "type": "news", "description": "TechCrunch AI coverage"}
        ],
        "description": "International AI news, research, and technology media platforms",
        "color": "#4facfe"
    }
}

def load_groups():
    if "trend_groups" not in st.session_state:
        st.session_state.trend_groups = DEFAULT_GROUPS.copy()
    return st.session_state.trend_groups

def save_groups(groups):
    st.session_state.trend_groups = groups

def render_trend_groups_page():
    """Render the main trend groups page"""
    
    # Action buttons row
    col_actions1, col_actions2 = st.columns(2)

    with col_actions1:
        if st.button("➕ Create New Group", key="create_new_trend_group", type="primary", use_container_width=True):
            st.session_state.current_page = "edit_trend_group"
            st.session_state.editing_group = None
            # Force clear any cached state and rerun
            st.session_state.page_changed = True
            st.rerun()

    with col_actions2:
        if st.button("📋 View Existing Reports", key="view_trend_reports", type="primary", use_container_width=True):
            st.session_state.current_page = "view_trend_reports"
            # Force clear any cached state and rerun
            st.session_state.page_changed = True
            st.rerun()

    st.markdown("---")

    # Load and display groups
    groups = load_groups()
    
    # Groups grid layout
    st.markdown("### 🎯 Trend Groups")
    
    # Create a responsive grid layout
    group_ids = list(groups.keys())
    num_groups = len(group_ids)
    
    # Calculate optimal grid layout
    if num_groups <= 3:
        cols = st.columns(num_groups)
    elif num_groups <= 6:
        cols = st.columns(3)
    else:
        cols = st.columns(4)
    
    for i, group_id in enumerate(group_ids):
        group_data = groups[group_id]
        col_idx = i % len(cols)
        
        with cols[col_idx]:
            # Group card
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {group_data['color']}15 0%, {group_data['color']}05 100%);
                border: 2px solid {group_data['color']};
                border-radius: 15px;
                padding: 1.5rem;
                margin: 1rem 0;
                transition: all 0.3s ease;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            ">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <h3 style="margin: 0; color: {group_data['color']}; font-size: 1.3rem;">{group_data['name']}</h3>
                    <div style="
                        background: {group_data['color']};
                        color: white;
                        padding: 0.3rem 0.8rem;
                        border-radius: 20px;
                        font-size: 0.8rem;
                        font-weight: bold;
                    ">
                        {len(group_data['sources'])} sources
                    </div>
                </div>
                <p style="margin: 0 0 1rem 0; color: #666; font-size: 0.9rem;">{group_data['description']}</p>
                <div style="display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1rem;">
            """, unsafe_allow_html=True)
            
            # Show first 3 sources as preview
            for source in group_data['sources'][:3]:
                st.markdown(f"""
                <div style="
                    background: {group_data['color']}20;
                    border: 1px solid {group_data['color']}40;
                    padding: 0.3rem 0.6rem;
                    border-radius: 12px;
                    font-size: 0.8rem;
                    color: {group_data['color']};
                ">
                    {source['name']}
                </div>
                """, unsafe_allow_html=True)
            
            if len(group_data['sources']) > 3:
                st.markdown(f"""
                <div style="
                    background: {group_data['color']}20;
                    border: 1px solid {group_data['color']}40;
                    padding: 0.3rem 0.6rem;
                    border-radius: 12px;
                    font-size: 0.8rem;
                    color: {group_data['color']};
                ">
                    +{len(group_data['sources']) - 3} more
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("</div></div>", unsafe_allow_html=True)
            
            # Action buttons for each group
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("✏️ Edit", key=f"edit_{group_id}", use_container_width=True):
                    st.session_state.current_page = "edit_trend_group"
                    st.session_state.editing_group = group_id
                    st.rerun()

            with col_btn2:
                if st.button("📊 Generate Report", key=f"report_{group_id}", use_container_width=True):
                    st.session_state.current_page = "generate_trend_report"
                    st.session_state.selected_group = group_id
                    # Force clear any cached state and rerun
                    st.session_state.page_changed = True
                    st.rerun()

def render_edit_trend_group_page():
    """Render the edit trend group page"""

    # Back button
    if st.button("← Back to Groups", key="back_to_groups_edit", type="secondary"):
        st.session_state.current_page = "trend_groups"
        st.session_state.page_changed = True
        st.rerun()

    # Page header
    is_edit = st.session_state.get('editing_group') is not None
    if is_edit:
        st.markdown("### ✏️ Edit Trend Group")
    else:
        st.markdown("### ➕ Create New Trend Group")
    
    # Load groups
    groups = load_groups()
    editing_group_id = st.session_state.get('editing_group')
    
    if editing_group_id and editing_group_id in groups:
        group_data = groups[editing_group_id]
    else:
        group_data = {
            'name': '',
            'description': '',
            'color': '#667eea',
            'sources': []
        }
    
    # Group basic info
    st.markdown("#### 📝 Group Information")
    
    col_info1, col_info2 = st.columns(2)
    with col_info1:
        group_name = st.text_input("Group Name", value=group_data.get('name', ''), key="edit_group_name")
    with col_info2:
        available_colors = ["#667eea", "#764ba2", "#4facfe", "#00f2fe", "#f093fb", "#f5576c"]
        selected_color = st.selectbox("Group Color", available_colors, 
                                    index=available_colors.index(group_data.get('color', '#667eea')) if group_data.get('color') in available_colors else 0, 
                                    key="edit_group_color")
    
    group_description = st.text_area("Description", value=group_data.get('description', ''), 
                                    height=100, key="edit_group_description")
    
    # Sources management
    st.markdown("#### 🔗 Group Sources")
    
    if "temp_sources" not in st.session_state:
        st.session_state.temp_sources = group_data.get('sources', []).copy()
    
    # Display existing sources
    if st.session_state.temp_sources:
        # Add headers for source input fields
        col_header1, col_header2, col_header3, col_header4, col_header5 = st.columns([2, 3, 2, 2, 1])
        with col_header1:
            st.markdown("**🔗 Name**")
        with col_header2:
            st.markdown("**🌐 URL**")
        with col_header3:
            st.markdown("**📊 Type**")
        with col_header4:
            st.markdown("**📝 Description**")
        with col_header5:
            st.markdown("**Action**")

        st.markdown("---")

    for i, source in enumerate(st.session_state.temp_sources):
        st.markdown(f"**Source {i+1}:**")
        col_source1, col_source2, col_source3, col_source4, col_source5 = st.columns([2, 3, 2, 2, 1])

        with col_source1:
            source_name = st.text_input("Name", value=source.get('name', ''),
                                      key=f"source_name_{i}", label_visibility="collapsed",
                                      placeholder="e.g., 量子位")
        with col_source2:
            source_url = st.text_input("URL", value=source.get('url', ''),
                                     key=f"source_url_{i}", label_visibility="collapsed",
                                     placeholder="https://example.com")
        with col_source3:
            source_type = st.selectbox("Type", ["news", "platform", "institute", "social", "other"], 
                                     index=["news", "platform", "institute", "social", "other"].index(source.get('type', 'news')) if source.get('type') in ["news", "platform", "institute", "social", "other"] else 0,
                                     key=f"source_type_{i}", label_visibility="collapsed")
        with col_source4:
            source_description = st.text_input("Description", value=source.get('description', ''),
                                            key=f"source_description_{i}", label_visibility="collapsed",
                                            placeholder="Brief description")
        with col_source5:
            if st.button("🗑️", key=f"remove_source_{i}", help="Remove source"):
                st.session_state.temp_sources.pop(i)
                st.rerun()

        # Update source data
        st.session_state.temp_sources[i] = {
            'name': source_name,
            'url': source_url,
            'type': source_type,
            'description': source_description
        }
    
    # Add new source
    if st.button("➕ Add Source", key="add_source"):
        st.session_state.temp_sources.append({
            'name': '',
            'url': '',
            'type': 'news',
            'description': ''
        })
        st.rerun()
    
    st.markdown("---")
    
    # Action buttons
    col_actions1, col_actions2, col_actions3 = st.columns([1, 1, 1])
    
    with col_actions1:
        if st.button("💾 Save", key="save_group", type="primary", use_container_width=True):
            # Validate input
            if not group_name.strip():
                st.error("Group name is required!")
                return

            if not st.session_state.temp_sources:
                st.error("Group must have at least one source!")
                return

            # Create/update group
            groups = load_groups()
            if editing_group_id:
                groups[editing_group_id] = {
                    'name': group_name.strip(),
                    'description': group_description.strip(),
                    'color': selected_color,
                    'sources': [s for s in st.session_state.temp_sources if s['name'].strip() and s['url'].strip()]
                }
            else:
                # Generate new ID
                new_id = f"trend_group_{len(groups) + 1}"
                groups[new_id] = {
                    'name': group_name.strip(),
                    'description': group_description.strip(),
                    'color': selected_color,
                    'sources': [s for s in st.session_state.temp_sources if s['name'].strip() and s['url'].strip()]
                }

            save_groups(groups)
            st.session_state.temp_sources = []
            st.session_state.current_page = "trend_groups"
            st.session_state.page_changed = True
            st.rerun()

    with col_actions2:
        if st.button("❌ Cancel", key="cancel_edit", type="secondary", use_container_width=True):
            st.session_state.temp_sources = []
            st.session_state.current_page = "trend_groups"
            st.session_state.page_changed = True
            st.rerun()
    
    with col_actions3:
        if editing_group_id:
            # Delete group functionality with proper state management
            delete_confirm_key = f"delete_confirm_{editing_group_id}"

            # Initialize delete confirmation state if not exists
            if delete_confirm_key not in st.session_state:
                st.session_state[delete_confirm_key] = False

            # Show delete button first
            if st.button("🗑️ Delete Group", key=f"delete_group_{editing_group_id}", type="secondary", use_container_width=True):
                # Toggle the confirmation state
                st.session_state[delete_confirm_key] = True
                st.rerun()

            # Show confirmation checkbox and final delete button only after initial click
            if st.session_state[delete_confirm_key]:
                st.markdown("---")
                st.markdown("⚠️ **Confirm Group Deletion**")
                st.markdown("*This action cannot be undone.*")

                confirm_delete = st.checkbox("I confirm I want to delete this group", key=f"confirm_checkbox_{editing_group_id}")

                col_confirm1, col_confirm2 = st.columns(2)
                with col_confirm1:
                    if st.button("✅ Yes, Delete Group", type="primary", use_container_width=True):
                        if confirm_delete:
                            try:
                                groups = load_groups()
                                group_name = groups[editing_group_id].get('name', 'Unknown')

                                # Delete the group
                                del groups[editing_group_id]
                                save_groups(groups)

                                # Clear all related state
                                st.session_state.temp_sources = []
                                if "editing_group" in st.session_state:
                                    del st.session_state.editing_group
                                st.session_state.current_page = "trend_groups"
                                st.session_state.page_changed = True

                                # Clear delete confirmation states
                                st.session_state[delete_confirm_key] = False
                                confirm_checkbox_key = f"confirm_checkbox_{editing_group_id}"
                                if confirm_checkbox_key in st.session_state:
                                    del st.session_state[confirm_checkbox_key]

                                st.success(f"Group '{group_name}' deleted successfully!")
                                st.rerun()
                            except KeyError:
                                st.error("Group not found. It may have already been deleted.")
                                st.session_state[delete_confirm_key] = False
                            except Exception as e:
                                st.error(f"Error deleting group: {str(e)}")
                                st.session_state[delete_confirm_key] = False
                        else:
                            st.warning("Please check the confirmation box to proceed with deletion.")

                with col_confirm2:
                    if st.button("❌ Cancel", key="cancel_delete", type="secondary", use_container_width=True):
                        # Reset confirmation state
                        st.session_state[delete_confirm_key] = False
                        st.rerun()

def render_generate_trend_report_page():
    """Render the generate trend report page"""

    # Back button
    if st.button("← Back to Groups", key="back_to_groups_generate", type="secondary"):
        st.session_state.current_page = "trend_groups"
        st.session_state.page_changed = True
        st.rerun()



    # Load groups
    groups = load_groups()

    if not groups:
        st.warning("No trend groups available. Please create a group first.")
        if st.button("Create Group", key="create_group_fallback"):
            st.session_state.current_page = "edit_trend_group"
            st.session_state.page_changed = True
            st.rerun()
        return

    # Check if we have a pre-selected group from the group card
    selected_group = st.session_state.get("selected_group")

    if selected_group:
        selected_group_data = groups[selected_group]
        
        # Display selected group info
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, {selected_group_data['color']}15 0%, {selected_group_data['color']}05 100%);
            border: 2px solid {selected_group_data['color']};
            border-radius: 15px;
            padding: 1.5rem;
            margin: 1rem 0;
        ">
            <h4 style="margin: 0 0 1rem 0; color: {selected_group_data['color']};">{selected_group_data['name']}</h4>
            <p style="margin: 0 0 1rem 0;">{selected_group_data['description']}</p>
            <p style="margin: 0;"><strong>Sources:</strong> {len(selected_group_data['sources'])}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Report configuration with enhanced styling
        st.markdown("#### ⚙️ Report Configuration")

        # Configuration cards - smaller and more compact
        config_col1, config_col2 = st.columns(2)

        with config_col1:
            st.markdown("""
                <h5 margin: 0 0 0 0; font-size: 1.2rem;">⏰ Time Range</h4>
            """, unsafe_allow_html=True)

            time_range = st.selectbox(
                "Select time period:",
                ["Last 7 days", "Last 30 days", "Last 90 days", "Last 6 months", "Last year"],
                key="time_range_select",
                help="Choose the time period for trend monitoring"
            )

            st.markdown("</div>", unsafe_allow_html=True)

        with config_col2:
            st.markdown("""
                <h5 margin: 0 0 0 0; font-size: 1.2rem;">📊 Report Type</h4>
            """, unsafe_allow_html=True)

            report_type = st.selectbox(
                "Choose report focus:",
                ["Full trend analysis", "Hot topics only", "Source comparison", "Trend timeline"],
                key="report_type_select",
                help="Select the type of trend analysis you want in the report"
            )

            st.markdown("</div>", unsafe_allow_html=True)

        # Optional query input
        st.markdown("---")
        st.markdown("#### 🔍 Optional Query (Advanced)")
        
        custom_query = st.text_area(
            "Custom analysis query (optional):",
            placeholder="e.g., Focus on AI safety topics, exclude marketing content, prioritize technical discussions",
            height=100,
            help="Provide specific instructions for trend analysis (optional)"
        )

        
        # Additional options
        st.markdown("---")
        st.markdown("### 🚀 Generation Options")

        options_col1, options_col2 = st.columns(2)

        with options_col1:
            include_source_analysis = st.checkbox(
                "Include source-by-source analysis",
                value=True,
                help="Generate individual analysis for each source in the group"
            )

        with options_col2:
            save_to_history = st.checkbox(
                "Save to report history",
                value=True,
                help="Store this report for future reference"
            )

        # Preview section
        with st.expander("👀 Preview Configuration", expanded=False):
            st.markdown("**Report Summary:**")
            st.info(f"""
            **Group:** {selected_group_data['name']}
            **Sources:** {len(selected_group_data['sources'])}
            **Type:** {report_type}
            **Time Range:** {time_range}
            **Custom Query:** {'Yes' if custom_query.strip() else 'No'}
            **Source Analysis:** {'Yes' if include_source_analysis else 'No'}
            **Save to History:** {'Yes' if save_to_history else 'No'}
            """)

        # Generate report button with enhanced styling
        st.markdown("---")
        if st.button("🚀 Generate Trend Report", key="generate_trend_report", type="primary", use_container_width=True):
            # Check if OpenAI API key is set
            if not st.session_state.get("openai_api_key"):
                st.error("⚠️ **OpenAI API Key Required**")
                st.info("Please enter your OpenAI API key in the sidebar settings (🛠️ Settings → API Configuration) to use the AI-powered trend analysis features.")
                st.stop()
            
            with st.spinner("🔄 Generating trend report..."):
                progress_bar = st.progress(0)
                status_text = st.empty()

                try:
                    # Create unified Trend Radar report for the entire group
                    all_sources = selected_group_data['sources']

                    status_text.text("📊 Analyzing trends across all sources...")
                    progress_bar.progress(0.5)

                    # Simulate API call delay
                    time.sleep(1)

                    # Create unified Trend Radar report for the group
                    group_trend_report = f"""# {selected_group_data['name']} | Trend Radar Report

**Group Description:** {selected_group_data['description']}
**Total Sources:** {len(all_sources)}
**Report Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}

## Sources Included
{chr(10).join([f"- **{source['name']}** ({source['type'].title()}): {source['description']}" for source in all_sources])}

---

# Trend Radar

## A. Directions

### Agentic Reinforcement Learning (Agentic RL)
A survey published on Sep 2 systematizes the shift from passive text generation to embodied, multi-step decision-making agents, grounding planning/tool-use/memory/self-improvement in an RL (POMDP) view. It topped Hugging Face Papers Trending this week.  
[Hugging Face](https://huggingface.co/papers)

### Computer Use Agent (CUA, vision-based UI operation)
QbitAI's mid-August half-year report highlights CUA as a key application-layer track that's converging with "deep research agents," aligning with OpenAI's general-purpose agent launch in July.  
[QbitAI TechCrunch](https://techcrunch.com)

### Physical AI
At SIGGRAPH 2025, NVIDIA framed "Physical AI" as a core narrative: using Blackwell for near 1:1 real-world simulation, accelerating transfer from simulation → deployment. This concept has seen renewed discussion domestically over the last two weeks—watch for robotics/embodied intelligence uptake.  
[BAAI Link](https://link.baai.ac.cn)

### World Model resurgence: 3D-consistent video generation + scene reconstruction
Tencent's HunyuanWorld-Voyager recently updated, emphasizing world-consistency point-cloud sequence generation with controllable camera trajectories; its model card tags include worldmodel/3d-generation, echoing the trend toward scene-level world modeling.  
[Hugging Face](https://huggingface.co)

### Open-weight reasoning models
In August, OpenAI released two open-weight reasoning models, reinforcing the trend toward strong reasoning with local/private deployment. Along with MoE/Hybrid-Reasoning approaches, this suggests a "self-hostable + strong reasoning" new normal.  
[TechCrunch](https://techcrunch.com)

## B. Projects

### AgentScope 1.0 (general agent development framework) — Aug 22, 2025
Emphasizes ReAct, async execution, sandboxing, and evaluation/visualization, with an implementation path proven by 10k+ GitHub stars—strong for multi-tool/long-horizon agent prototyping and teaching.  
[Hugging Face](https://huggingface.co)

### USO: Unified Style & Subject (ByteDance) — Aug 26, 2025
Unifies style consistency and subject consistency via decoupled learning + Style Reward Learning (SRL) and introduces USO-Bench—a new SOTA in personalized image generation.  
[Hugging Face](https://huggingface.co)

### GLM-4.5 (agent-oriented hybrid-reasoning LLM) — around Aug 8, 2025
Zhipu's open-source, agent-ready LLM with "thinking mode"/tool use/reasoning traces; the README details FP8/BF16 inference and multi-framework deployment—engineering-mature for enterprise agent PoCs.  
[GitHub](https://github.com)

### HunyuanWorld-Voyager (world-consistent video diffusion → 3D scenes) — updated this week
Generates 3D-consistent, explorable scene videos from a single image with aligned depth outputs—useful for 3D reconstruction/embodied simulation/world modeling.  
[Hugging Face](https://huggingface.co)

### Kimi-K2-Instruct-0905 (MoE; agentic coding focus) — Sep 5, 2025
1T total parameters, 32B active, 256K context. Reports significant gains on SWE-Bench / Multi-SWE-Bench / Terminal-Bench, positioned for Agentic Intelligence.  
[Hugging Face](https://huggingface.co)

**Reference (extension):** Hugging Face's "China Open-Source Highlights (September)" also features IC-Custom (TencentARC), Hunyuan-MT-7B, etc., as a supplemental watchlist for domestic open-source signals.  
[Hugging Face](https://huggingface.co)

## C. Talent

**Principle:** prioritize first authors/core contributors of papers or projects trending in the last 1-2 weeks. Follow-ups can add GitHub activity and affiliation for cross-scoring.

### Guibin Zhang
Author list for the Agentic RL survey (posted Sep 2). The team systematizes the Agent capability paradigm with RL—recommend adding to a potential Agent-RL seminar/short visit list.  
[ar5iv](https://ar5iv.org)

### Shaojin Wu
First author of USO; sustained work on personalized image generation & style-subject consistency, with USO-Bench and a complete open-source stack—good for evaluation collaboration.  
[Hugging Face](https://huggingface.co)

### Tianyu Huang
Authors behind Voyager / HunyuanWorld-Voyager, focusing on long-horizon/world-consistent video diffusion and 3D scenes—highly relevant to embodiment/world models.  
[Hugging Face](https://huggingface.co)

### Arun Murthy (ex-Scale AI CTO; Isotopes AI co-founder)
Launched the "Aidnn" data agent on Sep 5, targeting cross-system data retrieval-cleaning-analysis-explanation for enterprises. Good for industry collaboration and benchmark demand-side interviews (not an intern candidate).  
[TechCrunch](https://techcrunch.com)"""

                    # Store sources information
                    all_reports = [{
                        'name': selected_group_data['name'],
                        'url': '',  # Group doesn't have a single URL
                        'type': 'group',
                        'description': selected_group_data['description'],
                        'report': group_trend_report
                    }]
                    
                    # Store results
                    report_id = f"{selected_group}_{int(time.time())}"
                    new_report = {
                        'id': report_id,
                        'group_id': selected_group,
                        'group_name': selected_group_data['name'],
                        'sources': all_reports,
                        'original_sources': selected_group_data['sources'],  # Keep original sources for reference
                        'report_type': report_type,
                        'time_range': time_range,
                        'custom_query': custom_query,
                        'created_at': time.time()
                    }

                    # Initialize reports storage if not exists
                    if "stored_trend_reports" not in st.session_state:
                        st.session_state.stored_trend_reports = {}

                    # Store the report
                    st.session_state.stored_trend_reports[report_id] = new_report

                    # Set current report for viewing and jump to view page
                    st.session_state.current_view_trend_report = new_report
                    st.session_state.current_page = "view_single_trend_report"
                    st.session_state.page_changed = True
                    
                    status_text.text("✅ Trend report generation complete!")
                    progress_bar.progress(100)
                    
                    # Show success message and redirect
                    st.success(f"🎉 Trend report generated successfully for {selected_group_data['name']}!")
                    st.info("Redirecting to report view...")
                
                    
                    # Force rerun to show the new page
                    time.sleep(1)  # Give user time to see the success message
                    st.rerun()
                        
                except Exception as e:
                    st.error(f"Error during trend report generation: {e}")
                    progress_bar.empty()
                    status_text.empty()

def render_view_trend_reports_page():
    """Render the view trend reports page"""

    # Back button
    if st.button("← Back to Groups", key="back_to_groups_view", type="secondary"):
        st.session_state.current_page = "trend_groups"
        st.session_state.page_changed = True
        st.rerun()

    # Get stored reports
    stored_reports = st.session_state.get("stored_trend_reports", {})

    if not stored_reports:
        st.info("🔍 No trend reports available. Generate some reports first using the 'Generate Report' button on group cards.")
        if st.button("Go to Groups", key="goto_groups_view_reports"):
            st.session_state.current_page = "trend_groups"
            st.session_state.page_changed = True
            st.rerun()
        return

    # Statistics and filters
    st.markdown("### 📈 Report Statistics")

    stats_col1, stats_col2, stats_col3, stats_col4 = st.columns(4)

    with stats_col1:
        st.metric("Total Reports", len(stored_reports))

    with stats_col2:
        unique_groups = len(set(report['group_id'] for report in stored_reports.values()))
        st.metric("Unique Groups", unique_groups)

    with stats_col3:
        total_sources = sum(len(report.get('original_sources', [])) for report in stored_reports.values())
        st.metric("Total Sources", total_sources)

    with stats_col4:
        if stored_reports:
            latest_report = max(stored_reports.values(), key=lambda x: x.get('created_at', 0))
            latest_time = time.strftime('%m/%d', time.localtime(latest_report.get('created_at', time.time())))
            st.metric("Latest Report", latest_time)
        else:
            st.metric("Latest Report", "N/A")

    # Search and filter options
    st.markdown("---")
    st.markdown("### 🔍 Search & Filter")

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        search_term = st.text_input(
            "Search reports:",
            placeholder="Enter group name...",
            key="trend_report_search",
            help="Search for reports by group name"
        )

    with filter_col2:
        sort_options = ["Newest first", "Oldest first", "Group name A-Z", "Group name Z-A"]
        sort_by = st.selectbox("Sort by:", sort_options, key="trend_report_sort")

    # Apply search and sorting
    filtered_reports = stored_reports.values()

    if search_term:
        filtered_reports = [
            report for report in filtered_reports
            if search_term.lower() in report['group_name'].lower()
        ]

    # Apply sorting
    if sort_by == "Newest first":
        sorted_reports = sorted(filtered_reports, key=lambda x: x.get('created_at', 0), reverse=True)
    elif sort_by == "Oldest first":
        sorted_reports = sorted(filtered_reports, key=lambda x: x.get('created_at', 0))
    elif sort_by == "Group name A-Z":
        sorted_reports = sorted(filtered_reports, key=lambda x: x['group_name'].lower())
    elif sort_by == "Group name Z-A":
        sorted_reports = sorted(filtered_reports, key=lambda x: x['group_name'].lower(), reverse=True)

    # Display results
    st.markdown("---")
    if search_term or sort_by != "Newest first":
        st.markdown(f"#### 📊 Available Reports ({len(sorted_reports)} found)")
    else:
        st.markdown("#### 📊 Available Reports")

    if not sorted_reports:
        st.info("🔍 No reports match your search criteria. Try adjusting your filters.")

    for report in sorted_reports:
        # Enhanced report card with more information
        created_time = time.localtime(report.get('created_at', time.time()))
        time_ago = time.time() - report.get('created_at', time.time())

        # Calculate time ago
        if time_ago < 3600:  # Less than 1 hour
            time_ago_text = f"{int(time_ago // 60)} minutes ago"
        elif time_ago < 86400:  # Less than 1 day
            time_ago_text = f"{int(time_ago // 3600)} hours ago"
        elif time_ago < 604800:  # Less than 1 week
            time_ago_text = f"{int(time_ago // 86400)} days ago"
        else:
            time_ago_text = time.strftime('%Y-%m-%d', created_time)

        # Get report type icon
        report_type_icons = {
            "Full trend analysis": "📊",
            "Hot topics only": "🔥",
            "Source comparison": "📈",
            "Trend timeline": "⏰"
        }
        type_icon = report_type_icons.get(report['report_type'], "📋")

        # # Create a native Streamlit version instead of HTML
        # st.markdown("### 📊 Report Card")
        
        # Use Streamlit containers and columns for layout
        with st.container():
            # Header section
            col_header1, col_header2 = st.columns([3, 1])
            with col_header1:
                st.markdown(f"#### {report['group_name']}")
            with col_header2:
                st.markdown(f"**{len(report.get('original_sources', []))} sources**")
            
            # Tags section
            col_tags1, col_tags2, col_tags3 = st.columns(3)
            with col_tags1:
                st.markdown(f"""
                <div class="tag-blue">
                    🔗 {len(report.get('original_sources', []))} sources
                </div>
                """, unsafe_allow_html=True)
            
            with col_tags2:
                st.markdown(f"""
                <div class="tag-blue">
                    {type_icon} {report['report_type']}
                </div>
                """, unsafe_allow_html=True)
            
            with col_tags3:
                st.markdown(f"""
                <div class="tag-blue">
                    ⏰ {report['time_range']}
                </div>
                """, unsafe_allow_html=True)
            
            # Divider
            st.markdown("---")
            
            # Footer section
            col_footer1, col_footer2 = st.columns(2)
            with col_footer1:
                st.caption(f"**Created:** {time.strftime('%Y-%m-%d %H:%M', created_time)} ({time_ago_text})")
            with col_footer2:
                st.caption(f"**Report ID:** {report['id'][:8]}...")

        # Action buttons for each report
        col_view, col_delete = st.columns(2)

        with col_view:
            if st.button("👁️ View Report", key=f"view_trend_{report['id']}", use_container_width=True):
                # Set current report for viewing
                st.session_state.current_view_trend_report = report
                st.session_state.current_page = "view_single_trend_report"
                st.session_state.page_changed = True
                st.rerun()

        with col_delete:
            if st.button("🗑️ Delete", key=f"delete_trend_{report['id']}", use_container_width=True):
                # Confirm deletion
                if st.checkbox(f"Confirm delete '{report['group_name']}' report?", key=f"confirm_trend_{report['id']}"):
                    if st.button("✅ Yes, Delete", key=f"confirm_yes_trend_{report['id']}", type="secondary"):
                        # Delete the report
                        del st.session_state.stored_trend_reports[report['id']]
                        st.success(f"Report '{report['group_name']}' deleted successfully!")
                        # Stay on the same page but refresh the list
                        st.rerun()

def render_view_single_trend_report_page():
    """Render the single trend report view page"""

    # Back button
    if st.button("← Back to Reports", key="back_to_reports_single", type="secondary"):
        st.session_state.current_page = "view_trend_reports"
        st.session_state.page_changed = True
        st.rerun()

    # Get the current report to view
    report_data = st.session_state.get("current_view_trend_report")

    if not report_data:
        st.error("No trend report selected.")
        if st.button("Go to Reports", key="goto_reports_single"):
            st.session_state.current_page = "view_trend_reports"
            st.session_state.page_changed = True
            st.rerun()
        return


    # Display the unified group report
    st.markdown("---")
    st.markdown("### 📊 Trend Report Content")

    # Display the group report (there's only one report now)
    group_report = report_data['sources'][0]  # Only one report for the entire group


    # Report content
    st.markdown(group_report['report'])

    # Export options
    st.markdown("---")
    st.markdown("### 📤 Export Options")

    col_export1, col_export2 = st.columns(2)

    with col_export1:
        if st.button("📊 Export as CSV", key="export_csv_trend", type="secondary", use_container_width=True):
            # Convert to DataFrame for CSV export - use original sources
            df_data = []
            for source in report_data.get('original_sources', []):
                df_data.append({
                    'Group Name': report_data['group_name'],
                    'Source Name': source['name'],
                    'Source Type': source['type'],
                    'Description': source['description'],
                    'URL': source['url'],
                    'Report Type': report_data['report_type'],
                    'Time Range': report_data['time_range']
                })

            df = pd.DataFrame(df_data)
            csv = df.to_csv(index=False)
            st.download_button(
                label="💾 Download CSV",
                data=csv,
                file_name=f"{report_data['group_name']}_trend_report.csv",
                mime="text/csv",
                use_container_width=True
            )

    with col_export2:
        if st.button("📋 Export as JSON", key="export_json_trend", type="secondary", use_container_width=True):
            json_data = json.dumps(report_data, indent=2, ensure_ascii=False)
            st.download_button(
                label="💾 Download JSON",
                data=json_data,
                file_name=f"{report_data['group_name']}_trend_report.json",
                mime="application/json",
                use_container_width=True
            )

def render_trend_radar_page():
    """Main function to render the trend radar page with navigation"""

    # Apply custom styles first
    apply_trend_radar_styles()

    # Initialize current page if not set
    if "current_page" not in st.session_state:
        st.session_state.current_page = "trend_groups"

    # Clear any stale state when entering the page
    if "temp_sources" in st.session_state and st.session_state.current_page != "edit_trend_group":
        del st.session_state.temp_sources

    # Check if page was changed and clear any cached state
    if st.session_state.get('page_changed', False):
        st.session_state.page_changed = False
        # Force a clean state for the new page
        if "temp_sources" in st.session_state and st.session_state.current_page != "edit_trend_group":
            del st.session_state.temp_sources

    # Get current page and use exact matching
    current_page = st.session_state.get('current_page', '')
    
    # Use exact string matching for pages
    if current_page == "trend_groups":
        target_page = "trend_groups"
    elif current_page == "edit_trend_group":
        target_page = "edit_trend_group"
    elif current_page == "generate_trend_report":
        target_page = "generate_trend_report"
    elif current_page == "view_trend_reports":
        target_page = "view_trend_reports"
    elif current_page == "view_single_trend_report":
        target_page = "view_single_trend_report"
    else:
        # For main navigation pages, map them to sub-pages
        if current_page == "📈 Trend Radar":
            target_page = "trend_groups"
            st.session_state.current_page = "trend_groups"
        else:
            # Fallback: reset to trend groups page
            st.session_state.current_page = "trend_groups"
            target_page = "trend_groups"
    
    if target_page == "trend_groups":
        render_trend_groups_page()
    elif target_page == "edit_trend_group":
        render_edit_trend_group_page()
    elif target_page == "generate_trend_report":
        render_generate_trend_report_page()
    elif target_page == "view_trend_reports":
        render_view_trend_reports_page()
    elif target_page == "view_single_trend_report":
        render_view_single_trend_report_page()
    else:
        # Fallback: reset to trend groups page
        st.session_state.current_page = "trend_groups"
        render_trend_groups_page()

def apply_trend_radar_styles():
    """Apply custom CSS for trend radar page"""
    st.markdown("""
    <style>
    /* Enhanced button styling for trend radar */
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
    
    /* Selectbox styling */
    .stSelectbox > div > div > div {
        border-radius: 10px !important;
        border: 2px solid #e1e5e9 !important;
    }
    
    /* Metric styling */
    .metric-container {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 1rem;
        border-radius: 12px;
        text-align: center;
        margin: 0.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    
    .metric-container:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.2);
    }
    
    /* Ensure HTML content renders properly */
    .stMarkdown {
        overflow: visible !important;
    }
    
    /* Custom report card styling */
    .trend-report-card {
        background: linear-gradient(135deg, #667eea15 0%, #764ba205 100%);
        border: 2px solid #667eea;
        border-radius: 15px;
        padding: 1rem;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    
    .trend-report-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.2);
    }
    
    /* Tag styling for report cards */
    .tag-purple {
        background: #667eea !important;
        color: white !important;
        padding: 0.3rem 0.8rem !important;
        border-radius: 20px !important;
        font-size: 0.8rem !important;
        font-weight: bold !important;
        text-align: center !important;
        display: inline-block !important;
        margin: 0.2rem !important;
    }
    
    .tag-blue {
        background: #4facfe !important;
        color: white !important;
        padding: 0.3rem 0.8rem !important;
        border-radius: 20px !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        text-align: center !important;
        display: inline-block !important;
        margin: 0.2rem !important;
    }
    
    .tag-cyan {
        background: #00f2fe !important;
        color: white !important;
        padding: 0.3rem 0.8rem !important;
        border-radius: 20px !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        text-align: center !important;
        display: inline-block !important;
        margin: 0.2rem !important;
    }
    </style>
    """, unsafe_allow_html=True)
