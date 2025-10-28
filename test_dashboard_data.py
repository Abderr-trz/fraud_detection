"""
Dashboard Streamlit CORRIGÉ pour visualisation en temps réel
Version sans cache pour résoudre les problèmes de rafraîchissement
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import json
import glob
import time
from datetime import datetime, timedelta
import os
import sys

# Chemin absolu du projet
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Configuration de la page
st.set_page_config(
    page_title="Détection de Fraudes - Temps Réel",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personnalisé
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Titre
st.markdown('<h1 class="main-header">🔍 Détection de Fraudes en Temps Réel</h1>', 
            unsafe_allow_html=True)

# Sidebar
st.sidebar.header("⚙️ Configuration")
auto_refresh = st.sidebar.checkbox("🔄 Auto-refresh", value=True)
refresh_interval = st.sidebar.slider("⏱️ Intervalle (secondes)", 1, 10, 3)

# Debug info
with st.sidebar.expander("🔧 Debug Info"):
    st.write("**Mise à jour :**", datetime.now().strftime("%H:%M:%S"))
    
    incoming_path = os.path.join(PROJECT_ROOT, "data/streaming/incoming/*.json")
    processed_path = os.path.join(PROJECT_ROOT, "data/streaming/processed/*.json")
    alerts_path = os.path.join(PROJECT_ROOT, "data/streaming/alerts/*.json")
    
    incoming_count = len(glob.glob(incoming_path))
    processed_count = len(glob.glob(processed_path))
    alerts_count = len(glob.glob(alerts_path))
    
    st.write(f"📥 Incoming : {incoming_count}")
    st.write(f"✅ Processed : {processed_count}")
    st.write(f"🚨 Alerts : {alerts_count}")


def load_processed_transactions(limit=100):
    """Charge les transactions - SANS CACHE"""
    processed_path = os.path.join(PROJECT_ROOT, "data", "streaming", "processed", "*.json")
    files = glob.glob(processed_path)
    
    if not files:
        return pd.DataFrame()
    
    transactions = []
    files_sorted = sorted(files, key=os.path.getmtime, reverse=True)
    
    for file in files_sorted[:limit]:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                transactions.append({
                    'transaction_id': data['transaction_id'],
                    'timestamp': data['timestamp'],
                    'amount': data['Amount'],
                    'is_fraud': data['prediction_result']['is_fraud'],
                    'probability': data['prediction_result']['probability'],
                    'processing_time': data['processing_time_ms'],
                    'actual_class': data.get('Class', None)
                })
        except:
            continue
    
    if transactions:
        df = pd.DataFrame(transactions)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df.sort_values('timestamp', ascending=False)
    
    return pd.DataFrame()


def load_alerts():
    """Charge les alertes - SANS CACHE"""
    alerts_path = os.path.join(PROJECT_ROOT, "data", "streaming", "alerts", "*.json")
    files = glob.glob(alerts_path)
    
    if not files:
        return pd.DataFrame()
    
    alerts = []
    for file in files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                alert = json.load(f)
                alerts.append(alert)
        except:
            continue
    
    if alerts:
        df = pd.DataFrame(alerts)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df.sort_values('timestamp', ascending=False)
    
    return pd.DataFrame()


# Charger les données
df_transactions = load_processed_transactions(limit=200)
df_alerts = load_alerts()

# Vérifier si des données existent
if df_transactions.empty:
    st.warning("⚠️ Aucune transaction traitée pour le moment")
    st.info("""
    **Pour commencer :**
    1. Terminal 1 : `python run_consumer.py`
    2. Terminal 2 : `python run_producer.py --duration 60`
    3. Revenez ici et actualisez (le dashboard se met à jour automatiquement)
    """)
    
    # Auto-refresh même sans données
    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()
    
    st.stop()

# ===== MÉTRIQUES =====
st.markdown("## 📊 Métriques en Temps Réel")

col1, col2, col3, col4 = st.columns(4)

total = len(df_transactions)
frauds = df_transactions['is_fraud'].sum()
fraud_rate = (frauds / total * 100) if total > 0 else 0
avg_time = df_transactions['processing_time'].mean()

with col1:
    st.metric("💳 Total", f"{total:,}", delta=f"+{len(df_transactions[df_transactions['timestamp'] > (datetime.now() - timedelta(minutes=1))])}")

with col2:
    st.metric("🔴 Fraudes", f"{frauds:,}", delta=f"{fraud_rate:.1f}%", delta_color="inverse")

with col3:
    st.metric("⚡ Temps Moyen", f"{avg_time:.1f}ms")

with col4:
    st.metric("🚨 Alertes", len(df_alerts))

# ===== GRAPHIQUES =====
st.markdown("---")
st.markdown("## 📈 Visualisations")

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 📊 Transactions par Minute")
    
    df_temp = df_transactions.copy()
    df_temp['minute'] = df_temp['timestamp'].dt.floor('T')
    trans_per_min = df_temp.groupby(['minute', 'is_fraud']).size().reset_index(name='count')
    
    normal = trans_per_min[trans_per_min['is_fraud'] == False]
    fraud = trans_per_min[trans_per_min['is_fraud'] == True]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=normal['minute'], y=normal['count'], mode='lines+markers', name='Normal', line=dict(color='green')))
    fig.add_trace(go.Scatter(x=fraud['minute'], y=fraud['count'], mode='lines+markers', name='Fraude', line=dict(color='red')))
    fig.update_layout(height=350, xaxis_title="Temps", yaxis_title="Nombre")
    
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("### 🎲 Distribution Probabilités")
    
    fig = px.histogram(df_transactions, x='probability', color='is_fraud', nbins=50, 
                       color_discrete_map={True: 'red', False: 'green'}, barmode='overlay', opacity=0.7)
    fig.update_layout(height=350)
    
    st.plotly_chart(fig, use_container_width=True)

# ===== ALERTES =====
st.markdown("---")
st.markdown("## 🚨 Alertes Récentes")

if not df_alerts.empty:
    for idx, alert in df_alerts.head(5).iterrows():
        with st.expander(f"⚠️ {alert['alert_id']} - {alert['timestamp'].strftime('%H:%M:%S')} - Prob: {alert['probability']:.2%}", expanded=(idx < 2)):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**ID:** `{alert['transaction_id']}`")
            with col2:
                st.write(f"**Montant:** {alert['amount']:.2f}€")
            with col3:
                st.write(f"**Prob:** {alert['probability']:.2%}")
else:
    st.info("Aucune alerte")

# ===== TABLEAU =====
st.markdown("---")
st.markdown("## 📋 Dernières Transactions")

display = df_transactions.head(20).copy()
display['is_fraud'] = display['is_fraud'].map({True: '🔴 Fraude', False: '🟢 Normal'})
display['probability'] = display['probability'].apply(lambda x: f"{x:.2%}")
display['amount'] = display['amount'].apply(lambda x: f"{x:.2f}€")

display = display[['transaction_id', 'timestamp', 'amount', 'is_fraud', 'probability']]
display.columns = ['ID', 'Horodatage', 'Montant', 'Statut', 'Probabilité']

st.dataframe(display, use_container_width=True, height=400)

# Footer
st.markdown("---")
col1, col2 = st.columns(2)
with col1:
    st.write(f"**Dernière MAJ:** {datetime.now().strftime('%H:%M:%S')}")
with col2:
    throughput = 1000 / avg_time if avg_time > 0 else 0
    st.write(f"**Débit:** {throughput:.0f} tx/s")

# Auto-refresh
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()