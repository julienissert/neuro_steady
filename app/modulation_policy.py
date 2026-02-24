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
        
        # 1. Extraction des moyennes basiques
        mean_eda = float(np.mean(bio_data_chunk['eda'])) if len(bio_data_chunk.get('eda', [])) > 0 else 0.0
        mean_ppg = float(np.mean(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        current_hrv_proxy = float(np.var(bio_data_chunk['ppg'])) if len(bio_data_chunk.get('ppg', [])) > 0 else 0.0
        
        # --- 2. CALCUL AVANCÉ DE LA FRÉQUENCE RESPIRATOIRE (Cycles Par Minute) ---
        current_resp_cpm = 0.0
        if len(bio_data_chunk.get('pzt', [])) > 0:
            self.pzt_buffer.extend(bio_data_chunk['pzt'])
            
            # Limiter la taille du buffer aux 15 dernières secondes
            if len(self.pzt_buffer) > self.max_pzt_buffer_size:
                self.pzt_buffer = self.pzt_buffer[-self.max_pzt_buffer_size:]
                
            # Calcul : Il faut au moins 3 secondes de données pour commencer à voir une onde
            if len(self.pzt_buffer) > 3000:
                pzt_array = np.array(self.pzt_buffer)
                # Centrer le signal sur 0
                pzt_centered = pzt_array - np.mean(pzt_array)
                # Compter les "passages par zéro" (détecte la phase d'inspiration)
                zero_crossings = np.where(np.diff(np.sign(pzt_centered)) > 0)[0]
                
                # Conversion en Cycles Par Minute (CPM)
                buffer_minutes = len(self.pzt_buffer) / 1000.0 / 60.0 # 1000 Hz
                current_resp_cpm = float(len(zero_crossings) / buffer_minutes) if buffer_minutes > 0 else 0.0

        # Scroll RPM (Reels Par Minute)
        current_scroll_rpm = self.get_instant_scroll_rpm(current_time)
        
        # Mise à jour des métriques pour la DB (remplacement de mean_pzt par resp_cpm)
        metrics = {
            "state": self.state,
            "mean_eda": mean_eda,
            "mean_ppg": mean_ppg,
            "resp_cpm": current_resp_cpm, 
            "current_scroll_rpm": current_scroll_rpm,
            "total_scrolls": self.total_scroll_count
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
                # On sauvegarde la fréquence respi calculée
                if current_resp_cpm > 0: 
                    self.calibration_data['pzt_cpm'].append(current_resp_cpm)
                    
                return "show_calibration_ui", metrics
            else:
                self.baseline['eda'] = float(np.mean(self.calibration_data['eda']))
                self.baseline['ppg'] = float(np.mean(self.calibration_data['ppg']))
                self.baseline['pzt_cpm'] = float(np.mean(self.calibration_data['pzt_cpm'])) if self.calibration_data['pzt_cpm'] else 15.0
                self.baseline['hrv_variance'] = float(np.var(self.calibration_data['ppg']))
                self.state = "MONITORING"
                return "hide_calibration_ui", metrics

        # ==========================================
        # ETAT 2 : MONITORING (Surveillance active)
        # ==========================================
        elif self.state == "MONITORING":
            stress_ppg = self.baseline['ppg'] * 1.20 
            stress_pzt_cpm = 18.0 # Ley (Dyspnée de l'écran, > 18 respirations par minute)
            hrv_drop = self.baseline['hrv_variance'] * 0.50 
            
            if mean_eda > self.baseline['eda'] * 1.5:
                self.last_eda_peak_time = current_time

            # Le stress respiratoire est atteint si on dépasse les 18 cycles/min
            is_stressed = (mean_ppg > stress_ppg) or (current_resp_cpm > stress_pzt_cpm) or (current_hrv_proxy < hrv_drop)
            is_mindless_scrolling = current_scroll_rpm > 10 
            
            if is_stressed or is_mindless_scrolling:
                self.state = "RECOVERY"
                self.recovery_start_time = current_time
                action = "hard_block_start"

        # ==========================================
        # ETAT 3 : RECOVERY (Verrouillage physiologique)
        # ==========================================
        elif self.state == "RECOVERY":
            recovery_ppg = self.baseline['ppg'] * 1.10
            # Condition stricte de déblocage : Respiration redescendue entre 6 et 12 cycles/min
            resp_ok = 6.0 <= current_resp_cpm <= 12.0 
            hrv_ok = current_hrv_proxy > (self.baseline['hrv_variance'] * 0.85)
            eda_calm = (current_time - self.last_eda_peak_time) > 90.0 
            
            minimum_pause_elapsed = (current_time - self.recovery_start_time) > 60.0 

            # Pour débloquer, TOUTES les constantes physiologiques doivent être revenues à la normale
            if minimum_pause_elapsed and mean_ppg < recovery_ppg and resp_ok and hrv_ok and eda_calm:
                self.state = "MONITORING"
                action = "hard_block_end"
            else:
                action = "hard_block_update"

        return action, metrics