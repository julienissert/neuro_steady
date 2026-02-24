# 🔬 NeuroSteady Protocol v3.10

Système intégré d'acquisition de données physiologiques (**BITalino**) et d'évaluation cognitive (**N-Back**) sous stimulation par contenu digital. Ce protocole permet d'étudier l'impact du scrolling social sur les fonctions exécutives et le stress.

## 🚀 Lancement Rapide (Le Hub)

Le script `ns_hub.py` est l'orchestrateur central. Il gère automatiquement l'enchaînement des phases (PRE-test, Instagram, POST-test) et l'analyse des données.

### 1\. Protocole Standard (Simulation)

Idéal pour tester le code sans matériel. Lance les 3 phases et génère les graphiques de session à la fin :

````Bash

python ns\_hub.py --analyze
````

### 2\. Protocole Réel (BITalino)

Utilise cette commande pour une passation scientifique avec le capteur et un ID sujet spécifique :

```Bash  

python ns\_hub.py --id theo --mode real --analyze
```

### 3\. Analyse Globale de Recherche

Génère l'intégralité des rapports de la base MongoDB sans lancer de test (moyennes de groupe, historiques par utilisateur, et rapports par session) :

```Bash

python ns\_hub.py --report-all
```
---
## 📊 Structure des Résultats (`analysis/plots/`)

Les graphiques sont automatiquement triés dans l'arborescence suivante pour faciliter l'exportation vers tes publications :

-   `**sessions/**` : Analyse individuelle de chaque test (Précision PRE vs POST + Stress live).
-   `**users/**` : Évolution longitudinale de chaque sujet (Suivi des performances sur plusieurs jours).
-   `**global/**` : Analyse de cohorte (Statistiques globales de l'étude sur tous les participants).

## ⚙️ Configuration & Arguments

## **ArgumentFonction**
- `--id` : Définit l'identifiant du sujet (saute le prompt interactif).
- `--mode`Bascule entre `real` (BITalino) et `mock` (simulation).
- `--mac`Définit l'adresse Bluetooth du BITalino (défaut : `/dev/cu.BITalino-46-BB`).
- `--analyze`Déclenche le traçage des graphiques immédiatement après le test.
- `--report-all`Lance le moteur de rendu global sur l'ensemble de la base de données.🛠️ Installation & Tests

### Installation des dépendances

```Bash 

\# Via le script d'installation (recommandé)
sh install.sh

# Manuellement
pip install -r requirements.txt
playwright install chromium
```
--- 

### Identifiants Instagram (Compte Test)

-   **Mail** : `julien.issert.etu@univ-lemans.fr`
-   **Password** : `Frigidly3-Padded9-Daunting6-Prissy3-Lushness7`
# neuro-steady

## Connecting the card

1. Link the card ...BB-46 to the bluetoooth
2. Connect the sensors to the card 
    - PPG : canal 1
    - EDA : canal 2
    - PZT : canal 3

## Lauching the app

```bash
cd app
```

- test mocking sensors data
```bash
python app/main.py --mode mock
```

- test mockwith real sensors data
```bash
python app/main.py --mode mac
```

test instagram credentials
mail : 
```bash
julien.issert.etu@univ-lemans.fr
```
pwd : 
```bash
Frigidly3-Padded9-Daunting6-Prissy3-Lushness7
```

