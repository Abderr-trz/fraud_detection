"""
Dashboard Streamlit pour visualiser la détection de fraudes
VERSION FINALE COMPLÈTE - Affiche les prédictions temps réel
"""
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# Configuration de la page
st.set_page_config(
    page_title="Détection de Fraudes Financières",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS personnalisé
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .realtime-badge {
        background-color: #4CAF50;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 1rem;
        font-weight: bold;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_db_connection(db_path='fraud_detection.db'):
    """Connexion à la base de données SQLite"""
    return sqlite3.connect(db_path, check_same_thread=False)

def load_transactions(conn, limit=10000):
    """Charge les transactions depuis la base de données"""
    query = f"SELECT * FROM transactions ORDER BY id DESC LIMIT {limit}"
    return pd.read_sql_query(query, conn)

def load_predictions(conn, limit=1000):
    """Charge les prédictions temps réel depuis la base de données - SANS CACHE"""
    query = f"""
        SELECT 
            p.id,
            p.transaction_id,
            p.is_fraud_predicted,
            p.fraud_probability,
            p.prediction_timestamp,
            t.step,
            t.type,
            t.amount,
            t.nameOrig,
            t.nameDest,
            t.oldbalanceOrg,
            t.newbalanceOrig,
            t.isFraud as realite
        FROM predictions p
        JOIN transactions t ON p.transaction_id = t.id
        ORDER BY p.id DESC
        LIMIT {limit}
    """
    # Pas de cache pour cette requête !
    df = pd.read_sql_query(query, conn)
    return df

def calculate_metrics(df):
    """Calcule les métriques principales"""
    total_transactions = len(df)
    fraud_count = df['isFraud'].sum()
    fraud_percentage = (fraud_count / total_transactions * 100) if total_transactions > 0 else 0
    total_amount = df['amount'].sum()
    fraud_amount = df[df['isFraud'] == 1]['amount'].sum()
    
    return {
        'total_transactions': total_transactions,
        'fraud_count': fraud_count,
        'fraud_percentage': fraud_percentage,
        'total_amount': total_amount,
        'fraud_amount': fraud_amount
    }

def calculate_prediction_metrics(df_pred):
    """Calcule les métriques des prédictions temps réel"""
    if len(df_pred) == 0:
        return {
            'total_predictions': 0,
            'fraud_detected': 0,
            'precision': 0,
            'recall': 0,
            'last_prediction': None
        }
    
    total = len(df_pred)
    fraud_detected = df_pred['is_fraud_predicted'].sum()
    
    # Précision : Sur les fraudes détectées, combien sont vraies ?
    if fraud_detected > 0:
        true_positives = df_pred[
            (df_pred['is_fraud_predicted'] == 1) & (df_pred['realite'] == 1)
        ].shape[0]
        precision = (true_positives / fraud_detected) * 100
    else:
        precision = 0
    
    # Recall : Sur les vraies fraudes, combien détectées ?
    real_frauds = df_pred['realite'].sum()
    if real_frauds > 0:
        recall = (true_positives / real_frauds) * 100 if fraud_detected > 0 else 0
    else:
        recall = 0
    
    last_prediction = df_pred['prediction_timestamp'].iloc[0] if len(df_pred) > 0 else None
    
    return {
        'total_predictions': total,
        'fraud_detected': fraud_detected,
        'precision': precision,
        'recall': recall,
        'last_prediction': last_prediction
    }

def plot_fraud_distribution(df):
    """Graphique de distribution des fraudes"""
    fraud_counts = df['isFraud'].value_counts()
    
    fig = go.Figure(data=[go.Pie(
        labels=['Normal', 'Fraude'],
        values=[fraud_counts.get(0, 0), fraud_counts.get(1, 0)],
        hole=0.4,
        marker_colors=['#4CAF50', '#F44336']
    )])
    
    fig.update_layout(
        title="Distribution des Transactions (Historique)",
        height=400
    )
    
    return fig

def plot_fraud_by_type(df):
    """Graphique des fraudes par type de transaction"""
    fraud_by_type = df[df['isFraud'] == 1].groupby('type').size().reset_index(name='count')
    
    fig = px.bar(
        fraud_by_type,
        x='type',
        y='count',
        title="Fraudes par Type de Transaction (Historique)",
        color='count',
        color_continuous_scale='Reds'
    )
    
    fig.update_layout(height=400)
    
    return fig

def plot_amount_distribution(df):
    """Graphique de distribution des montants"""
    fig = go.Figure()
    
    fig.add_trace(go.Histogram(
        x=df[df['isFraud'] == 0]['amount'],
        name='Normal',
        opacity=0.7,
        marker_color='#4CAF50',
        nbinsx=50
    ))
    
    fig.add_trace(go.Histogram(
        x=df[df['isFraud'] == 1]['amount'],
        name='Fraude',
        opacity=0.7,
        marker_color='#F44336',
        nbinsx=50
    ))
    
    fig.update_layout(
        title="Distribution des Montants des Transactions",
        xaxis_title="Montant",
        yaxis_title="Fréquence",
        barmode='overlay',
        height=400
    )
    
    return fig

def plot_time_series(df):
    """Graphique temporel des transactions"""
    df['hour'] = df['step'] % 24
    fraud_by_hour = df.groupby(['hour', 'isFraud']).size().reset_index(name='count')
    
    fig = px.line(
        fraud_by_hour,
        x='hour',
        y='count',
        color='isFraud',
        title="Transactions par Heure",
        labels={'isFraud': 'Type', 'count': 'Nombre', 'hour': 'Heure'},
        color_discrete_map={0: '#4CAF50', 1: '#F44336'}
    )
    
    fig.update_layout(height=400)
    
    return fig

def plot_prediction_timeline(df_pred):
    """Timeline des prédictions temps réel"""
    if len(df_pred) == 0:
        fig = go.Figure()
        fig.add_annotation(text="Aucune prédiction encore", 
                          xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False)
        fig.update_layout(height=400)
        return fig
    
    df_pred['timestamp'] = pd.to_datetime(df_pred['prediction_timestamp'])
    df_pred = df_pred.sort_values('timestamp')
    
    fig = go.Figure()
    
    # Fraudes détectées
    fraud_pred = df_pred[df_pred['is_fraud_predicted'] == 1]
    fig.add_trace(go.Scatter(
        x=fraud_pred['timestamp'],
        y=fraud_pred['fraud_probability'],
        mode='markers',
        name='Fraude Détectée',
        marker=dict(size=10, color='red')
    ))
    
    # Transactions normales
    normal_pred = df_pred[df_pred['is_fraud_predicted'] == 0]
    fig.add_trace(go.Scatter(
        x=normal_pred['timestamp'],
        y=normal_pred['fraud_probability'],
        mode='markers',
        name='Normal',
        marker=dict(size=5, color='green')
    ))
    
    fig.update_layout(
        title="Timeline des Prédictions Temps Réel",
        xaxis_title="Temps",
        yaxis_title="Probabilité de Fraude",
        height=400
    )
    
    return fig

def display_realtime_alerts(df_pred, limit=10):
    """Affiche les alertes en temps réel"""
    frauds = df_pred[df_pred['is_fraud_predicted'] == 1].head(limit)
    
    if len(frauds) > 0:
        st.markdown("### 🚨 Alertes Temps Réel (Prédictions du Consumer)")
        st.markdown('<span class="realtime-badge">⚡ TEMPS RÉEL</span>', unsafe_allow_html=True)
        
        for idx, row in frauds.iterrows():
            correct = "✅" if row['realite'] == 1 else "❌"
            with st.expander(f"{correct} Alerte #{row['id']} - ${row['amount']:,.2f} - {row['prediction_timestamp']}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Type", row['type'])
                    st.metric("Montant", f"${row['amount']:,.2f}")
                    st.metric("Probabilité", f"{row['fraud_probability']:.2%}")
                
                with col2:
                    st.metric("Prédiction", "FRAUDE 🚨")
                    st.metric("Réalité", "FRAUDE" if row['realite'] == 1 else "NORMAL")
                    st.metric("Résultat", "✅ Correct" if row['realite'] == 1 else "❌ Faux Positif")
                
                with col3:
                    st.metric("Origine", row['nameOrig'][:15] + "...")
                    st.metric("Destination", row['nameDest'][:15] + "...")
                    st.metric("Timestamp", row['prediction_timestamp'])
    else:
        st.info("⏳ Aucune fraude détectée en temps réel pour le moment. Lancez le streaming !")
        st.markdown("""
        **Pour voir les alertes temps réel :**
        ```bash
        # Terminal 2
        python stream.py --mode consumer
        
        # Terminal 3
        python stream.py --mode producer --limit 100
        ```
        """)

def main():
    """Fonction principale du dashboard"""
    
    # En-tête
    st.markdown('<h1 class="main-header">🔍 Détection de Fraudes Financières</h1>', 
                unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.title("⚙️ Configuration")
    
    # Options de rechargement
    auto_refresh = st.sidebar.checkbox("🔄 Rafraîchissement automatique", value=False)
    refresh_interval = st.sidebar.slider("Intervalle (secondes)", 5, 60, 10)
    
    # Limite de données
    data_limit = st.sidebar.selectbox(
        "📊 Nombre de transactions historiques",
        [1000, 5000, 10000, 50000],
        index=2
    )
    
    pred_limit = st.sidebar.selectbox(
        "🔮 Nombre de prédictions temps réel",
        [10, 50, 100, 500, 1000],
        index=2
    )
    
    # Bouton de rechargement manuel
    if st.sidebar.button("🔄 Recharger les données"):
        st.cache_data.clear()
        st.rerun()
    
    # Informations
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ℹ️ Informations")
    st.sidebar.info("""
    **Données Historiques** : Dataset Kaggle (6.3M transactions)
    
    **Temps Réel** : Prédictions du Consumer ML
    """)
    
    # Connexion à la base de données
    try:
        conn = get_db_connection()
        
        # Charger les données
        with st.spinner("Chargement des données..."):
            df = load_transactions(conn, limit=data_limit)
            df_pred = load_predictions(conn, limit=pred_limit)
        
        if len(df) == 0:
            st.warning("⚠️ Aucune transaction trouvée dans la base de données")
            st.info("Exécutez d'abord `python preprocess.py` pour charger les données")
            return
        
        # Calcul des métriques
        metrics = calculate_metrics(df)
        pred_metrics = calculate_prediction_metrics(df_pred)
        
        # Affichage des métriques principales
        st.markdown("## 📈 Données Historiques (Dataset Kaggle)")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Transactions",
                f"{metrics['total_transactions']:,}",
                delta=None
            )
        
        with col2:
            st.metric(
                "Fraudes Réelles",
                f"{metrics['fraud_count']:,}",
                delta=f"{metrics['fraud_percentage']:.2f}%"
            )
        
        with col3:
            st.metric(
                "Montant Total",
                f"${metrics['total_amount']:,.0f}",
                delta=None
            )
        
        with col4:
            st.metric(
                "Montant Fraudé",
                f"${metrics['fraud_amount']:,.0f}",
                delta=f"{(metrics['fraud_amount']/metrics['total_amount']*100):.2f}%"
            )
        
        # Métriques temps réel
        st.markdown("---")
        st.markdown("## ⚡ Prédictions Temps Réel (Consumer)")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            delta_text = "🟢 Actif" if pred_metrics['total_predictions'] > 0 else "🔴 Inactif"
            st.metric(
                "Prédictions Faites",
                f"{pred_metrics['total_predictions']:,}",
                delta=delta_text
            )
        
        with col2:
            st.metric(
                "Fraudes Détectées",
                f"{pred_metrics['fraud_detected']:,}",
                delta=None
            )
        
        with col3:
            precision_display = f"{pred_metrics['precision']:.1f}%" if pred_metrics['precision'] > 0 else "N/A"
            st.metric(
                "Précision",
                precision_display,
                delta=None
            )
        
        with col4:
            if pred_metrics['last_prediction']:
                st.metric(
                    "Dernière Prédiction",
                    pred_metrics['last_prediction'][:19],
                    delta=None
                )
            else:
                st.metric(
                    "Dernière Prédiction",
                    "Aucune",
                    delta=None
                )
        
        # Onglets pour différentes visualisations
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Historique", 
            "⚡ Temps Réel", 
            "🚨 Alertes", 
            "📋 Données"
        ])
        
        with tab1:
            st.markdown("## 📊 Données Historiques (Dataset Kaggle)")
            st.info("Ces données proviennent du CSV prétraité - Ce sont les vraies fraudes du dataset")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.plotly_chart(plot_fraud_distribution(df), use_container_width=True)
            
            with col2:
                st.plotly_chart(plot_fraud_by_type(df), use_container_width=True)
            
            st.plotly_chart(plot_amount_distribution(df), use_container_width=True)
            st.plotly_chart(plot_time_series(df), use_container_width=True)
            
            # Statistiques par type
            st.markdown("### 📊 Statistiques par Type de Transaction")
            stats_by_type = df.groupby('type').agg({
                'amount': ['count', 'sum', 'mean'],
                'isFraud': 'sum'
            }).round(2)
            stats_by_type.columns = ['Nombre', 'Montant Total', 'Montant Moyen', 'Fraudes']
            st.dataframe(stats_by_type, use_container_width=True)
        
        with tab2:
            st.markdown("## ⚡ Prédictions en Temps Réel")
            
            if len(df_pred) > 0:
                st.success(f"✅ {len(df_pred)} prédictions enregistrées")
                st.plotly_chart(plot_prediction_timeline(df_pred), use_container_width=True)
                
                # Tableau de comparaison
                st.markdown("### 📊 Tableau de Comparaison Prédiction vs Réalité")
                comparison = df_pred[['id', 'type', 'amount', 'is_fraud_predicted', 'realite', 'fraud_probability', 'prediction_timestamp']].head(20)
                comparison['Prédiction'] = comparison['is_fraud_predicted'].apply(lambda x: 'FRAUDE 🚨' if x == 1 else 'Normal ✅')
                comparison['Réalité'] = comparison['realite'].apply(lambda x: 'FRAUDE' if x == 1 else 'NORMAL')
                comparison['Résultat'] = comparison.apply(
                    lambda x: '✅ Correct' if x['is_fraud_predicted'] == x['realite'] else '❌ Erreur', 
                    axis=1
                )
                comparison['Probabilité'] = comparison['fraud_probability'].apply(lambda x: f"{x:.2%}")
                
                display_cols = ['id', 'type', 'amount', 'Prédiction', 'Réalité', 'Probabilité', 'Résultat', 'prediction_timestamp']
                st.dataframe(comparison[display_cols], use_container_width=True)
                
                # Statistiques de performance
                st.markdown("### 📈 Statistiques de Performance")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    correct = (df_pred['is_fraud_predicted'] == df_pred['realite']).sum()
                    accuracy = (correct / len(df_pred)) * 100
                    st.metric("Accuracy", f"{accuracy:.2f}%")
                
                with col2:
                    st.metric("Precision", f"{pred_metrics['precision']:.2f}%")
                
                with col3:
                    st.metric("Recall", f"{pred_metrics['recall']:.2f}%")
                
            else:
                st.warning("⏳ Aucune prédiction temps réel pour le moment")
                st.markdown("""
                **Pour lancer le système temps réel :**
                
                1. **Terminal 2 - Consumer (Détecteur)** :
                   ```bash
                   python stream.py --mode consumer
                   ```
                
                2. **Terminal 3 - Producer (Émetteur)** :
                   ```bash
                   python stream.py --mode producer --limit 100
                   ```
                
                3. **Rafraîchir cette page** ou activer le rafraîchissement automatique dans la sidebar
                """)
        
        with tab3:
            display_realtime_alerts(df_pred, limit=20)
        
        with tab4:
            st.markdown("## 📋 Données Brutes")
            
            # Choix de la source
            data_source = st.radio(
                "Source de données :",
                ["Transactions Historiques", "Prédictions Temps Réel"]
            )
            
            if data_source == "Transactions Historiques":
                # Filtres pour transactions
                col1, col2 = st.columns(2)
                
                with col1:
                    filter_type = st.multiselect(
                        "Type de transaction",
                        options=df['type'].unique(),
                        default=df['type'].unique()
                    )
                
                with col2:
                    filter_fraud = st.selectbox(
                        "Statut",
                        options=['Tous', 'Fraudes uniquement', 'Normales uniquement']
                    )
                
                filtered_df = df[df['type'].isin(filter_type)]
                
                if filter_fraud == 'Fraudes uniquement':
                    filtered_df = filtered_df[filtered_df['isFraud'] == 1]
                elif filter_fraud == 'Normales uniquement':
                    filtered_df = filtered_df[filtered_df['isFraud'] == 0]
                
                st.dataframe(
                    filtered_df[['id', 'step', 'type', 'amount', 'nameOrig', 'nameDest', 'isFraud']],
                    use_container_width=True
                )
                
                csv = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📥 Télécharger les transactions",
                    data=csv,
                    file_name=f"transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            
            else:
                # Prédictions temps réel
                if len(df_pred) > 0:
                    st.dataframe(df_pred, use_container_width=True)
                    
                    csv = df_pred.to_csv(index=False)
                    st.download_button(
                        label="📥 Télécharger les prédictions",
                        data=csv,
                        file_name=f"predictions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("Aucune prédiction temps réel disponible")
        
        # Rafraîchissement automatique
        if auto_refresh:
            time.sleep(refresh_interval)
            st.rerun()
    
    except Exception as e:
        st.error(f"❌ Erreur : {str(e)}")
        st.info("Assurez-vous que la base de données existe. Exécutez `python preprocess.py`")

if __name__ == "__main__":
    main()