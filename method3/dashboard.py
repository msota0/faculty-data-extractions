# # dashboard.py
# import json
# import glob
# from collections import Counter

# import streamlit as st
# import pandas as pd
# import altair as alt


# # -------------------------------------------------------------------
# # Data loading
# # -------------------------------------------------------------------

# def load_profiles(path_pattern="faculty_profiles/*.json"):
#     profiles = []
#     for fn in glob.glob(path_pattern):
#         with open(fn, encoding="utf-8") as f:
#             profiles.append(json.load(f))
#     return profiles


# # -------------------------------------------------------------------
# # Helper: build temporal keyword status map
# # -------------------------------------------------------------------
# # status codes:
# #   2  = emerging
# #   1  = top keyword (present)
# #  -1  = declining
# #   0  = absent
# #
# # We also store a human-readable label for tooltips.

# def build_temporal_keyword_status(prof):
#     temporal = prof.get("temporal_topics", {})
#     status_map = {}  # keyword -> bucket -> (status_code, label)

#     for bucket, info in temporal.items():
#         top = set(info.get("top_keywords", []))
#         emerging = set(info.get("emerging", []))
#         declining = set(info.get("declining", []))

#         for kw in top | emerging | declining:
#             bucket_map = status_map.setdefault(kw, {})
#             choices = []

#             if kw in top:
#                 choices.append(("top", 1))
#             if kw in emerging:
#                 choices.append(("emerging", 2))
#             if kw in declining:
#                 choices.append(("declining", -1))

#             # pick highest priority: declining > emerging > top
#             priority_order = {"declining": 3, "emerging": 2, "top": 1}
#             if choices:
#                 best = max(choices, key=lambda x: priority_order[x[0]])
#                 label, code = best
#                 if label == "top":
#                     lbl = "Top keyword"
#                 elif label == "emerging":
#                     lbl = "Emerging"
#                 else:
#                     lbl = "Declining"
#                 bucket_map[bucket] = (code, lbl)

#     return temporal, status_map


# # -------------------------------------------------------------------
# # Visualization: Cluster size bar chart
# # -------------------------------------------------------------------

# def plot_cluster_sizes(prof):
#     clusters = prof.get("theme_clusters", [])
#     if not clusters:
#         st.info("No clusters available for this faculty.")
#         return

#     rows = []
#     for c in clusters:
#         rows.append({
#             "cluster_id": c.get("cluster_id"),
#             "label": c.get("label", f"Cluster {c.get('cluster_id')}"),
#             "num_papers": len(c.get("paper_indices", [])),
#         })
#     df = pd.DataFrame(rows)

#     st.subheader("Cluster Sizes (Number of Papers per Theme)")
#     chart = (
#         alt.Chart(df)
#         .mark_bar()
#         .encode(
#             x=alt.X("label:N", title="Theme"),
#             y=alt.Y("num_papers:Q", title="Number of papers"),
#             tooltip=["label", "num_papers"],
#         )
#         .properties(height=300)
#     )
#     st.altair_chart(chart, use_container_width=True)


# # -------------------------------------------------------------------
# # Visualization: Publications per year
# # -------------------------------------------------------------------

# def plot_publications_per_year(prof):
#     years = []
#     for p in prof.get("papers", []):
#         y = p.get("year")
#         if isinstance(y, int):
#             years.append(y)

#     if not years:
#         st.info("No publication years available for this faculty.")
#         return

#     counts = Counter(years)
#     rows = [{"year": year, "count": counts[year]} for year in sorted(counts)]
#     df = pd.DataFrame(rows)

#     st.subheader("Publications per Year")
#     chart = (
#         alt.Chart(df)
#         .mark_bar()
#         .encode(
#             x=alt.X("year:O", title="Year"),
#             y=alt.Y("count:Q", title="Number of papers"),
#             tooltip=["year", "count"],
#         )
#         .properties(height=300)
#     )
#     st.altair_chart(chart, use_container_width=True)


