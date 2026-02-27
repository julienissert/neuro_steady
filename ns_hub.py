#ns_hub.py
import subprocess
import sys
import os
import time
import argparse
from shared.database import MongoDBHandler
from analysis.research_analyzer import ResearchAnalyzer

def main():
    parser = argparse.ArgumentParser(description="NeuroSteady Hub : Protocole et Analyse")
    parser.add_argument('--id', type=str, help="ID du sujet (saute le prompt si présent)")
    parser.add_argument('--mode', type=str, choices=['real', 'mock'], default='mock', 
                        help="Mode d'acquisition : 'real' pour le BITalino, 'mock' pour simulation")
    parser.add_argument('--mac', type=str, default='/dev/cu.BITalino-46-BB', 
                        help="Adresse MAC du BITalino (uniquement en mode 'real')")
    parser.add_argument('--analyze', action='store_true', help="Générer les rapports de la session après le test")
    parser.add_argument('--report-all', action='store_true', help="Générer l'intégralité des graphiques de la DB")
    
    args = parser.parse_args()

    # Initialisation des outils
    db = MongoDBHandler()
    
    # --- NOUVEAU : VÉRIFICATION CRITIQUE DE LA BASE DE DONNÉES ---
    if db.db is None:
        print("\n[ERREUR FATALE] Impossible de se connecter à MongoDB.")
        print("Veuillez vérifier que le service MongoDB est lancé (ex: 'brew services start mongodb-community' ou 'mongod').")
        print("Le protocole a été annulé pour éviter la perte de données.")
        sys.exit(1) # Arrêt du script avec un code d'erreur
        
    analyzer = ResearchAnalyzer(db)

    # --- MODE 1 : GÉNÉRATION DE RAPPORT SEULE ---
    if args.report_all:
        print("🚀 Lancement du traitement global de la base de données...")
        return analyzer.run_full_report()

    # --- MODE 2 : PROTOCOLE DE RECHERCHE COMPLET ---
    print("="*60)
    print(f"      NEUROSTEADY SYSTEM : PROTOCOLE COMPLET ({args.mode.upper()})")
    print("="*60)
    
    # Collecte de l'identifiant
    subject_id = args.id if args.id else input("\n[ID] Entrez l'identifiant du sujet (ex: 'theo') : ")
    
    # Génération d'un session_id unique pour lier toutes les collections
    session_id = f"{subject_id}_{int(time.time())}"
    
    # Configuration de l'environnement pour les imports du dossier 'shared'
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.abspath(".")

    # PHASE 1 : N-Back PRE-TEST
    print(f"\n[PHASE 1] Lancement du N-Back PRE-TEST...")
    subprocess.run([sys.executable, "test/ns_main.py", subject_id, session_id, "PRE"], env=env)
    
    # PHASE 2 : Session Instagram avec passage dynamique du mode
    print(f"\n[PHASE 2] Lancement de la session Instagram (Mode: {args.mode.upper()})...")
    try:
        subprocess.run([
            sys.executable, "main.py", 
            "--mode", args.mode, 
            "--mac", args.mac,
            "--id", subject_id, 
            "--session", session_id
        ], cwd="app", env=env)
    except KeyboardInterrupt: 
        print("\n[Interruption] Session Instagram arrêtée par l'utilisateur.")
    
    # PHASE 3 : N-Back POST-TEST
    print(f"\n[PHASE 3] Retour au N-Back POST-TEST...")
    subprocess.run([sys.executable, "test/ns_main.py", subject_id, session_id, "POST"], env=env)

    # --- ANALYSE AUTOMATIQUE ---
    if args.analyze:
        print("\n[Analyse] Création des graphiques immédiats (Niveau Session et Sujet)...")
        analyzer.plot_session(session_id)
        analyzer.plot_user(subject_id)

    print("\n" + "="*60)
    print("EXPÉRIENCE TERMINÉE ET DONNÉES SÉCURISÉES.")
    print("="*60)

if __name__ == "__main__":
    main()