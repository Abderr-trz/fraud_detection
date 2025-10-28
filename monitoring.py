# monitoring.py
import sqlite3
import time

conn = sqlite3.connect('fraud_detection.db')
cursor = conn.cursor()

print("=== MONITORING TEMPS RÉEL ===")
print("Ctrl+C pour arrêter\n")

previous_count = 0

while True:
    cursor.execute("SELECT COUNT(*) FROM predictions")
    current_count = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COUNT(*) FROM predictions 
        WHERE datetime(prediction_timestamp) > datetime('now', '-10 seconds')
    """)
    recent_count = cursor.fetchone()[0]
    
    new_predictions = current_count - previous_count
    
    if new_predictions > 0:
        print(f"[{time.strftime('%H:%M:%S')}] "
              f"+{new_predictions} nouvelles prédictions | "
              f"Total: {current_count} | "
              f"Dernières 10s: {recent_count} | "
              f"{'🟢 ACTIF' if recent_count > 0 else '🔴 INACTIF'}")
    
    previous_count = current_count
    time.sleep(2)