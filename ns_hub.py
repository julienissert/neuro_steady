import subprocess
import sys
import os
import time

def main():
    print("="*60)
    print("      NEUROSTEADY SYSTEM : PROTOCOLE COMPLET (v3.10)")
    print("="*60)
    
    # 1. Collecte de l'ID
    subject_id = input("\n[ID] Entrez l'identifiant du sujet (ex: 'theo') : ")
    
    # Création d'un ID de session unique
    session_id = f"{subject_id}_{int(time.time())}"
    
    # --- LA CORRECTION MAGIQUE POUR L'ERREUR "SHARED" ---
    # On force Python à connaître le dossier racine pour tous les sous-scripts
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.abspath(".")
    # ----------------------------------------------------
    
    # 2. PHASE 1 : PRE-TEST (On envoie l'ID, la Session ET le mot "PRE")
    print(f"\n[PHASE 1] Lancement du N-Back PRE-TEST...")
    subprocess.run([sys.executable, "test/ns_main.py", subject_id, session_id, "PRE"], cwd=".", env=env)
    
    # 3. PHASE 2 : SCROLLING INSTAGRAM
    print(f"\n[PHASE 2] Lancement de la session Instagram...")
    print(">>> Appuyez sur Ctrl+C dans ce terminal pour arrêter le scrolling.")
    try:
        subprocess.run([sys.executable, "main.py", "--mode", "mock", "--id", subject_id, "--session", session_id], cwd="app", env=env)
    except KeyboardInterrupt:
        pass 
    
    # 4. PHASE 3 : POST-TEST (On envoie l'ID, la Session ET le mot "POST")
    print(f"\n[PHASE 3] Retour au N-Back POST-TEST...")
    subprocess.run([sys.executable, "test/ns_main.py", subject_id, session_id, "POST"], cwd=".", env=env)
    
    print("\n" + "="*60)
    print("EXPÉRIENCE TERMINÉE.")
    print("="*60)

if __name__ == "__main__":
    main()