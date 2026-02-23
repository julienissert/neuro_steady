#modulation_poliy.py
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
        
        self.condition = config.get('condition', 'test') 
        
        self.last_trigger_time = 0
        self.session_start_time = time.time()
        
        self.total_scroll_count = 0
        self.scroll_timestamps = []

    def register_scroll(self):
        """Incrémente le total et ajoute un horodatage pour calculer le RPM instantané."""
        self.total_scroll_count += 1
        self.scroll_timestamps.append(time.time())

    def get_instant_rpm(self, current_time, window_seconds=60.0):
        """Calcule le RPM sur une fenêtre glissante."""
        self.scroll_timestamps = [t for t in self.scroll_timestamps if current_time - t <= window_seconds]
        return float(len(self.scroll_timestamps))

    def evaluate_state(self, bio_data_chunk):
        """
        Analyse les données, retourne l'action (si applicable) et les métriques pour la DB.
        """
        current_time = time.time()
        
        # --- FIABILISATION DES SIGNAUX ---
        # On s'assure que le tableau n'est pas vide pour éviter les crashs (ex: perte Bluetooth)
        mean_eda = float(np.mean(bio_data_chunk['eda'])) if len(bio_data_chunk.get('eda', [])) > 0 else 0.0
        mean_ppg = float(np.mean(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        mean_pzt = float(np.mean(bio_data_chunk['pzt'])) if len(bio_data_chunk.get('pzt', [])) > 0 else 0.0
        
        current_rpm = self.get_instant_rpm(current_time)

        # Les métriques complètes sont préparées pour MongoDB
        metrics = {
            "mean_eda": mean_eda,
            "mean_ppg": mean_ppg,
            "mean_pzt": mean_pzt, # Ajout de la respiration
            "current_rpm": current_rpm,
            "total_scrolls": self.total_scroll_count
        }

        action = None
        
        if self.condition == 'control':
            return action, metrics

        # --- ARBRE DE DÉCISION DU GROUPE TEST ---
        if current_time - self.last_trigger_time >= self.cooldown:
            # 1. Priorité au Mindless Scrolling (Friction comportementale)
            if mean_eda > self.eda_threshold and current_rpm > self.rpm_threshold:
                self.last_trigger_time = current_time
                action = "double_scroll_required" 
                
            # 2. Ensuite, évaluation du stress cardiaque isolé
            elif mean_ppg > self.ppg_threshold:
                self.last_trigger_time = current_time
                action = "overlay_pause_2s"

        return action, metrics