# # -------------------------------------------------------------------
# # Visualization: Temporal keyword heatmap
# # -------------------------------------------------------------------

# def plot_temporal_heatmap(prof, max_keywords=25):
#     temporal, status_map = build_temporal_keyword_status(prof)
#     if not temporal or not status_map:
#         st.info("No temporal keyword data available for this faculty.")
#         return

#     buckets = list(temporal.keys())

#     # choose a manageable set of keywords:
#     # priority = order in final_keywords, then anything else if needed
#     final_keywords = prof.get("final_keywords", [])
#     selected = []
#     for kw in final_keywords:
#         if kw in status_map:
#             selected.append(kw)
#         if len(selected) >= max_keywords:
#             break

#     if not selected:
#         # fallback: just take first N from status_map
#         selected = list(status_map.keys())[:max_keywords]

#     rows = []
#     for kw in selected:
#         bucket_map = status_map.get(kw, {})
#         for b in buckets:
#             if b in bucket_map:
#                 status, label = bucket_map[b]
#             else:
#                 status, label = 0, "Absent"
#             rows.append(
#                 {
#                     "keyword": kw,
#                     "bucket": b,
#                     "status": status,
#                     "status_label": label,
#                 }
#             )

#     df = pd.DataFrame(rows)
#     if df.empty:
#         st.info("No temporal data to show in heatmap.")
#         return

#     st.subheader("Temporal Keyword Heatmap")
#     st.caption(
#         "Rows are keywords, columns are time buckets. "
#         "Colors show whether a keyword is top, emerging, declining, or absent."
#     )

#     color_scale = alt.Scale(
#         domain=[-1, 0, 1, 2],
#         range=["#d73027", "#f7f7f7", "#1f78b4", "#33a02c"],
#     )

#     chart = (
#         alt.Chart(df)
#         .mark_rect()
#         .encode(
#             x=alt.X("bucket:N", title="Time bucket"),
#             y=alt.Y("keyword:N", title="Keyword", sort=selected),
#             color=alt.Color(
#                 "status:Q",
#                 title="Status",
#                 scale=color_scale,
#                 legend=alt.Legend(
#                     orient="right",
#                     labelExpr="datum.value == -1 ? 'Declining' : "
#                               "datum.value == 0 ? 'Absent' : "
#                               "datum.value == 1 ? 'Top' : 'Emerging'"
#                 ),
#             ),
#             tooltip=["keyword", "bucket", "status_label"],
#         )
#         .properties(height=max(200, 18 * len(selected)))
#     )

#     st.altair_chart(chart, use_container_width=True)


# # -------------------------------------------------------------------
# # Visualization: Keyword timeline sparklines (small multiples)
# # -------------------------------------------------------------------

# def plot_keyword_timelines(prof, max_keywords=10):
#     temporal, status_map = build_temporal_keyword_status(prof)
#     if not temporal or not status_map:
#         st.info("No temporal keyword data available for keyword timelines.")
#         return

#     buckets = list(temporal.keys())

#     final_keywords = prof.get("final_keywords", [])
#     selected = []
#     for kw in final_keywords:
#         if kw in status_map:
#             selected.append(kw)
#         if len(selected) >= max_keywords:
#             break

#     if not selected:
#         selected = list(status_map.keys())[:max_keywords]

#     rows = []
#     for kw in selected:
#         bucket_map = status_map.get(kw, {})
#         for b in buckets:
#             present = 1 if b in bucket_map else 0
#             rows.append(
#                 {
#                     "keyword": kw,
#                     "bucket": b,
#                     "present": present,
#                 }
#             )

#     df = pd.DataFrame(rows)
#     if df.empty:
#         st.info("No data for keyword timelines.")
#         return

#     st.subheader("Keyword Timelines (Presence Across Time Buckets)")
#     st.caption(
#         "Each row shows where a keyword appears over time. "
#         "1 = present in that bucket, 0 = absent."
#     )

