# 🔍 Système de Détection de Fraudes Financières

Projet de détection de fraudes en temps réel utilisant Machine Learning, Kafka et Streamlit.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Kafka](https://img.shields.io/badge/Kafka-3.5-red.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.29-brightgreen.svg)

## 📋 Table des matières

- [Vue d'ensemble](#vue-densemble)
- [Architecture](#architecture)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Structure du projet](#structure-du-projet)
- [Dataset](#dataset)
- [Résultats](#résultats)

---

## 🎯 Vue d'ensemble

Ce projet implémente un système complet de détection de fraudes financières comprenant :

- **Machine Learning** : Modèle Random Forest pour classifier les transactions
- **Streaming en temps réel** : Apache Kafka pour simuler des flux de transactions
- **Base de données** : SQLite pour stocker les transactions et prédictions
- **Dashboard interactif** : Streamlit pour visualiser les résultats en temps réel
- **Feature Engineering** : Création de features avancées pour améliorer la détection

---

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│   Dataset   │────▶│  Preprocess  │────▶│   SQLite DB    │
│ (Kaggle)    │     │  + Features  │     │                │
└─────────────┘     └──────────────┘     └────────────────┘
                                                  │
                                                  ▼
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│   Kafka     │────▶│  Consumer +  │────▶│  Predictions   │
│  Producer   │     │  ML Model    │     │  (Database)    │
└─────────────┘     └──────────────┘     └────────────────┘
                                                  │
                                                  ▼
                                          ┌────────────────┐
                                          │   Streamlit    │
                                          │   Dashboard    │
                                          └────────────────┘
```

---

## 🚀 Installation

### Prérequis

- Python 3.8+
- Docker et Docker Compose
- 4 GB RAM minimum
- 2 GB d'espace disque

### Étape 1 : Cloner le projet

```bash
git clone <votre-repo>
cd app-detection-fraud
```

### Étape 2 : Télécharger le dataset

1. Allez sur [Kaggle - Synthetic Financial Dataset](https://www.kaggle.com/datasets/ealaxi/paysim1)
2. Téléchargez `PS_20174392719_1491204439457_log.csv`
3. Renommez-le en `transactions.csv`
4. Placez-le dans le dossier `data/`

```bash
mkdir -p data
# Placez votre fichier transactions.csv ici
```

### Étape 3 : Créer l'environnement virtuel

```bash
python -m venv venv

# Sur Windows
venv\Scripts\activate

# Sur Linux/Mac
source venv/bin/activate
```

### Étape 4 : Installer les dépendances

```bash
pip install -r requirements.txt
```

### Étape 5 : Démarrer Kafka avec Docker

```bash
docker-compose up -d
```

Vérifiez que Kafka fonctionne :
```bash
docker-compose ps
```

---

## 💻 Utilisation

### 1️⃣ Prétraitement des données

Cette étape charge le dataset, génère les features et crée la base SQLite.

```bash
python preprocess.py
```

**Sortie attendue :**
```
🔧 Création de la base de données : fraud_detection.db
✅ Base de données créée avec succès
📂 Chargement des données depuis : data/transactions.csv
📊 Données chargées : 6362620 transactions
🔬 Génération de features additionnelles...
💾 Insertion des données dans la base de données...
✅ PRÉTRAITEMENT TERMINÉ AVEC SUCCÈS
```

---

### 2️⃣ Entraînement du modèle

Cette étape entraîne le modèle Random Forest et sauvegarde le modèle.

```bash
python train_model.py
```

**Sortie attendue :**
```
🤖 Entraînement du modèle Random Forest...
⚖️  Équilibrage du dataset avec SMOTE...
📊 Évaluation du modèle...
🎯 AUC-ROC Score: 0.9856
💾 Modèle sauvegardé : fraud_detection_model.pkl
```

**Fichiers générés :**
- `fraud_detection_model.pkl` : Modèle ML entraîné
- `confusion_matrix.png` : Matrice de confusion
- `feature_importance.png` : Importance des features

---

### 3️⃣ Streaming avec Kafka

#### Option A : Producteur (Envoyer des transactions)

Ouvrez un terminal et exécutez :

```bash
python stream.py --mode producer --delay 0.5 --limit 100
```

**Paramètres :**
- `--delay` : Délai entre les transactions (secondes)
- `--limit` : Nombre de transactions à envoyer (optionnel)

**Sortie attendue :**
```
📡 Démarrage du streaming depuis : data/transactions_processed.csv
🚀 Début du streaming...
[1/100] 🟢 Normal | Type: PAYMENT    | Montant: $9,839.64
[2/100] 🔴 FRAUDE | Type: TRANSFER   | Montant: $181,000.00
```

#### Option B : Consommateur (Analyser les transactions)

Ouvrez un **nouveau terminal** et exécutez :

```bash
python stream.py --mode consumer
```

**Sortie attendue :**
```
🎧 En écoute des transactions...
[1] ✅ Transaction normale | Montant: $9,839.64

🚨 FRAUDE DÉTECTÉE
   Montant: $181,000.00
   Type: TRANSFER
   Probabilité: 98.76%
   Réalité: FRAUDE
```

---

### 4️⃣ Dashboard Streamlit

Lancez le dashboard pour visualiser les résultats :

```bash
streamlit run dashboard.py
```

Le dashboard s'ouvrira automatiquement dans votre navigateur à `http://localhost:8501`

**Fonctionnalités du dashboard :**
- 📈 Métriques principales (total transactions, fraudes détectées)
- 📊 Graphiques interactifs (distribution, montants, timeline)
- 🚨 Alertes en temps réel des fraudes détectées
- 📋 Table des données avec filtres
- 📥 Export des données en CSV

---

## 📁 Structure du projet

```
app-detection-fraud/
├── data/
│   ├── transactions.csv              # Dataset original (à télécharger)
│   └── transactions_processed.csv    # Dataset avec features (généré)
│
├── venv/                             # Environnement virtuel Python
│
├── fraud_detection.db                # Base SQLite (générée)
├── fraud_detection_model.pkl         # Modèle ML entraîné (généré)
├── confusion_matrix.png              # Visualisation (générée)
├── feature_importance.png            # Visualisation (générée)
│
├── sqlite_schema.sql                 # Schéma de la base de données
├── preprocess.py                     # Script de prétraitement
├── train_model.py                    # Script d'entraînement ML
├── stream.py                         # Script Kafka producer/consumer
├── dashboard.py                      # Dashboard Streamlit
│
├── requirements.txt                  # Dépendances Python
├── docker-compose.yml                # Configuration Kafka/Zookeeper
└── README.md                         # Documentation
```

---

## 📊 Dataset

**Source :** [Kaggle - Synthetic Financial Dataset](https://www.kaggle.com/datasets/ealaxi/paysim1)

### Caractéristiques

- **Taille :** ~6.3 millions de transactions
- **Période :** 30 jours simulés
- **Types de transactions :** PAYMENT, TRANSFER, CASH_OUT, DEBIT, CASH_IN
- **Taux de fraude :** ~0.13% (déséquilibré)

### Colonnes

| Colonne | Description |
|---------|-------------|
| `step` | Unité de temps (1 step = 1 heure) |
| `type` | Type de transaction |
| `amount` | Montant de la transaction |
| `nameOrig` | ID du client initiateur |
| `oldbalanceOrg` | Solde avant transaction (origine) |
| `newbalanceOrig` | Solde après transaction (origine) |
| `nameDest` | ID du destinataire |
| `oldbalanceDest` | Solde avant transaction (destination) |
| `newbalanceDest` | Solde après transaction (destination) |
| `isFraud` | 1 si fraude, 0 sinon |
| `isFlaggedFraud` | Marquage système (montant > 200k) |

---

## 🎯 Résultats

### Performance du modèle

- **AUC-ROC Score :** ~0.98
- **Précision (Fraudes) :** ~95%
- **Recall (Fraudes) :** ~92%
- **F1-Score :** ~0.93

### Features les plus importantes

1. `amount` - Montant de la transaction
2. `oldbalanceOrg` - Solde d'origine
3. `newbalanceOrig` - Nouveau solde d'origine
4. `balance_change_orig` - Changement de solde
5. `amount_to_oldbalance_ratio` - Ratio montant/solde

---

## 🔧 Commandes utiles

### Kafka

```bash
# Démarrer Kafka
docker-compose up -d

# Arrêter Kafka
docker-compose down

# Voir les logs
docker-compose logs -f kafka

# Accéder à Kafka UI
# Ouvrir http://localhost:8080 dans le navigateur
```

### Base de données

```bash
# Accéder à SQLite
sqlite3 fraud_detection.db

# Compter les transactions
SELECT COUNT(*) FROM transactions;

# Voir les fraudes
SELECT * FROM transactions WHERE isFraud = 1 LIMIT 10;
```

---

## 🐛 Dépannage

### Problème : Kafka ne démarre pas

```bash
# Nettoyer les volumes Docker
docker-compose down -v
docker-compose up -d
```

### Problème : Module non trouvé

```bash
# Réinstaller les dépendances
pip install -r requirements.txt --force-reinstall
```

### Problème : Base de données verrouillée

```bash
# Fermer tous les processus utilisant la DB
# Puis relancer
```

---

## 📚 Technologies utilisées

- **Python 3.8+**
- **scikit-learn** - Machine Learning
- **imbalanced-learn** - Gestion du déséquilibre des classes
- **Apache Kafka** - Streaming de données
- **SQLite** - Base de données
- **Streamlit** - Dashboard interactif
- **Plotly** - Visualisations
- **Docker** - Containerisation

---

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une pull request.

---

## 📝 Licence

Ce projet est sous licence MIT.

---

## 👨‍💻 Auteur

Créé avec ❤️ pour la détection de fraudes financières

---

## 📞 Support

Pour toute question ou problème, n'hésitez pas à ouvrir une issue sur GitHub.