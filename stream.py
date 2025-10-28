"""
Script de streaming des transactions via Kafka
Simule l'arrivée de transactions en temps réel
"""
import json
import time
import pandas as pd
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import NoBrokersAvailable
import joblib
import sqlite3
from datetime import datetime
import argparse

class TransactionProducer:
    """Producteur Kafka pour envoyer des transactions"""
    
    def __init__(self, bootstrap_servers='localhost:9092', topic='transactions'):
        self.topic = topic
        print(f"🔌 Connexion au broker Kafka : {bootstrap_servers}")
        
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                acks='all',
                retries=3
            )
            print(f"✅ Producteur connecté au topic : {self.topic}")
        except NoBrokersAvailable:
            print("❌ Erreur : Impossible de se connecter à Kafka")
            print("   Assurez-vous que Kafka et Zookeeper sont démarrés (docker-compose up -d)")
            raise
    
    def send_transaction(self, transaction):
        """Envoie une transaction au topic Kafka"""
        try:
            future = self.producer.send(self.topic, transaction)
            future.get(timeout=10)
            return True
        except Exception as e:
            print(f"❌ Erreur lors de l'envoi : {e}")
            return False
    
    def stream_from_csv(self, file_path='data/transactions_processed.csv', delay=1, limit=None):
        """Streame des transactions depuis un CSV"""
        print(f"\n📡 Démarrage du streaming depuis : {file_path}")
        print(f"⏱️  Délai entre les transactions : {delay} seconde(s)")
        
        df = pd.read_csv(file_path)
        
        if limit:
            df = df.head(limit)
            print(f"📊 Limitation à {limit} transactions")
        
        total = len(df)
        print(f"📊 Total de transactions à streamer : {total}")
        print("\n🚀 Début du streaming...\n")
        
        for idx, row in df.iterrows():
            transaction = row.to_dict()
            
            # Convertir les types numpy en types Python natifs
            transaction = {k: (int(v) if isinstance(v, (np.integer, np.int64)) 
                              else float(v) if isinstance(v, (np.floating, np.float64))
                              else v) for k, v in transaction.items()}
            
            if self.send_transaction(transaction):
                fraud_status = "🔴 FRAUDE" if transaction.get('isFraud') == 1 else "🟢 Normal"
                print(f"[{idx+1}/{total}] {fraud_status} | Type: {transaction.get('type'):10s} | "
                      f"Montant: ${transaction.get('amount'):,.2f}")
            
            time.sleep(delay)
        
        print(f"\n✅ Streaming terminé : {total} transactions envoyées")
        self.close()
    
    def close(self):
        """Ferme le producteur"""
        self.producer.flush()
        self.producer.close()