#     base = (
#         alt.Chart(df)
#         .mark_line(point=True)
#         .encode(
#             x=alt.X("bucket:N", title="Time bucket"),
#             y=alt.Y(
#                 "present:Q",
#                 title="Present?",
#                 scale=alt.Scale(domain=[0, 1]),
#                 axis=alt.Axis(values=[0, 1]),
#             ),
#         )
#         .properties(height=50)
#     )

#     chart = base.facet(
#         row=alt.Row("keyword:N", header=alt.Header(labelLimit=200))
#     )

#     st.altair_chart(chart, use_container_width=True)


# # -------------------------------------------------------------------
# # Main Streamlit app
# # -------------------------------------------------------------------

# def main():
#     st.title("Faculty Topic Explorer")

#     profiles = load_profiles()
#     if not profiles:
#         st.write("No profiles found. Run the pipeline first.")
#         return

#     names = [f"{p['name']} ({p['orcid_id']})" for p in profiles]
#     choice = st.selectbox("Select a faculty member:", names)
#     idx = names.index(choice)
#     prof = profiles[idx]

#     st.header(prof["name"])
#     st.caption(f"ORCID: {prof['orcid_id']}")

#     # ---------- LLM SUMMARY BLOCK ----------
#     summary = prof.get("llm_summary")

#     if summary:
#         st.subheader("LLM Summary: Research Profile")

#         st.markdown(f"**Overview**: {summary.get('high_level_overview', '')}")

#         if summary.get("primary_domains"):
#             st.markdown("**Primary domains:**")
#             st.write(", ".join(summary["primary_domains"]))

#         if summary.get("subthemes"):
#             st.markdown("**Subthemes:**")
#             for s in summary["subthemes"]:
#                 st.write(f"- {s}")

#         if summary.get("temporal_evolution"):
#             st.markdown("**Temporal evolution:**")
#             st.write(summary["temporal_evolution"])

#         if summary.get("notable_trends"):
#             st.markdown("**Notable trends:**")
#             for t in summary["notable_trends"]:
#                 st.write(f"- {t}")
#     # --------------------------------------

#     # --- Final keywords ---
#     st.subheader("Final Keywords (Hybrid)")
#     st.write(", ".join(prof.get("final_keywords", [])))

#     # --- Themes / clusters (text) ---
#     st.subheader("Themes (Embedding Clusters)")
#     for cluster in prof.get("theme_clusters", []):
#         st.markdown(f"**Cluster {cluster['cluster_id']}: {cluster['label']}**")
#         top_phrases = cluster.get("top_phrases", [])
#         if top_phrases:
#             st.write("Top phrases:", ", ".join(top_phrases))
#         else:
#             st.write("Top phrases: (none)")
#         st.write("Num papers:", len(cluster.get("paper_indices", [])))

#     # Cluster size bar chart
#     plot_cluster_sizes(prof)

#     # Publications per year
#     plot_publications_per_year(prof)

#     # --- Temporal topics (text) ---
#     st.subheader("Temporal Topics (Raw)")
#     for bucket, info in prof.get("temporal_topics", {}).items():
#         st.markdown(f"**{bucket}**")
#         st.write("Top keywords:", ", ".join(info.get("top_keywords", [])))
#         if info.get("emerging"):
#             st.write("Emerging:", ", ".join(info["emerging"]))
#         if info.get("declining"):
#             st.write("Declining:", ", ".join(info["declining"]))

#     # Temporal keyword heatmap
#     plot_temporal_heatmap(prof, max_keywords=25)

#     # Keyword timeline sparklines
#     plot_keyword_timelines(prof, max_keywords=10)


# if __name__ == "__main__":
#     main()

# edited 
# dashboard.py
import json
import glob
from collections import Counter

import streamlit as st
import pandas as pd
import altair as alt

# Optional keyword "chips"
try:
    from streamlit_tags import st_tags
except ImportError:
    st_tags = None

