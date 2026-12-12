import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="SDG 3 Malaysia Influenza Early Warning System",
    page_icon="🩺",
    layout="wide"
)

@st.cache_data
def load_data():
    df = pd.read_csv("predictions_influenza_malaysia.csv")
    df["week_start"] = pd.to_datetime(df["week_start"])
    return df.sort_values("week_start").reset_index(drop=True)

df = load_data()

# --- SIDEBAR FILTERS (Mandatory Component 2: >=2 Interactive Filters) ---
st.sidebar.header("Surveillance Controls")

region_map = {
    "Malaysia (National Mean)": "temp_mean_c",
    "Kuala Lumpur": "temp_mean_kuala_lumpur_c",
    "Johor Bahru": "temp_mean_johor_bahru_c",
    "George Town (Penang)": "temp_mean_george_town_c",
    "Kota Bharu (Kelantan)": "temp_mean_kota_bharu_c",
    "Kota Kinabalu (Sabah)": "temp_mean_kota_kinabalu_c",
    "Kuching (Sarawak)": "temp_mean_kuching_c",
}
selected_region = st.sidebar.selectbox("1. Select Meteorological Hub", list(region_map.keys()))
temp_col = region_map[selected_region]

years = sorted(df["iso_year"].unique())
selected_years = st.sidebar.slider(
    "2. Select Year Horizon",
    min_value=int(min(years)),
    max_value=int(max(years)),
    value=(int(min(years)), int(max(years)))
)

threshold_pct = st.sidebar.slider(
    "3. Epidemic Positivity Threshold (%)",
    min_value=12.0,
    max_value=25.0,
    value=19.0,
    step=0.5
)

filtered_df = df[(df["iso_year"] >= selected_years[0]) & (df["iso_year"] <= selected_years[1])].copy()
selected_week = st.sidebar.selectbox(
    "4. Inspect Specific Surveillance Week",
    options=filtered_df["year_week"].tolist(),
    index=len(filtered_df) - 1
)

current_row = filtered_df[filtered_df["year_week"] == selected_week].iloc[0]
prev_idx = max(0, filtered_df.index.get_loc(current_row.name) - 1)
prev_row = filtered_df.iloc[prev_idx]

# --- HEADER ---
st.title("UN SDG 3: Malaysia Influenza Outbreak Early Warning & Decision Support")
st.caption("BIT34503 Data Science | Harmonized WHO FluNet Virological Surveillance & Meteorological Data (2022–2026)")

# --- TOP-ROW EXECUTIVE KPI CARDS (Mandatory Component 1) ---
k1, k2, k3, k4 = st.columns(4)
k1.metric("Active Surveillance Hub", selected_region, f"Week: {selected_week}")
k2.metric(
    "Weekly Positivity Rate",
    f"{current_row['positivity_rate_pct']:.2f}%",
    f"{current_row['positivity_rate_pct'] - prev_row['positivity_rate_pct']:+.2f}% vs prior week"
)
k3.metric(
    "Historical Baseline (Median)",
    f"{df['positivity_rate_pct'].median():.2f}%",
    f"Threshold: {threshold_pct:.1f}%"
)
k4.metric(
    "Next-Week Outbreak Risk",
    f"{current_row['outbreak_prob'] * 100:.1f}%",
    f"{current_row[temp_col]:.1f}°C ({selected_region.split(' ')[0]})"
)

st.divider()

# --- ROW 2: FEVER CHART + RISK GAUGE (Mandatory Components 3 & 4) ---
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("Descriptive & Predictive: Longitudinal Fever Chart")
    fig_fever = go.Figure()
    fig_fever.add_trace(go.Scatter(
        x=filtered_df["week_start"],
        y=filtered_df["positivity_rate_pct"],
        mode="lines+markers",
        name="Observed Positivity (%)",
        line=dict(color="#1f77b4", width=2.5),
        marker=dict(size=5)
    ))
    fig_fever.add_hline(
        y=threshold_pct,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Epidemic Threshold ({threshold_pct:.1f}%)",
        annotation_position="top left"
    )
    fig_fever.update_layout(
        xaxis_title="Surveillance Week",
        yaxis_title="Influenza Positivity Rate (%)",
        height=390,
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig_fever, use_container_width=True)

with col_right:
    st.subheader("Early Warning Risk Gauge")
    risk_pct = current_row["outbreak_prob"] * 100
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=risk_pct,
        number={"suffix": "%"},
        title={"text": f"Outbreak Probability ({selected_week})"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#111827"},
            "steps": [
                {"range": [0, 40], "color": "#2ecc71"},
                {"range": [40, 70], "color": "#f39c12"},
                {"range": [70, 100], "color": "#e74c3c"},
            ],
            "threshold": {"line": {"color": "black", "width": 3}, "thickness": 0.75, "value": risk_pct}
        }
    ))
    fig_gauge.update_layout(height=390, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_gauge, use_container_width=True)

# --- ROW 3: DIAGNOSTIC SCATTER + PRESCRIPTIVE ALERT BANNER (Mandatory Component 5) ---
col_diag, col_presc = st.columns([1.3, 1])

with col_diag:
    st.subheader(f"Diagnostic: {selected_region} Temp vs. Positivity")
    fig_scatter = px.scatter(
        filtered_df,
        x=temp_col,
        y="positivity_rate_pct",
        color="iso_year",
        trendline="ols",
        labels={temp_col: f"{selected_region} Weekly Mean Temp (°C)", "positivity_rate_pct": "Positivity Rate (%)"},
        height=340
    )
    fig_scatter.update_layout(margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_scatter, use_container_width=True)

with col_presc:
    st.subheader("Prescriptive Decision Support Protocol")
    level = current_row["alert_level"]
    action = current_row["prescriptive_action"]

    if "RED" in level:
        st.error(f"**{level}**\n\n{action}")
    elif "AMBER" in level:
        st.warning(f"**{level}**\n\n{action}")
    else:
        st.success(f"**{level}**\n\n{action}")

    st.markdown("**Dominant Subtype Breakdown (Selected Week):**")
    st.write(
        f"- **Influenza A (H1N1pdm09):** {int(current_row['A_H1N1pdm09'])} cases\n"
        f"- **Influenza A (H3):** {int(current_row['A_H3'])} cases\n"
        f"- **Influenza B:** {int(current_row['influenza_B'])} cases"
    )
