import numpy as np
import time

class PhysiologicalPolicy:
    def __init__(self, config):
        self.condition = config.get('condition', 'test') 
        
        # Gestion du temps et des états
        self.session_start_time = time.time()
        self.state = "CALIBRATION" # États : CALIBRATION, MONITORING, RECOVERY
        self.calibration_duration = 120.0 # 2 minutes
        self.recovery_start_time = 0
        
        # Buffers pour calculer la baseline
        self.calibration_data = {'eda': [], 'ppg': [], 'pzt_cpm': []}
        self.baseline = {'eda': 0.0, 'ppg': 0.0, 'pzt_cpm': 0.0, 'hrv_variance': 0.0}
        
        # Variables de scroll
        self.total_scroll_count = 0
        self.scroll_timestamps = []
        
        # Suivi EDA (Conductance)
        self.last_eda_peak_time = 0

        # --- NOUVEAU : Buffer glissant pour calculer la fréquence respiratoire ---
        # On garde les 15 dernières secondes en mémoire (15 sec * 1000 échantillons/sec = 15000)
        self.pzt_buffer = []
        self.max_pzt_buffer_size = 15000 

    def register_scroll(self):
        self.total_scroll_count += 1
        self.scroll_timestamps.append(time.time())

    def get_instant_scroll_rpm(self, current_time, window_seconds=60.0):
        self.scroll_timestamps = [t for t in self.scroll_timestamps if current_time - t <= window_seconds]
        return float(len(self.scroll_timestamps))

    def evaluate_state(self, bio_data_chunk):
        current_time = time.time()
        
        # Calcul du temps écoulé en minutes depuis le début de la session
        elapsed_minutes = (current_time - self.session_start_time) / 60.0
        if elapsed_minutes <= 0: elapsed_minutes = 0.0001 # Évite la division par zéro
        
        # 1. Calcul direct des moyennes brutes du chunk
        mean_eda = float(np.mean(bio_data_chunk['eda'])) if len(bio_data_chunk.get('eda', [])) > 0 else 0.0
        mean_ppg = float(np.mean(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        mean_pzt = float(np.mean(bio_data_chunk['pzt'])) if len(bio_data_chunk.get('pzt', [])) > 0 else 0.0
        
        # Proxy simple pour la VRC
        current_hrv_proxy = float(np.var(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        
        # 2. Calcul de la vitesse moyenne de scroll
        avg_scroll_rpm = self.total_scroll_count / elapsed_minutes
        
        # 3. Dictionnaire des métriques pour la base de données
        metrics = {
            "state": self.state,
            "mean_eda": mean_eda,
            "mean_ppg": mean_ppg,
            "mean_pzt": mean_pzt,                 # Moyenne de la respiration
            "avg_scroll_rpm": avg_scroll_rpm,     # Vitesse moyenne de scroll
            "total_scrolls": self.total_scroll_count # Nombre total garanti
        }
        
        action = None

        if self.condition == 'control':
            return action, metrics

        # ==========================================
        # ETAT 1 : CALIBRATION (2 premières minutes)
        # ==========================================
        if self.state == "CALIBRATION":
            if current_time - self.session_start_time < self.calibration_duration:
                self.calibration_data['eda'].append(mean_eda)
                self.calibration_data['ppg'].append(mean_ppg)
                self.calibration_data['pzt_cpm'].append(mean_pzt) # Utilise la moyenne brute
                return "show_calibration_ui", metrics
            else:
                self.baseline['eda'] = float(np.mean(self.calibration_data['eda']))
                self.baseline['ppg'] = float(np.mean(self.calibration_data['ppg']))
                self.baseline['pzt'] = float(np.mean(self.calibration_data['pzt_cpm']))
                self.baseline['hrv_variance'] = float(np.var(self.calibration_data['ppg']))
                self.state = "MONITORING"
                return "hide_calibration_ui", metrics

        # ==========================================
        # ETAT 2 : MONITORING (Surveillance active)
        # ==========================================
        elif self.state == "MONITORING":
            stress_ppg = self.baseline['ppg'] * 1.20 
            hrv_drop = self.baseline['hrv_variance'] * 0.50 
            
            if mean_eda > self.baseline['eda'] * 1.5:
                self.last_eda_peak_time = current_time

            is_stressed = (mean_ppg > stress_ppg) or (current_hrv_proxy < hrv_drop)
            is_mindless_scrolling = avg_scroll_rpm > 10 
            
            if is_stressed or is_mindless_scrolling:
                self.state = "RECOVERY"
                self.recovery_start_time = current_time
                action = "hard_block_start"

        # ==========================================
        # ETAT 3 : RECOVERY (Verrouillage physiologique)
        # ==========================================
        elif self.state == "RECOVERY":
            recovery_ppg = self.baseline['ppg'] * 1.10
            hrv_ok = current_hrv_proxy > (self.baseline['hrv_variance'] * 0.85)
            eda_calm = (current_time - self.last_eda_peak_time) > 90.0 
            
            minimum_pause_elapsed = (current_time - self.recovery_start_time) > 60.0 

            if minimum_pause_elapsed and mean_ppg < recovery_ppg and hrv_ok and eda_calm:
                self.state = "MONITORING"
                action = "hard_block_end"
            else:
                action = "hard_block_update"

        return action, metrics