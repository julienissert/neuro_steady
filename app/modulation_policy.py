#modulation_poliy.py
import numpy as np
import time

class PhysiologicalPolicy:
    def __init__(self, config):
        self.condition = config.get('condition', 'test') 
        
        # Gestion du temps et des états
        self.session_start_time = time.time()
        self.state = "CALIBRATION" # États : CALIBRATION, MONITORING, RECOVERY
        self.calibration_duration = 120.0 # 2 minutes (Mark, 2008 - Inertie)
        self.recovery_start_time = 0
        
        # Buffers pour calculer la baseline
        self.calibration_data = {'eda': [], 'ppg': [], 'pzt': []}
        self.baseline = {'eda': 0.0, 'ppg': 0.0, 'pzt': 0.0, 'hrv_variance': 0.0}
        
        # Variables de scroll
        self.total_scroll_count = 0
        self.scroll_timestamps = []
        
        # Suivi EDA pour la récupération (Braithwaite, 2013)
        self.last_eda_peak_time = 0

    def register_scroll(self):
        self.total_scroll_count += 1
        self.scroll_timestamps.append(time.time())

    def get_instant_rpm(self, current_time, window_seconds=60.0):
        self.scroll_timestamps = [t for t in self.scroll_timestamps if current_time - t <= window_seconds]
        return float(len(self.scroll_timestamps))

    def evaluate_state(self, bio_data_chunk):
        current_time = time.time()
        
        # Extractions sécurisées des moyennes du chunk
        mean_eda = float(np.mean(bio_data_chunk['eda'])) if len(bio_data_chunk.get('eda', [])) > 0 else 0.0
        mean_ppg = float(np.mean(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        mean_pzt = float(np.mean(bio_data_chunk['pzt'])) if len(bio_data_chunk.get('pzt', [])) > 0 else 0.0
        
        # Proxy simple pour la VRC (Variance du signal PPG)
        current_hrv_proxy = float(np.var(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        
        current_rpm = self.get_instant_rpm(current_time)
        metrics = {"state": self.state, "mean_eda": mean_eda, "mean_ppg": mean_ppg, "mean_pzt": mean_pzt, "current_rpm": current_rpm}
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
                self.calibration_data['pzt'].append(mean_pzt)
                return "show_calibration_ui", metrics
            else:
                # Fin de calibration : calcul des baselines
                self.baseline['eda'] = float(np.mean(self.calibration_data['eda']))
                self.baseline['ppg'] = float(np.mean(self.calibration_data['ppg']))
                self.baseline['pzt'] = float(np.mean(self.calibration_data['pzt']))
                self.baseline['hrv_variance'] = float(np.var(self.calibration_data['ppg']))
                self.state = "MONITORING"
                return "hide_calibration_ui", metrics

        # ==========================================
        # ETAT 2 : MONITORING (Surveillance active)
        # ==========================================
        elif self.state == "MONITORING":
            # Définition des seuils dynamiques (Baseline + x)
            stress_ppg = self.baseline['ppg'] * 1.20 # Kim et al. (+20%)
            stress_pzt = 18.0 # Ley (Dyspnée de l'écran)
            hrv_drop = self.baseline['hrv_variance'] * 0.50 # Chute de 50% de la variance (Thayer)
            
            # Simple détection de pic EDA (à affiner avec scipy.signal dans un vrai pipeline)
            if mean_eda > self.baseline['eda'] * 1.5:
                self.last_eda_peak_time = current_time

            # Logique de déclenchement du blocage
            is_stressed = (mean_ppg > stress_ppg) or (mean_pzt > stress_pzt) or (current_hrv_proxy < hrv_drop)
            is_mindless_scrolling = current_rpm > 10 # Seuil arbitraire de scroll frénétique
            
            if is_stressed or is_mindless_scrolling:
                self.state = "RECOVERY"
                self.recovery_start_time = current_time
                action = "hard_block_start"

        # ==========================================
        # ETAT 3 : RECOVERY (Verrouillage physiologique)
        # ==========================================
        elif self.state == "RECOVERY":
            # Conditions de déblocage (Baseline + 10%)
            recovery_ppg = self.baseline['ppg'] * 1.10
            resp_ok = 6.0 <= mean_pzt <= 12.0 # Stimulation nerf vague
            hrv_ok = current_hrv_proxy > (self.baseline['hrv_variance'] * 0.85)
            eda_calm = (current_time - self.last_eda_peak_time) > 90.0 # 90s sans pic (Braithwaite)
            
            # Inertie cognitive (Mark, 2008) : On force au minimum X secondes de pause
            minimum_pause_elapsed = (current_time - self.recovery_start_time) > 60.0 

            if minimum_pause_elapsed and mean_ppg < recovery_ppg and resp_ok and hrv_ok and eda_calm:
                self.state = "MONITORING"
                action = "hard_block_end"
            else:
                action = "hard_block_update" # Maintient l'écran bloqué

        return action, metrics