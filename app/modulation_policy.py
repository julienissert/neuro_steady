import numpy as np
import time

class PhysiologicalPolicy:
    def __init__(self, config):
        """
        Initialise la politique expérimentale.
        """
        self.eda_threshold = config.get('eda_threshold', 15.0)
        self.ppg_threshold = config.get('ppg_threshold', 600.0)
        self.rpm_threshold = config.get('rpm_threshold', 4.0)
        self.cooldown = config.get('cooldown_seconds', 10)
        
        # NOUVEAU : Définit si on est en groupe contrôle ou test
        self.condition = config.get('condition', 'test') 
        
        self.last_trigger_time = 0
        self.session_start_time = time.time()
        
        # NOUVEAU : Séparation du total et de la fenêtre glissante
        self.total_scroll_count = 0
        self.scroll_timestamps = [] # Historique pour la fenêtre glissante

    def register_scroll(self):
        """Incrémente le total et ajoute un horodatage pour calculer le RPM instantané."""
        self.total_scroll_count += 1
        self.scroll_timestamps.append(time.time())

    def get_instant_rpm(self, current_time, window_seconds=60.0):
        """
        MÉTHODE SCIENTIFIQUE : Calcule le RPM sur une fenêtre glissante (ex: la dernière minute).
        Cela permet de détecter les "pics" de frénésie qui seraient dilués dans une moyenne globale.
        """
        # Nettoie les scrolls qui sont plus vieux que la fenêtre (plus vieux que 60 secondes)
        self.scroll_timestamps = [t for t in self.scroll_timestamps if current_time - t <= window_seconds]
        
        # Le RPM instantané est simplement le nombre de scrolls restants dans cette fenêtre
        return float(len(self.scroll_timestamps))

    def evaluate_state(self, bio_data_chunk):
        """
        Analyse les données, retourne l'action (si applicable) et les métriques pour la DB.
        """
        current_time = time.time()
        
        mean_eda = float(np.mean(bio_data_chunk['eda']))
        mean_ppg = float(np.mean(bio_data_chunk['ppg']))
        current_rpm = self.get_instant_rpm(current_time)

        # Les métriques sont TOUJOURS générées, même pour le groupe de contrôle
        metrics = {
            "mean_eda": mean_eda,
            "mean_ppg": mean_ppg,
            "current_rpm": current_rpm,
            "total_scrolls": self.total_scroll_count
        }

        action = None
        
        # Si c'est le groupe de contrôle, on s'arrête là : on observe, on ne module pas.
        if self.condition == 'control':
            return action, metrics

        # --- LOGIQUE DU GROUPE TEST (Modulations activées) ---
        if current_time - self.last_trigger_time >= self.cooldown:
            if mean_eda > self.eda_threshold and current_rpm > self.rpm_threshold:
                self.last_trigger_time = current_time
                action = "double_scroll_required" 
                
            elif mean_ppg > self.ppg_threshold:
                self.last_trigger_time = current_time
                action = "overlay_pause_2s"

        return action, metrics