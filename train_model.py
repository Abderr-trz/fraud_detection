"""
Script d'entraînement du modèle Random Forest pour la détection de fraudes
VERSION FINALE
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from imblearn.over_sampling import SMOTE
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

def load_data(file_path='data/transactions_processed.csv'):
    """Charge les données prétraitées"""
    print(f"📂 Chargement des données : {file_path}")
    df = pd.read_csv(file_path)
    print(f"✅ {len(df):,} transactions chargées")
    return df

def prepare_features(df):
    """Prépare les features pour le modèle"""
    print("\n🔧 Préparation des features...")
    
    # Encoder le type de transaction
    type_mapping = {
        'PAYMENT': 0,
        'TRANSFER': 1,
        'CASH_OUT': 2,
        'DEBIT': 3,
        'CASH_IN': 4
    }
    df['type_encoded'] = df['type'].map(type_mapping)
    
    # Sélectionner les features
    feature_columns = [
        'step', 'type_encoded', 'amount', 
        'oldbalanceOrg', 'newbalanceOrig',
        'oldbalanceDest', 'newbalanceDest',
        'amount_to_oldbalance_ratio',
        'balance_change_orig', 'balance_change_dest',
        'is_zero_balance_dest'
    ]
    
    X = df[feature_columns]
    y = df['isFraud']
    
    print(f"✅ Features sélectionnées : {len(feature_columns)}")
    print(f"   Colonnes : {feature_columns}")
    
    return X, y, feature_columns

def balance_dataset(X, y):
    """Équilibre le dataset avec SMOTE"""
    print("\n⚖️  Équilibrage du dataset avec SMOTE...")
    
    fraud_count = y.sum()
    normal_count = len(y) - fraud_count
    print(f"   Avant SMOTE - Fraudes: {fraud_count:,}, Normales: {normal_count:,}")
    
    smote = SMOTE(random_state=42, sampling_strategy=0.3)
    X_balanced, y_balanced = smote.fit_resample(X, y)
    
    fraud_count_after = y_balanced.sum()
    normal_count_after = len(y_balanced) - fraud_count_after
    print(f"   Après SMOTE - Fraudes: {fraud_count_after:,}, Normales: {normal_count_after:,}")
    
    return X_balanced, y_balanced

def train_model(X_train, y_train):
    """Entraîne le modèle Random Forest"""
    print("\n🤖 Entraînement du modèle Random Forest...")
    
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=20,
        min_samples_split=10,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced',
        verbose=1
    )
    
    model.fit(X_train, y_train)
    print("✅ Modèle entraîné avec succès")
    
    return model

def evaluate_model(model, X_test, y_test, feature_names):
    """Évalue le modèle et affiche les métriques"""
    print("\n📊 Évaluation du modèle...")
    
    # Prédictions
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    # Métriques
    print("\n" + "=" * 60)
    print("RAPPORT DE CLASSIFICATION")
    print("=" * 60)
    print(classification_report(y_test, y_pred, target_names=['Normal', 'Fraude']))
    
    # Matrice de confusion
    cm = confusion_matrix(y_test, y_pred)
    print("\n" + "=" * 60)
    print("MATRICE DE CONFUSION")
    print("=" * 60)
    print(f"TN: {cm[0,0]:,} | FP: {cm[0,1]:,}")
    print(f"FN: {cm[1,0]:,} | TP: {cm[1,1]:,}")
    
    # AUC Score
    auc_score = roc_auc_score(y_test, y_pred_proba)
    print(f"\n🎯 AUC-ROC Score: {auc_score:.4f}")
    
    # Feature Importance
    print("\n" + "=" * 60)
    print("IMPORTANCE DES FEATURES")
    print("=" * 60)
    feature_importance = pd.DataFrame({
        'feature': feature_names,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    for idx, row in feature_importance.iterrows():
        print(f"{row['feature']:30s}: {row['importance']:.4f}")
    
    # Sauvegarder les visualisations
    save_visualizations(cm, feature_importance, y_test, y_pred_proba)
    
    return {
        'auc_score': auc_score,
        'confusion_matrix': cm,
        'feature_importance': feature_importance
    }

def save_visualizations(cm, feature_importance, y_test, y_pred_proba):
    """Sauvegarde les graphiques"""
    print("\n📈 Génération des visualisations...")
    
    # Matrice de confusion
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=['Normal', 'Fraude'],
                yticklabels=['Normal', 'Fraude'])
    plt.title('Matrice de Confusion')
    plt.ylabel('Vraie Classe')
    plt.xlabel('Classe Prédite')
    plt.tight_layout()
    plt.savefig('confusion_matrix.png', dpi=300)
    print("   ✅ Matrice de confusion sauvegardée : confusion_matrix.png")
    
    # Feature Importance
    plt.figure(figsize=(10, 6))
    top_features = feature_importance.head(10)
    plt.barh(top_features['feature'], top_features['importance'])
    plt.xlabel('Importance')
    plt.title('Top 10 Features les Plus Importantes')
    plt.tight_layout()
    plt.savefig('feature_importance.png', dpi=300)
    print("   ✅ Importance des features sauvegardée : feature_importance.png")
    
    plt.close('all')

def save_model(model, feature_names):
    """Sauvegarde le modèle entraîné"""
    print("\n💾 Sauvegarde du modèle...")
    
    model_data = {
        'model': model,
        'feature_names': feature_names
    }
    
    joblib.dump(model_data, 'fraud_detection_model.pkl')
    print("✅ Modèle sauvegardé : fraud_detection_model.pkl")

def main():
    """Fonction principale"""
    print("=" * 60)
    print("🤖 ENTRAÎNEMENT DU MODÈLE - DÉTECTION DE FRAUDES")
    print("=" * 60)
    
    # Charger les données
    df = load_data()
    
    # Préparer les features
    X, y, feature_names = prepare_features(df)
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\n📊 Split des données :")
    print(f"   Train: {len(X_train):,} samples")
    print(f"   Test: {len(X_test):,} samples")
    
    # Équilibrer le dataset d'entraînement
    X_train_balanced, y_train_balanced = balance_dataset(X_train, y_train)
    
    # Entraîner le modèle
    model = train_model(X_train_balanced, y_train_balanced)
    
    # Évaluer le modèle
    metrics = evaluate_model(model, X_test, y_test, feature_names)
    
    # Sauvegarder le modèle
    save_model(model, feature_names)
    
    print("\n" + "=" * 60)
    print("✅ ENTRAÎNEMENT TERMINÉ AVEC SUCCÈS")
    print("=" * 60)
    print(f"🎯 AUC-ROC Score final: {metrics['auc_score']:.4f}")
    print(f"📊 Fichiers générés :")
    print(f"   - fraud_detection_model.pkl")
    print(f"   - confusion_matrix.png")
    print(f"   - feature_importance.png")

if __name__ == "__main__":
    main()