# ---- keyword cleaning for display ---------------------------------

STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "for", "in", "on", "at", "to",
    "from", "by", "with", "as", "is", "are", "was", "were", "be", "been",
    "this", "that", "these", "those", "it", "its", "their", "his", "her",
    "also", "both", "all", "well", "while", "other", "another",
    "do", "does", "did", "done", "use", "used", "using",
    "one", "two", "three", "s", "d", "q"
}

# short tokens we *do* want to allow if they ever show up
SHORT_ALLOWLIST = {"ai", "ml", "xr", "vr", "ar", "3d"}

def clean_keywords_for_display(keywords):
    cleaned = []
    seen = set()

    for kw in keywords:
        if not kw:
            continue
        text = kw.strip()
        if not text:
            continue

        low = text.lower()

        # drop pure punctuation / digits
        if all(not ch.isalpha() for ch in low):
            continue

        # drop single-character tokens (s, d, q, etc.)
        if len(low) == 1:
            continue

        # drop generic very-short tokens unless whitelisted
        if len(low) <= 2 and low not in SHORT_ALLOWLIST:
            continue

        # drop if *entire* phrase is just a stopword
        if low in STOPWORDS:
            continue

        # drop if every token is a stopword or generic filler
        tokens = low.split()
        if all(t in STOPWORDS for t in tokens):
            continue

        if low in seen:
            continue
        seen.add(low)
        cleaned.append(text)

    return cleaned


# -------------------------------------------------------------------
# Page config + lightweight styling
# -------------------------------------------------------------------

st.set_page_config(
    page_title="Faculty Topic Explorer",
    layout="wide",
)

