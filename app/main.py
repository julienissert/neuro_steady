import time
import argparse
from queue import Queue
import threading
from realtime_plotter import RealTimePlotter

from shared.database import MongoDBHandler 
from bitalino_sensor import BitalinoMock, BitalinoReal 
from modulation_policy import PhysiologicalPolicy
from browser_controller import BrowserController

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', type=str, choices=['real', 'mock'], default='mock')
    parser.add_argument('--mac', type=str, default='/dev/tty.BITalino-46-BB')
    parser.add_argument('--id', type=str, default=None)
    parser.add_argument('--session', type=str, default=None)
    args = parser.parse_args()

    print("\n" + "="*50)
    print("🔬 NEURO-STEADY : PARAMÉTRAGE DU TEST")
    print("="*50)

    if args.id:
        run_name = args.id
        print(f"Sujet détecté : {run_name}")
    else:
        run_name = input("Entrez l'identifiant du sujet (ex: 'Sujet_01') : ")

    print("\nChoisissez la condition expérimentale :")
    print("1. Contrôle (Suivi des valeurs)")
    print("2. Test (Modulation via actions)")
    choix_cond = input("Votre choix (1 ou 2) : ")
    condition = 'control' if choix_cond == '1' else 'test'

    experiment_config = {
        'condition': condition,
        'eda_threshold': 15.0, 
        'ppg_threshold': 600.0,
        'rpm_threshold': 4.0,
        'cooldown_seconds': 10
    }

    if args.session:
        session_id = args.session
    else:
        session_id = f"{run_name}_{condition}_{int(time.time())}"
        
    print(f"\n=== DÉMARRAGE SESSION : {session_id} ===")

    db = MongoDBHandler()
    data_queue = Queue()
    plotter = RealTimePlotter(data_queue)

    db.log_session_start(session_id, run_name, experiment_config, args.mode)

    sensor = BitalinoReal(mac_address=args.mac) if args.mode == 'real' else BitalinoMock()
    browser = BrowserController()
    policy = PhysiologicalPolicy(experiment_config)

    def experiment_loop():
        try:
            sensor.connect()
            sensor.start()
            browser.open_instagram()

            print(f"\n[Acquisition] Expérience en cours... (Condition: {condition.upper()})")

            while True:
                if browser.has_user_scrolled():
                    policy.register_scroll()

                data_chunk = sensor.read()

                if data_chunk:
                    data_queue.put(data_chunk)

                    db.log_biometrics(session_id, data_chunk)
                    action, metrics = policy.evaluate_state(data_chunk)
                    db.log_metrics(session_id, metrics)

                    # --- CORRECTION ICI : On utilise avg_scroll_rpm et mean_pzt ---
                    print(f"[{time.strftime('%H:%M:%S')}] "
                          f"[{metrics['state']}] " 
                          f"Scrolls: {metrics['total_scrolls']} | "
                          f"Vit. Scroll: {metrics['avg_scroll_rpm']:.1f} RPM | "
                          f"EDA: {metrics['mean_eda']:.1f} | "
                          f"PZT: {metrics['mean_pzt']:.1f} | "
                          f"Action: {action or 'Aucune'}")

                    if action:
                        db.log_event(session_id, "modulation_applied", {
                            "type": action,
                            "eda_at_trigger": metrics['mean_eda'],
                            "rpm_at_trigger": metrics['avg_scroll_rpm'] # <-- CORRECTION ICI AUSSI
                        })
                        browser.apply_modulation(action)

                # PLUS DE TIME.SLEEP ICI ! On boucle à la vitesse d'envoi du BITalino

        except Exception as e:
            print("Erreur thread expérience :", e)

    experiment_thread = threading.Thread(target=experiment_loop, daemon=True)
    experiment_thread.start()

    try:
        plotter.start()
    except KeyboardInterrupt:
        print("\n[Expérience] Fin demandée.")
    finally:
        sensor.stop()
        browser.close()
        db.log_event(session_id, "session_end", {
            "total_scrolls": policy.total_scroll_count
        })
        print("=== DONNÉES SAUVEGARDÉES AVEC SUCCÈS ===")

if __name__ == "__main__":
    main()