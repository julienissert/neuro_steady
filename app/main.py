import time
import argparse
import sys
from database import MongoDBHandler
from bitalino_sensor import BitalinoMock, BitalinoReal
from browser_controller import BrowserController
from modulation_policy import PhysiologicalPolicy # <-- NOUVEAU

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', type=str, choices=['real', 'mock'], default='mock')
    parser.add_argument('--mac', type=str, default='/dev/cu.BITalino-46-BB')
    args = parser.parse_args()

    session_id = f"exp_{int(time.time())}"
    print(f"=== SESSION : {session_id} | MODE : {args.mode.upper()} ===")

    # Initialisation
    db = MongoDBHandler()
    db.log_event(session_id, "session_start", {"mode": args.mode})
    
    sensor = BitalinoReal(mac_address=args.mac) if args.mode == 'real' else BitalinoMock()
    browser = BrowserController()
    
    # --- CHARGEMENT DE LA POLITIQUE ---
    policy = PhysiologicalPolicy() 

    try:
        sensor.connect()
        sensor.start()
        browser.open_instagram()
        
        print("\n[Main Loop] Expérience en cours... (Ctrl+C pour arrêter)")
        
        while True:
            # 1. Lecture des capteurs
            data_chunk = sensor.read()
            
            if data_chunk:
                # 2. Sauvegarde brute
                db.log_biometrics(session_id, data_chunk)
                
                # 3. Évaluation par la politique
                action = policy.evaluate_state(data_chunk)
                
                # 4. Application de la décision
                if action:
                    browser.apply_modulation(action)
                    db.log_event(session_id, "modulation_applied", {"type": action})

            time.sleep(0.5) # Lecture récurrente (2 fois par seconde)

    except KeyboardInterrupt:
        print("\n[Main] Arrêt demandé.")
    finally:
        sensor.stop()
        browser.close()
        db.log_event(session_id, "session_end", {})
        print(f"=== FIN ===")

if __name__ == "__main__":
    main()