"""
Script pour réinitialiser les prédictions et tester le temps réel
"""
import sqlite3
import os

def reset_predictions():
    """Supprime toutes les prédictions de la table predictions"""
    db_path = 'fraud_detection.db'
    
    if not os.path.exists(db_path):
        print("❌ Base de données introuvable !")
        print("   Exécutez d'abord : python preprocess.py")
        return
    
    print("=" * 60)
    print("🔄 RÉINITIALISATION DES PRÉDICTIONS")
    print("=" * 60)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Compter avant suppression
    cursor.execute("SELECT COUNT(*) FROM predictions")
    count_before = cursor.fetchone()[0]
    print(f"\n📊 Prédictions actuelles : {count_before:,}")
    
    if count_before == 0:
        print("✅ Table predictions déjà vide !")
        conn.close()
        return
    
    # Demander confirmation
    response = input(f"\n⚠️  Voulez-vous supprimer {count_before:,} prédictions ? (oui/non) : ")
    
    if response.lower() not in ['oui', 'yes', 'o', 'y']:
        print("❌ Annulé par l'utilisateur")
        conn.close()
        return
    
    # Supprimer
    print("\n🗑️  Suppression en cours...")
    cursor.execute("DELETE FROM predictions")
    conn.commit()
    
    # Vérifier
    cursor.execute("SELECT COUNT(*) FROM predictions")
    count_after = cursor.fetchone()[0]
    
    # Reset l'auto-increment
    cursor.execute("DELETE FROM sqlite_sequence WHERE name='predictions'")
    conn.commit()
    
    conn.close()
    
    print(f"✅ Suppression terminée !")
    print(f"   - Avant : {count_before:,} prédictions")
    print(f"   - Après : {count_after:,} prédictions")
    
    print("\n" + "=" * 60)
    print("✅ RÉINITIALISATION RÉUSSIE")
    print("=" * 60)
    print("\n🚀 Vous pouvez maintenant tester le temps réel :")
    print("   1. Terminal 1 : streamlit run dashboard.py")
    print("   2. Terminal 2 : python stream.py --mode consumer")
    print("   3. Terminal 3 : python stream.py --mode producer --limit 100")

def show_stats():
    """Affiche les statistiques de la base de données"""
    db_path = 'fraud_detection.db'
    
    if not os.path.exists(db_path):
        print("❌ Base de données introuvable !")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "=" * 60)
    print("📊 STATISTIQUES DE LA BASE DE DONNÉES")
    print("=" * 60)
    
    # Transactions
    cursor.execute("SELECT COUNT(*) FROM transactions")
    trans_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM transactions WHERE isFraud = 1")
    fraud_count = cursor.fetchone()[0]
    
    # Prédictions
    cursor.execute("SELECT COUNT(*) FROM predictions")
    pred_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM predictions WHERE is_fraud_predicted = 1")
    pred_fraud_count = cursor.fetchone()[0]
    
    # Affichage
    print(f"\n📦 Table TRANSACTIONS (données historiques) :")
    print(f"   - Total : {trans_count:,}")
    print(f"   - Fraudes réelles : {fraud_count:,} ({fraud_count/trans_count*100:.2f}%)")
    
    print(f"\n🔮 Table PREDICTIONS (détections temps réel) :")
    print(f"   - Total : {pred_count:,}")
    print(f"   - Fraudes détectées : {pred_fraud_count:,}")
    
    if pred_count > 0:
        # Dernière prédiction
        cursor.execute("""
            SELECT prediction_timestamp 
            FROM predictions 
            ORDER BY id DESC 
            LIMIT 1
        """)
        last_pred = cursor.fetchone()[0]
        print(f"   - Dernière prédiction : {last_pred}")
        
        # Précision si on a des prédictions
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN t.isFraud = p.is_fraud_predicted THEN 1 ELSE 0 END) as correct
            FROM predictions p
            JOIN transactions t ON p.transaction_id = t.id
        """)
        total, correct = cursor.fetchone()
        if total > 0:
            precision = (correct / total) * 100
            print(f"   - Précision : {precision:.2f}%")
    
    conn.close()
    print("=" * 60)

def main():
    """Menu principal"""
    print("=" * 60)
    print("🔧 UTILITAIRE DE GESTION DE LA BASE DE DONNÉES")
    print("=" * 60)
    print("\nOptions :")
    print("  1. Afficher les statistiques")
    print("  2. Réinitialiser les prédictions")
    print("  3. Quitter")
    
    choice = input("\nChoisissez une option (1-3) : ")
    
    if choice == '1':
        show_stats()
    elif choice == '2':
        reset_predictions()
    elif choice == '3':
        print("👋 Au revoir !")
    else:
        print("❌ Option invalide")

if __name__ == "__main__":
    main()