class TransactionConsumer:
    """Consommateur Kafka pour recevoir et analyser les transactions"""
    
    def __init__(self, bootstrap_servers='localhost:9092', topic='transactions', 
                 model_path='fraud_detection_model.pkl', db_path='fraud_detection.db'):
        self.topic = topic
        self.db_path = db_path
        
        print(f"🔌 Connexion au broker Kafka : {bootstrap_servers}")
        
        try:
            self.consumer = KafkaConsumer(
                topic,
                bootstrap_servers=bootstrap_servers,
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id='fraud-detection-group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8'))
            )
            print(f"✅ Consommateur connecté au topic : {self.topic}")
        except NoBrokersAvailable:
            print("❌ Erreur : Impossible de se connecter à Kafka")
            raise
        
        # Charger le modèle
        print(f"🤖 Chargement du modèle : {model_path}")
        model_data = joblib.load(model_path)
        self.model = model_data['model']
        self.feature_names = model_data['feature_names']
        print("✅ Modèle chargé avec succès")
    
    def prepare_features(self, transaction):
        """Prépare les features pour la prédiction"""
        type_mapping = {
            'PAYMENT': 0, 'TRANSFER': 1, 'CASH_OUT': 2, 'DEBIT': 3, 'CASH_IN': 4
        }
        
        features = {
            'step': transaction.get('step', 0),
            'type_encoded': type_mapping.get(transaction.get('type', 'PAYMENT'), 0),
            'amount': transaction.get('amount', 0),
            'oldbalanceOrg': transaction.get('oldbalanceOrg', 0),
            'newbalanceOrig': transaction.get('newbalanceOrig', 0),
            'oldbalanceDest': transaction.get('oldbalanceDest', 0),
            'newbalanceDest': transaction.get('newbalanceDest', 0),
            'amount_to_oldbalance_ratio': transaction.get('amount_to_oldbalance_ratio', 0),
            'balance_change_orig': transaction.get('balance_change_orig', 0),
            'balance_change_dest': transaction.get('balance_change_dest', 0),
            'is_zero_balance_dest': transaction.get('is_zero_balance_dest', 0)
        }
        
        return pd.DataFrame([features])[self.feature_names]
    
    def predict_fraud(self, transaction):
        """Prédit si une transaction est frauduleuse"""
        X = self.prepare_features(transaction)
        prediction = self.model.predict(X)[0]
        probability = self.model.predict_proba(X)[0][1]
        
        return prediction, probability
    
    def save_prediction(self, transaction, prediction, probability):
        """Sauvegarde la prédiction dans la base de données"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Note: Dans un vrai système, transaction_id viendrait de la table transactions
        cursor.execute("""
            INSERT INTO predictions (transaction_id, is_fraud_predicted, fraud_probability)
            VALUES (?, ?, ?)
        """, (0, int(prediction), float(probability)))
        
        conn.commit()
        conn.close()
    
    def consume(self):
        """Consomme et analyse les transactions en temps réel"""
        print("\n🎧 En écoute des transactions...\n")
        
        try:
            count = 0
            fraud_detected = 0
            
            for message in self.consumer:
                transaction = message.value
                count += 1
                
                # Prédire la fraude
                prediction, probability = self.predict_fraud(transaction)
                
                # Sauvegarder la prédiction
                self.save_prediction(transaction, prediction, probability)
                
                # Afficher le résultat
                is_fraud_actual = transaction.get('isFraud', 0)
                
                if prediction == 1:
                    fraud_detected += 1
                    status = "🚨 FRAUDE DÉTECTÉE"
                    print(f"\n{status}")
                    print(f"   Montant: ${transaction.get('amount', 0):,.2f}")
                    print(f"   Type: {transaction.get('type', 'N/A')}")
                    print(f"   Probabilité: {probability:.2%}")
                    print(f"   Réalité: {'FRAUDE' if is_fraud_actual == 1 else 'NORMAL'}")
                else:
                    print(f"[{count}] ✅ Transaction normale | Montant: ${transaction.get('amount', 0):,.2f}")
                
        except KeyboardInterrupt:
            print(f"\n\n⏹️  Arrêt du consommateur")
            print(f"📊 Statistiques :")
            print(f"   Total analysé: {count}")
            print(f"   Fraudes détectées: {fraud_detected}")
        finally:
            self.consumer.close()

def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(description='Streaming de transactions avec Kafka')
    parser.add_argument('--mode', choices=['producer', 'consumer'], required=True,
                       help='Mode de fonctionnement')
    parser.add_argument('--delay', type=float, default=1.0,
                       help='Délai entre les transactions (mode producer)')
    parser.add_argument('--limit', type=int, default=None,
                       help='Nombre de transactions à envoyer (mode producer)')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("📡 KAFKA STREAMING - DÉTECTION DE FRAUDES")
    print("=" * 60)
    
    if args.mode == 'producer':
        producer = TransactionProducer()
        producer.stream_from_csv(delay=args.delay, limit=args.limit)
    else:
        consumer = TransactionConsumer()
        consumer.consume()

if __name__ == "__main__":
    import numpy as np
    main()