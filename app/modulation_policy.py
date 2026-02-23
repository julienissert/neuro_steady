import numpy as np
import time

class PhysiologicalPolicy:
    def __init__(self, eda_threshold=15.0, ppg_threshold=600.0, cooldown_seconds=10):
        """
        Définit les seuils de déclenchement physiologiques.
        Dans une expérience réelle, ces seuils pourraient être calculés dynamiquement 
        lors d'une phase de calibration (baseline) au début de la session.
        """
        self.eda_threshold = eda_threshold
        self.ppg_threshold = ppg_threshold
        self.cooldown = cooldown_seconds
        self.last_trigger_time = 0

    def evaluate_state(self, bio_data_chunk):
        """
        Analyse les dernières données reçues et retourne une action si un seuil est franchi.
        """
        current_time = time.time()
        
        # 1. Vérification du Cooldown (période réfractaire)
        if current_time - self.last_trigger_time < self.cooldown:
            return None # Pas d'action, on laisse l'utilisateur tranquille

        # 2. Analyse des signaux (Ici on utilise la moyenne du bloc de données)
        # Note : bio_data_chunk contient {'ppg': [...], 'eda': [...], 'pzt': [...]}
        mean_eda = np.mean(bio_data_chunk['eda'])
        mean_ppg = np.mean(bio_data_chunk['ppg'])

        # 3. Arbre de décision / Politique de modulation
        # Ces règles sont totalement modifiables pour tes différents groupes de test
        
        if mean_eda > self.eda_threshold:
            # L'activité électrodermale est haute (Signe d'hyperstimulation/stress)
            self.last_trigger_time = current_time
            return "double_scroll_required" 
            
        elif mean_ppg > self.ppg_threshold:
            # La fréquence/intensité cardiaque est haute
            self.last_trigger_time = current_time
            return "overlay_pause_2s"
            
        # Plus tard, tu pourras rajouter une condition combinée pour déclencher le test cognitif N-Back
        # elif mean_eda > critical_threshold and time_elapsed > 5_minutes:
        #     return "trigger_n_back_test"

        return None # L'état physiologique est normal, aucune modulation