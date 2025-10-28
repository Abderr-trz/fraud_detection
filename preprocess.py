"""
Script de prétraitement et insertion des données dans SQLite
VERSION FINALE - Compatible avec CSV sans en-tête
"""
import pandas as pd
import sqlite3
import os
from datetime import datetime

def create_database(db_path='fraud_detection.db'):
    """Crée la base de données et exécute le schéma SQL"""
    print(f"🔧 Création de la base de données : {db_path}")
    
    conn = sqlite3.connect(db_path)
    
    # Lire et exécuter le schéma SQL
    with open('sqlite_schema.sql', 'r', encoding='utf-8') as f:
        schema = f.read()
        conn.executescript(schema)
    
    conn.commit()
    conn.close()
    print("✅ Base de données créée avec succès")

def load_and_clean_data(file_path='data/transactions.csv'):
    """Charge et nettoie les données"""
    print(f"📂 Chargement des données depuis : {file_path}")
    
    # Vérifier si le fichier a un en-tête
    with open(file_path, 'r', encoding='utf-8') as f:
        first_line = f.readline().strip()
    
    # Si la première ligne ne contient pas "step" (pas d'en-tête)
    if not first_line.startswith('step'):
        print("⚠️  Fichier CSV sans en-tête détecté, ajout des noms de colonnes...")
        column_names = ['step', 'type', 'amount', 'nameOrig', 'oldbalanceOrg', 
                       'newbalanceOrig', 'nameDest', 'oldbalanceDest', 
                       'newbalanceDest', 'isFraud', 'isFlaggedFraud']
        df = pd.read_csv(file_path, names=column_names)
    else:
        print("✅ Fichier CSV avec en-tête détecté")
        df = pd.read_csv(file_path)
    
    print(f"📊 Données chargées : {len(df):,} transactions")
    print(f"🔍 Colonnes : {df.columns.tolist()}")
    
    # Vérifier les valeurs manquantes
    missing = df.isnull().sum()
    if missing.any():
        print(f"⚠️  Valeurs manquantes détectées :\n{missing[missing > 0]}")
        df = df.dropna()
        print(f"✅ Valeurs manquantes supprimées. Nouvelles données : {len(df):,} transactions")
    
    # Statistiques sur les fraudes
    fraud_count = df['isFraud'].sum()
    fraud_pct = (fraud_count / len(df)) * 100
    print(f"\n📈 Statistiques des fraudes :")
    print(f"   - Total fraudes : {fraud_count:,}")
    print(f"   - Pourcentage : {fraud_pct:.2f}%")
    print(f"   - Types de transactions : {df['type'].unique()}")
    
    return df

def insert_data_to_db(df, db_path='fraud_detection.db', batch_size=10000):
    """Insère les données dans SQLite par batch"""
    print(f"\n💾 Insertion des données dans la base de données...")
    
    conn = sqlite3.connect(db_path)
    
    # Insérer par batch pour améliorer les performances
    total_rows = len(df)
    for i in range(0, total_rows, batch_size):
        batch = df.iloc[i:i+batch_size]
        batch.to_sql('transactions', conn, if_exists='append', index=False)
        progress = min(i+batch_size, total_rows)
        print(f"   Progression : {progress:,}/{total_rows:,} transactions insérées ({(progress/total_rows*100):.1f}%)")
    
    conn.commit()
    
    # Vérifier l'insertion
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM transactions")
    count = cursor.fetchone()[0]
    print(f"✅ Insertion terminée : {count:,} transactions dans la base")
    
    conn.close()

def generate_features(df):
    """Génère des features additionnelles pour le modèle"""
    print("\n🔬 Génération de features additionnelles...")
    
    # Feature Engineering
    df['amount_to_oldbalance_ratio'] = df['amount'] / (df['oldbalanceOrg'] + 1)
    df['balance_change_orig'] = df['oldbalanceOrg'] - df['newbalanceOrig']
    df['balance_change_dest'] = df['newbalanceDest'] - df['oldbalanceDest']
    df['is_zero_balance_dest'] = (df['oldbalanceDest'] == 0).astype(int)
    
    print("✅ Features générées :")
    print("   - amount_to_oldbalance_ratio")
    print("   - balance_change_orig")
    print("   - balance_change_dest")
    print("   - is_zero_balance_dest")
    
    return df

def main():
    """Fonction principale"""
    print("=" * 60)
    print("🚀 PRÉTRAITEMENT DES DONNÉES - DÉTECTION DE FRAUDES")
    print("=" * 60)
    
    # Créer la base de données
    create_database()
    
    # Charger et nettoyer les données
    df = load_and_clean_data()
    
    # Générer des features
    df = generate_features(df)
    
    # Insérer dans la base de données
    insert_data_to_db(df)
    
    # Sauvegarder aussi une version CSV avec les features
    output_path = 'data/transactions_processed.csv'
    print(f"\n💾 Sauvegarde du dataset enrichi...")
    df.to_csv(output_path, index=False)
    print(f"✅ Dataset avec features sauvegardé : {output_path}")
    
    print("\n" + "=" * 60)
    print("✅ PRÉTRAITEMENT TERMINÉ AVEC SUCCÈS")
    print("=" * 60)
    print(f"\n📊 Résumé :")
    print(f"   - Transactions : {len(df):,}")
    print(f"   - Fraudes : {df['isFraud'].sum():,}")
    print(f"   - Features : {len(df.columns)}")
    print(f"   - Taille DB : {os.path.getsize('fraud_detection.db') / (1024**3):.2f} GB")

if __name__ == "__main__":
    main()