# Simple CSS tweaks for a more "card-like" feel
st.markdown(
    """
    <style>
    .metric-card {
        padding: 0.75rem 1rem;
        border-radius: 0.75rem;
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 0.75rem;
    }
    .pill {
        display: inline-block;
        padding: 0.15rem 0.55rem;
        margin: 0.12rem;
        border-radius: 999px;
        font-size: 0.8rem;
        background-color: rgba(255, 255, 255, 0.06);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------------------------------------------------------
# Data loading
# -------------------------------------------------------------------

def load_profiles(path_pattern="faculty_profiles/*.json"):
    profiles = []
    for fn in glob.glob(path_pattern):
        with open(fn, encoding="utf-8") as f:
            profiles.append(json.load(f))
    return profiles


# -------------------------------------------------------------------
# Helper: temporal keyword status map
# -------------------------------------------------------------------
# status codes:
#   2  = emerging
#   1  = top keyword (present)
#  -1  = declining
#   0  = absent

def build_temporal_keyword_status(prof):
    temporal = prof.get("temporal_topics", {})
    status_map = {}  # keyword -> bucket -> (status_code, label)

    for bucket, info in temporal.items():
        top = set(info.get("top_keywords", []))
        emerging = set(info.get("emerging", []))
        declining = set(info.get("declining", []))

        for kw in top | emerging | declining:
            bucket_map = status_map.setdefault(kw, {})
            choices = []

            if kw in top:
                choices.append(("top", 1))
            if kw in emerging:
                choices.append(("emerging", 2))
            if kw in declining:
                choices.append(("declining", -1))

            # priority: declining > emerging > top
            priority_order = {"declining": 3, "emerging": 2, "top": 1}
            if choices:
                best = max(choices, key=lambda x: priority_order[x[0]])
                label, code = best
                if label == "top":
                    lbl = "Top keyword"
                elif label == "emerging":
                    lbl = "Emerging"
                else:
                    lbl = "Declining"
                bucket_map[bucket] = (code, lbl)

    return temporal, status_map


# -------------------------------------------------------------------
# Visualization: Cluster size bar chart
# -------------------------------------------------------------------

def plot_cluster_sizes(prof):
    clusters = prof.get("theme_clusters", [])
    if not clusters:
        st.info("No clusters available for this faculty.")
        return

    rows = []
    for c in clusters:
        rows.append({
            "cluster_id": c.get("cluster_id"),
            "label": c.get("label", f"Cluster {c.get('cluster_id')}"),
            "num_papers": len(c.get("paper_indices", [])),
        })
    df = pd.DataFrame(rows)

    st.subheader("Cluster Sizes (Number of Papers per Theme)")
    chart = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("label:N", title="Theme"),
            y=alt.Y("num_papers:Q", title="Number of papers"),
            tooltip=["label", "num_papers"],
        )
        .properties(height=280)
    )
    st.altair_chart(chart, use_container_width=True)


# -------------------------------------------------------------------
# Visualization: Publications per year
# -------------------------------------------------------------------

def plot_publications_per_year(prof):
    years = []
    for p in prof.get("papers", []):
        y = p.get("year")
        if isinstance(y, int):
            years.append(y)

    if not years:
        st.info("No publication years available for this faculty.")
        return

    counts = Counter(years)
    rows = [{"year": year, "count": counts[year]} for year in sorted(counts)]
    df = pd.DataFrame(rows)

    st.subheader("Publications per Year")
    chart = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("count:Q", title="Number of papers"),
            tooltip=["year", "count"],
        )
        .properties(height=260)
    )
    st.altair_chart(chart, use_container_width=True)


# -------------------------------------------------------------------
# Visualization: Temporal keyword heatmap
# -------------------------------------------------------------------

def plot_temporal_heatmap(prof, max_keywords=25):
    temporal, status_map = build_temporal_keyword_status(prof)
    if not temporal or not status_map:
        st.info("No temporal keyword data available for this faculty.")
        return

    buckets = list(temporal.keys())

    # choose a manageable set of keywords:
    # priority = order in final_keywords, then anything else if needed
    final_keywords = prof.get("final_keywords", [])
    selected = []
    for kw in final_keywords:
        if kw in status_map:
            selected.append(kw)
        if len(selected) >= max_keywords:
            break

    if not selected:
        # fallback: just take first N from status_map
        selected = list(status_map.keys())[:max_keywords]

    rows = []
    for kw in selected:
        bucket_map = status_map.get(kw, {})
        for b in buckets:
            if b in bucket_map:
                status, label = bucket_map[b]
            else:
                status, label = 0, "Absent"
            rows.append(
                {
                    "keyword": kw,
                    "bucket": b,
                    "status": status,
                    "status_label": label,
                }
            )

    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No temporal data to show in heatmap.")
        return

    st.subheader("Temporal Keyword Heatmap")
    st.caption(
        "Rows are keywords, columns are time buckets. "
        "Colors show whether a keyword is top, emerging, declining, or absent."
    )

    color_scale = alt.Scale(
        domain=[-1, 0, 1, 2],
        range=["#d73027", "#f7f7f7", "#1f78b4", "#33a02c"],
    )

    chart = (
        alt.Chart(df)
        .mark_rect()
        .encode(
            x=alt.X("bucket:N", title="Time bucket"),
            y=alt.Y("keyword:N", title="Keyword", sort=selected),
            color=alt.Color(
                "status:Q",
                title="Status",
                scale=color_scale,
                legend=alt.Legend(
                    orient="right",
                    labelExpr="datum.value == -1 ? 'Declining' : "
                              "datum.value == 0 ? 'Absent' : "
                              "datum.value == 1 ? 'Top' : 'Emerging'"
                ),
            ),
            tooltip=["keyword", "bucket", "status_label"],
        )
        .properties(height=max(220, 18 * len(selected)))
    )

    st.altair_chart(chart, use_container_width=True)


# -------------------------------------------------------------------
# Visualization: Keyword timeline sparklines (small multiples)
# -------------------------------------------------------------------

def plot_keyword_timelines(prof, max_keywords=10):
    temporal, status_map = build_temporal_keyword_status(prof)
    if not temporal or not status_map:
        st.info("No temporal keyword data available for keyword timelines.")
        return

    buckets = list(temporal.keys())

    final_keywords = prof.get("final_keywords", [])
    selected = []
    for kw in final_keywords:
        if kw in status_map:
            selected.append(kw)
        if len(selected) >= max_keywords:
            break

    if not selected:
        selected = list(status_map.keys())[:max_keywords]

    rows = []
    for kw in selected:
        bucket_map = status_map.get(kw, {})
        for b in buckets:
            present = 1 if b in bucket_map else 0
            rows.append(
                {
                    "keyword": kw,
                    "bucket": b,
                    "present": present,
                }
            )

    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No data for keyword timelines.")
        return

    st.subheader("Keyword Timelines (Presence Across Time Buckets)")
    st.caption(
        "Each row shows where a keyword appears over time. "
        "1 = present in that bucket, 0 = absent."
    )

    base = (
        alt.Chart(df)
        .mark_line(point=True)
        .encode(
            x=alt.X("bucket:N", title="Time bucket"),
            y=alt.Y(
                "present:Q",
                title="Present?",
                scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(values=[0, 1]),
            ),
        )
        .properties(height=50)
    )

    chart = base.facet(
        row=alt.Row("keyword:N", header=alt.Header(labelLimit=220))
    )

    st.altair_chart(chart, use_container_width=True)


# -------------------------------------------------------------------
# Helper: hero identity card + top papers
# -------------------------------------------------------------------

def render_hero_and_identity(prof):
    name = prof.get("name", "Unknown")
    orcid_id = prof.get("orcid_id", "N/A")
    papers = prof.get("papers", [])
    n_pubs = len(papers)
    clusters = prof.get("theme_clusters", [])
    n_clusters = len(clusters)

    years = sorted(y for y in [p.get("year") for p in papers] if isinstance(y, int))
    if years:
        year_span = f"{years[0]} – {years[-1]}"
    else:
        year_span = "N/A"

    st.markdown("### Faculty Topic Explorer")
    st.markdown("---")

    # Hero row: selector already chosen; now show name + ORCID + identity metrics
    col_main, col_stats = st.columns([2, 1.2])

    with col_main:
        st.markdown(f"## {name}")
        # ORCID badge-style pill
        st.markdown(
            f"""
            <div class="pill">
                <strong>ORCID</strong> {orcid_id}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_stats:
        st.markdown("#### Research Identity Card")
        st.markdown(
            f"""
            <div class="metric-card">
                <strong>Publications:</strong> {n_pubs}<br>
                <strong>Thematic clusters:</strong> {n_clusters}<br>
                <strong>Active years:</strong> {year_span}
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_llm_summary_left(prof):
    summary = prof.get("llm_summary")
    if not summary:
        st.info("No LLM summary available for this faculty yet.")
        return

    st.subheader("LLM Summary: Research Profile")

    overview = summary.get("high_level_overview")
    if overview:
        st.markdown("**Overview**")
        st.write(overview)

    primary_domains = summary.get("primary_domains") or []
    if primary_domains:
        st.markdown("**Primary domains**")
        if st_tags:
            st_tags(
                label="",
                text="",
                value=primary_domains,
                maxtags=len(primary_domains),
            )
        else:
            st.write(", ".join(primary_domains))

    subthemes = summary.get("subthemes") or []
    if subthemes:
        st.markdown("**Subthemes**")
        for s in subthemes:
            st.write(f"- {s}")

    temporal_evolution = summary.get("temporal_evolution")
    if temporal_evolution:
        st.markdown("**Temporal evolution**")
        st.write(temporal_evolution)

    notable_trends = summary.get("notable_trends") or []
    if notable_trends:
        st.markdown("**Notable trends**")
        for t in notable_trends:
            st.write(f"- {t}")


def render_top_papers_section(prof, max_papers=5):
    papers = prof.get("papers", [])
    if not papers:
        st.info("No paper metadata available.")
        return

    # sort by year desc, then title
    def key_func(p):
        y = p.get("year")
        return (-(y if isinstance(y, int) else 0), p.get("title") or "")

    sorted_papers = sorted(papers, key=key_func)
    top_papers = sorted_papers[:max_papers]

    st.subheader("Top Papers (by recency)")
    for p in top_papers:
        title = p.get("title") or "(Untitled)"
        year = p.get("year") or "n.d."
        doi = p.get("doi") or "N/A"
        st.markdown(
            f"- **{title}** ({year})  \n"
            f"  DOI: `{doi}`"
        )


# -------------------------------------------------------------------
# Main Streamlit app
# -------------------------------------------------------------------

def main():
    profiles = load_profiles()
    if not profiles:
        st.write("No profiles found. Run the pipeline first.")
        return

    # Selector at very top
    names = [f"{p['name']} ({p['orcid_id']})" for p in profiles]
    choice = st.selectbox("Select a faculty member:", names)
    idx = names.index(choice)
    prof = profiles[idx]

    # Hero header + identity card
    render_hero_and_identity(prof)

    st.markdown("---")

    # Main two-column layout
    left, right = st.columns([1.1, 1.3])

    # LEFT COLUMN: LLM summary block
    with left:
        render_llm_summary_left(prof)

    # RIGHT COLUMN: charts
    with right:
        plot_cluster_sizes(prof)
        st.markdown("---")
        plot_publications_per_year(prof)
        st.markdown("---")
        plot_temporal_heatmap(prof, max_keywords=25)
        st.markdown("---")
        plot_keyword_timelines(prof, max_keywords=10)

    st.markdown("---")

    # BOTTOM SECTION
    st.markdown("## Details")

    # Top papers
    render_top_papers_section(prof, max_papers=5)

    # Full clusters
    with st.expander("View full cluster descriptions"):
        clusters = prof.get("theme_clusters", [])
        if not clusters:
            st.write("No cluster data available.")
        else:
            for cluster in clusters:
                cid = cluster.get("cluster_id")
                label = cluster.get("label", f"Cluster {cid}")
                top_phrases = cluster.get("top_phrases", [])
                num_papers = len(cluster.get("paper_indices", []))

                st.markdown(f"**Cluster {cid}: {label}**")
                if top_phrases:
                    st.write("Top phrases:", ", ".join(top_phrases))
                else:
                    st.write("Top phrases: (none)")
                st.write("Num papers:", num_papers)
                st.markdown("---")

    # Full keywords
    with st.expander("View full keyword sets (Hybrid + Native + Mined)"):
        final_kw = prof.get("final_keywords", [])
        native_kw = prof.get("native_keywords", [])
        mined_kw = prof.get("mined_keywords", [])

        combined_raw = list(set(final_kw + native_kw + mined_kw))
        combined = sorted(clean_keywords_for_display(combined_raw), key=str.lower)

        st.markdown("**All unique keywords**")
        if st_tags:
            st_tags(
                label="",
                text="",
                value=combined,
                maxtags=len(combined),
            )
        else:
            pill_html = "".join(
                f'<span class="pill">{k}</span>' for k in combined
            )
            st.markdown(pill_html, unsafe_allow_html=True)


    # Raw temporal topics as detail for power users
    with st.expander("Raw temporal topics (bucket-level keywords)"):
        temporal = prof.get("temporal_topics", {})
        if not temporal:
            st.write("No temporal topic data.")
        else:
            for bucket, info in temporal.items():
                st.markdown(f"**{bucket}**")
                st.write(
                    "Top keywords:",
                    ", ".join(info.get("top_keywords", [])),
                )
                if info.get("emerging"):
                    st.write("Emerging:", ", ".join(info["emerging"]))
                if info.get("declining"):
                    st.write("Declining:", ", ".join(info["declining"]))
                st.markdown("---")


if __name__ == "__main__":
    main()
