"""
Script de test pour vérifier que l'installation est correcte
"""
import sys
import os
from pathlib import Path

def print_section(title):
    """Affiche un titre de section"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def test_python_version():
    """Vérifie la version de Python"""
    print_section("TEST 1: Version Python")
    version = sys.version_info
    print(f"Version Python: {version.major}.{version.minor}.{version.micro}")
    
    if version.major >= 3 and version.minor >= 8:
        print("✅ Version Python OK (>= 3.8)")
        return True
    else:
        print("❌ Version Python insuffisante (nécessite >= 3.8)")
        return False

def test_dependencies():
    """Vérifie les dépendances Python"""
    print_section("TEST 2: Dépendances Python")
    
    required_packages = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'sklearn': 'scikit-learn',
        'imblearn': 'imbalanced-learn',
        'kafka': 'kafka-python',
        'streamlit': 'streamlit',
        'plotly': 'plotly',
        'joblib': 'joblib'
    }
    
    all_ok = True
    for module, package in required_packages.items():
        try:
            __import__(module)
            print(f"✅ {package:25s} - Installé")
        except ImportError:
            print(f"❌ {package:25s} - MANQUANT")
            all_ok = False
    
    return all_ok

def test_file_structure():
    """Vérifie la structure des fichiers"""
    print_section("TEST 3: Structure des Fichiers")
    
    required_files = {
        'sqlite_schema.sql': 'Schéma SQL',
        'preprocess.py': 'Script de prétraitement',
        'train_model.py': 'Script d\'entraînement',
        'stream.py': 'Script de streaming',
        'dashboard.py': 'Dashboard Streamlit',
        'docker-compose.yml': 'Configuration Docker',
        'requirements.txt': 'Dépendances'
    }
    
    all_ok = True
    for file, description in required_files.items():
        if Path(file).exists():
            print(f"✅ {file:25s} - {description}")
        else:
            print(f"❌ {file:25s} - MANQUANT")
            all_ok = False
    
    return all_ok

def test_data_folder():
    """Vérifie le dossier data"""
    print_section("TEST 4: Dossier Data")
    
    if not Path('data').exists():
        print("❌ Dossier 'data/' n'existe pas")
        print("   → Créez-le avec: mkdir data")
        return False
    
    print("✅ Dossier 'data/' existe")
    
    if Path('data/transactions.csv').exists():
        size = Path('data/transactions.csv').stat().st_size / (1024**3)
        print(f"✅ transactions.csv existe ({size:.2f} GB)")
        return True
    else:
        print("⚠️  transactions.csv n'existe pas")
        print("   → Téléchargez-le depuis Kaggle")
        print("   → https://www.kaggle.com/datasets/ealaxi/paysim1")
        return False

def test_docker():
    """Vérifie Docker"""
    print_section("TEST 5: Docker")
    
    try:
        import subprocess
        result = subprocess.run(['docker', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f"✅ Docker installé: {result.stdout.strip()}")
            
            # Test docker-compose
            result = subprocess.run(['docker-compose', '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print(f"✅ Docker Compose installé: {result.stdout.strip()}")
                return True
            else:
                print("❌ Docker Compose non trouvé")
                return False
        else:
            print("❌ Docker non trouvé ou non démarré")
            return False
    except FileNotFoundError:
        print("❌ Docker n'est pas installé")
        print("   → Installez Docker Desktop")
        return False
    except subprocess.TimeoutExpired:
        print("❌ Docker ne répond pas")
        return False

def test_database():
    """Vérifie si la base de données existe"""
    print_section("TEST 6: Base de Données")
    
    if Path('fraud_detection.db').exists():
        import sqlite3
        conn = sqlite3.connect('fraud_detection.db')
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT COUNT(*) FROM transactions")
            count = cursor.fetchone()[0]
            print(f"✅ Base de données existe")
            print(f"   Transactions: {count:,}")
            conn.close()
            return True
        except sqlite3.OperationalError:
            print("⚠️  Base de données existe mais vide")
            print("   → Exécutez: python preprocess.py")
            conn.close()
            return False
    else:
        print("⚠️  Base de données n'existe pas encore")
        print("   → Exécutez: python preprocess.py")
        return False

def test_model():
    """Vérifie si le modèle existe"""
    print_section("TEST 7: Modèle ML")
    
    if Path('fraud_detection_model.pkl').exists():
        try:
            import joblib
            model_data = joblib.load('fraud_detection_model.pkl')
            print("✅ Modèle ML existe et peut être chargé")
            print(f"   Features: {len(model_data['feature_names'])}")
            return True
        except Exception as e:
            print(f"❌ Erreur lors du chargement du modèle: {e}")
            return False
    else:
        print("⚠️  Modèle ML n'existe pas encore")
        print("   → Exécutez: python train_model.py")
        return False

def test_kafka_connection():
    """Vérifie si Kafka est accessible"""
    print_section("TEST 8: Connexion Kafka")
    
    try:
        from kafka import KafkaProducer
        from kafka.errors import NoBrokersAvailable
        
        try:
            producer = KafkaProducer(
                bootstrap_servers='localhost:9092',
                request_timeout_ms=5000
            )
            producer.close()
            print("✅ Kafka est accessible sur localhost:9092")
            return True
        except NoBrokersAvailable:
            print("⚠️  Kafka n'est pas accessible")
            print("   → Démarrez Kafka: docker-compose up -d")
            return False
    except ImportError:
        print("❌ Module kafka-python non installé")
        return False

def generate_report(results):
    """Génère le rapport final"""
    print_section("RAPPORT FINAL")
    
    total = len(results)
    passed = sum(results.values())
    
    print(f"\nTests réussis: {passed}/{total}")
    print(f"Pourcentage: {(passed/total)*100:.1f}%\n")
    
    status_map = {
        'python_version': 'Version Python',
        'dependencies': 'Dépendances',
        'file_structure': 'Structure fichiers',
        'data_folder': 'Dossier Data',
        'docker': 'Docker',
        'database': 'Base de données',
        'model': 'Modèle ML',
        'kafka': 'Kafka'
    }
    
    print("Détails:")
    for key, status in results.items():
        icon = "✅" if status else "❌"
        print(f"  {icon} {status_map[key]}")
    
    if passed == total:
        print("\n🎉 Tous les tests sont passés ! Vous êtes prêt !")
        print("\nProchaines étapes:")
        print("  1. streamlit run dashboard.py")
        print("  2. python stream.py --mode consumer")
        print("  3. python stream.py --mode producer --limit 100")
    elif passed >= total - 2:
        print("\n✅ Configuration presque complète !")
        print("\nActions requises:")
        if not results['database']:
            print("  → python preprocess.py")
        if not results['model']:
            print("  → python train_model.py")
        if not results['kafka']:
            print("  → docker-compose up -d")
    else:
        print("\n⚠️  Configuration incomplète")
        print("\nSuivez le guide d'installation dans README.md")

def main():
    """Fonction principale"""
    print("=" * 60)
    print("  🔍 TEST DE CONFIGURATION")
    print("  Détection de Fraudes Financières")
    print("=" * 60)
    
    results = {}
    
    # Exécution des tests
    results['python_version'] = test_python_version()
    results['dependencies'] = test_dependencies()
    results['file_structure'] = test_file_structure()
    results['data_folder'] = test_data_folder()
    results['docker'] = test_docker()
    results['database'] = test_database()
    results['model'] = test_model()
    results['kafka'] = test_kafka_connection()
    
    # Rapport final
    generate_report(results)

if __name__ == "__main__":
    main()