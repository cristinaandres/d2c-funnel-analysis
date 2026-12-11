import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# --- Page Config ---
st.set_page_config(page_title="D2C Funnel Dashboard", layout="wide")

# --- Find the absolute path to the project root ---
# This goes up one folder from 'app/' to the project root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, 'data', 'processed', 'cleaned_data.csv')

# --- Load Data ---
@st.cache_data # This makes the dashboard load much faster
def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=['date', 'month'])
    return df

df = load_data()

# --- Sidebar Filters ---
st.sidebar.header("Filter Data")
selected_device = st.sidebar.multiselect("Device", options=df['device'].unique(), default=df['device'].unique())
selected_channel = st.sidebar.multiselect("Channel", options=df['channel'].unique(), default=df['channel'].unique())

# Filter the dataframe based on the sidebar
filtered_df = df[(df['device'].isin(selected_device)) & (df['channel'].isin(selected_channel))]

# --- Dashboard Title ---
st.title("🛍️ D2C E-commerce Funnel Analysis")
st.markdown("Interactive dashboard analyzing conversion rates, revenue drivers, and retention.")

# --- Top KPIs ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sessions", f"{len(filtered_df):,}")
col2.metric("Total Purchases", f"{filtered_df['purchase_completed'].sum():,}")
col3.metric("Conversion Rate", f"{(filtered_df['purchase_completed'].mean() * 100):.2f}%")
col4.metric("Total Revenue", f"${filtered_df['revenue'].sum():,.0f}")

st.divider()

# --- Row 1: Funnel and Channel Bar Chart ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Conversion Funnel")
    funnel_stages = ['viewed_product', 'added_to_cart', 'checkout_started', 'purchase_completed']
    stage_labels = ['Viewed Product', 'Added to Cart', 'Started Checkout', 'Purchased']
    counts = [len(filtered_df)] + [filtered_df[s].sum() for s in funnel_stages]
    
    fig_funnel = go.Figure(go.Funnel(
        y=stage_labels,
        x=counts,
        textinfo="value+percent initial",
        marker=dict(color=["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728"])
    ))
    fig_funnel.update_layout(margin=dict(t=30, b=10, l=10, r=10))
    st.plotly_chart(fig_funnel, use_container_width=True)

with col_right:
    st.subheader("Conversion Rate by Channel")
    channel_stats = filtered_df.groupby('channel').agg(
        sessions=('session_id', 'count'),
        purchases=('purchase_completed', 'sum')
    ).reset_index()
    channel_stats['conv_rate'] = (channel_stats['purchases'] / channel_stats['sessions']) * 100
    
    fig_bar = px.bar(channel_stats, x='channel', y='conv_rate', color='channel', text_auto='.2f')
    fig_bar.update_layout(yaxis_title="Conversion Rate (%)", showlegend=False)
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# --- Row 2: Revenue Over Time and Device Breakdown ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Revenue Over Time")
    monthly = filtered_df.groupby(filtered_df['month'].dt.to_period('M'))['revenue'].sum().reset_index()
    monthly['month'] = monthly['month'].astype(str)
    
    fig_line = px.line(monthly, x='month', y='revenue', markers=True)
    fig_line.update_layout(xaxis_title="Month", yaxis_title="Revenue ($)")
    st.plotly_chart(fig_line, use_container_width=True)

with col_right:
    st.subheader("Average Order Value (AOV) by Discount")
    # Only look at purchasers
    purchasers = filtered_df[filtered_df['purchase_completed'] == 1].copy()
    purchasers['Discount Status'] = purchasers['discount_applied'].map({0: 'No Discount', 1: 'Discount Applied'})
    
    aov_stats = purchasers.groupby('Discount Status')['order_value'].mean().reset_index()
    
    fig_aov = px.bar(aov_stats, x='Discount Status', y='order_value', color='Discount Status', text_auto='.2f')
    fig_aov.update_layout(yaxis_title="Avg Order Value ($)", showlegend=False)
    st.plotly_chart(fig_aov, use_container_width=True)