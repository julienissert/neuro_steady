import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..'))
if project_root not in sys.path:
    sys.path.append(project_root)

import time
import argparse

from shared.database import MongoDBHandler 
from bitalino_sensor import BitalinoMock, BitalinoReal 
from modulation_policy import PhysiologicalPolicy
from browser_controller import BrowserController

def main():
    parser = argparse.ArgumentParser()
    # Le mode mock ne concerne plus QUE le Bitalino
    parser.add_argument('--mode', type=str, choices=['real', 'mock'], default='mock')
    parser.add_argument('--mac', type=str, default='/dev/cu.BITalino-46-BB')
    # --- NOUVEAUX ARGUMENTS ---
    parser.add_argument('--id', type=str, default=None)
    parser.add_argument('--session', type=str, default=None)
    args = parser.parse_args()

    print("\n" + "="*50)
    print("🔬 NEURO-STEADY : PARAMÉTRAGE DU TEST")
    print("="*50)
    
    # --- AUTOMATISATION DE L'ID ---
    if args.id:
        run_name = args.id
        print(f"Sujet détecté : {run_name}")
    else:
        run_name = input("Entrez l'identifiant du sujet (ex: 'Sujet_01') : ")
    
    print("\nChoisissez la condition expérimentale :")
    print("1. Contrôle (Mesure physiologique uniquement)")
    print("2. Test (Frictions comportementales activées)")
    choix_cond = input("Votre choix (1 ou 2) : ")
    condition = 'control' if choix_cond == '1' else 'test'

    experiment_config = {
        'condition': condition,
        'eda_threshold': 15.0,
        'ppg_threshold': 600.0,
        'rpm_threshold': 4.0, 
        'cooldown_seconds': 10
    }

    # --- AUTOMATISATION DE LA SESSION ---
    if args.session:
        session_id = args.session
    else:
        session_id = f"{run_name}_{condition}_{int(time.time())}"
        
    print(f"\n=== DÉMARRAGE SESSION : {session_id} ===")

    db = MongoDBHandler()
    db.log_session_start(session_id, run_name, experiment_config, args.mode)
    
    # --- DÉCOUPLAGE DES SYSTÈMES ---
    # 1. Le capteur est mocké ou réel selon l'argument
    sensor = BitalinoReal(mac_address=args.mac) if args.mode == 'real' else BitalinoMock()
    
    # 2. Le navigateur est TOUJOURS RÉEL
    browser = BrowserController() 
    
    policy = PhysiologicalPolicy(experiment_config) 

    try:
        sensor.connect()
        sensor.start()
        
        # On ouvre VRAIMENT Chrome sur Instagram
        browser.open_instagram() 
        
        print(f"\n[Acquisition] Expérience en cours... (Condition: {condition.upper()})")
        print("Appuyez sur Ctrl+C pour arrêter proprement.\n")
        
        while True:
            # --- CAPTURE DU VRAI COMPORTEMENT ---
            # Demandez au navigateur si un vrai scroll vient de se produire.
            if browser.has_user_scrolled(): 
                print("\n👉 [COMPORTEMENT] L'utilisateur vient de scroller !")
                policy.register_scroll()

            # --- LECTURE PHYSIOLOGIQUE (Mock ou Réel) ---
            data_chunk = sensor.read()
            
            if data_chunk:
                db.log_biometrics(session_id, data_chunk)
                
                # Évaluation
                action, metrics = policy.evaluate_state(data_chunk)
                db.log_metrics(session_id, metrics)
                
                print(f"[{time.strftime('%H:%M:%S')}] Scrolls: {metrics['total_scrolls']} | RPM: {metrics['current_rpm']:.1f} | EDA: {metrics['mean_eda']:.1f} | Action: {action or 'Aucune'}")

                # --- DÉCLENCHEMENT DE LA MODULATION SUR LA VRAIE PAGE ---
                if action:
                    db.log_event(session_id, "modulation_applied", {
                        "type": action,
                        "eda_at_trigger": metrics['mean_eda'],
                        "rpm_at_trigger": metrics['current_rpm']
                    })
                    browser.apply_modulation(action) # On applique l'action sur Chrome !

            time.sleep(0.5) 

    except KeyboardInterrupt:
        print("\n[Expérience] Fin de session demandée par le chercheur.")
    finally:
        sensor.stop()
        browser.close() # On ferme proprement Chrome à la fin
        db.log_event(session_id, "session_end", {"total_scrolls": policy.total_scroll_count})
        print("=== DONNÉES SAUVEGARDÉES AVEC SUCCÈS ===")

if __name__ == "__main__":
    main()