import numpy as np
import time
import numpy as np
from biosppy.signals import resp, bvp,eda
# On ignore l'EDA pour l'instant comme tu as dit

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
        self.max_pzt_buffer_size = 1500 

        self.sampling_rate = 100  # BioSPPy a absolument besoin de la fréquence d'échantillonnage
        
        # Buffers pour BioSPPy (on garde par exemple 10-15 secondes de signal)
        self.raw_buffer = {'pzt': [], 'ppg': [], 'eda': []}
        self.buffer_duration = 15 # secondes
        self.max_buffer_size = self.sampling_rate * self.buffer_duration

    def register_scroll(self):
        self.total_scroll_count += 1
        self.scroll_timestamps.append(time.time())

    def get_instant_scroll_rpm(self, current_time, window_seconds=60.0):
        self.scroll_timestamps = [t for t in self.scroll_timestamps if current_time - t <= window_seconds]
        return float(len(self.scroll_timestamps))

    def evaluate_state(self, bio_data_chunk):
        current_time = time.time()
        
        
        # 1. Mise à jour des buffers
        for key in ['pzt', 'ppg', 'eda']:
            if key in bio_data_chunk:
                self.raw_buffer[key].extend(bio_data_chunk[key])
                # Ajustement automatique à la fréquence (ex: 1500 points pour 15s à 100Hz)
                if len(self.raw_buffer[key]) > self.max_buffer_size:
                    self.raw_buffer[key] = self.raw_buffer[key][-self.max_buffer_size:]

        current_resp_rate = 0.0
        current_heart_rate = 0.0
        current_eda_clean = 0.0

        # On lance le calcul dès qu'on a 10 secondes de données
        if len(self.raw_buffer['pzt']) >= (self.sampling_rate * 10):
            try:
                # --- RESPIRATION ---
                
                # On s'assure que le signal est bien un array numpy
                r_out = resp.resp(signal=np.array(self.raw_buffer['pzt']), 
                    sampling_rate=self.sampling_rate, show=False)
                
                if len(r_out['resp_rate']) > 0:
                    # On multiplie par 60 pour convertir Hz -> RPM
                    current_resp_rate = float(r_out['resp_rate'][-1]) * 60.0

                # --- CARDIAQUE ---
                b_out = bvp.bvp(signal=np.array(self.raw_buffer['ppg']), 
                                sampling_rate=self.sampling_rate, show=False)
                if len(b_out['heart_rate']) > 0:
                    current_heart_rate = float(b_out['heart_rate'][-1])
                
                # --- EDA (Seulement si importé) ---
                try:
                    e_out = eda.eda(signal=np.array(self.raw_buffer['eda']), 
                                    sampling_rate=self.sampling_rate, show=False)
                    current_eda_clean = float(np.mean(e_out['filtered']))
                except:
                    current_eda_clean = 0.0

            except Exception as e:
                # Si tu vois ce message, c'est que le signal est trop haché
                print(f"BioSPPy Processing Error: {e}")

       
        # 3. Calcul du scroll
        elapsed_minutes = (current_time - self.session_start_time) / 60.0
        if elapsed_minutes <= 0: elapsed_minutes = 0.0001
        avg_scroll_rpm = self.total_scroll_count / elapsed_minutes

        # 4. Préparation des métriques pour le retour
        metrics = {
            "state": self.state,
            "resp_rate": current_resp_rate,     # Respirations par minute
            "heart_rate": current_heart_rate,   # Battements par minute
            "eda_clean": current_eda_clean,     # Signal EDA filtré
            "avg_scroll_rpm": avg_scroll_rpm,
            "total_scrolls": self.total_scroll_count
        }

        action = None

        # ==========================================
        # ETAT 1 : CALIBRATION
        # ==========================================
        if self.state == "CALIBRATION":
            if current_time - self.session_start_time < self.calibration_duration:
                # On stocke les fréquences calculées pour faire la moyenne à la fin
                if current_resp_rate > 0:
                    self.calibration_data['pzt_cpm'].append(current_resp_rate)
                if current_heart_rate > 0:
                    self.calibration_data['ppg'].append(current_heart_rate)
                self.calibration_data['eda'].append(current_eda_clean)
                
                return "show_calibration_ui", metrics
            else:
                # Calcul des baselines physiologiques réelles
                self.baseline['eda'] = float(np.mean(self.calibration_data['eda']))
                self.baseline['heart_rate'] = float(np.mean(self.calibration_data['ppg']))
                self.baseline['resp_rate'] = float(np.mean(self.calibration_data['pzt_cpm']))
                self.state = "MONITORING"
                return "hide_calibration_ui", metrics

        # ==========================================
        # ETAT 2 : MONITORING
        # ==========================================
        elif self.state == "MONITORING":
            # Ex: Stress si Rythme Cardiaque augmente de 20% OU Respiration > 25 RPM
            is_stressed_heart = current_heart_rate > (self.baseline['heart_rate'] * 1.20)
            is_stressed_resp = current_resp_rate > 25  # Seuil typique de tachypnée
            is_mindless_scrolling = avg_scroll_rpm > 10 
            
            if is_stressed_heart or is_stressed_resp or is_mindless_scrolling:
                self.state = "RECOVERY"
                self.recovery_start_time = current_time
                action = "hard_block_start"

        # ==========================================
        # ETAT 3 : RECOVERY
        # ==========================================
        elif self.state == "RECOVERY":
            # On attend que le rythme cardiaque redescende près de la baseline
            heart_ok = current_heart_rate < (self.baseline['heart_rate'] * 1.10)
            resp_ok = current_resp_rate < (self.baseline['resp_rate'] * 1.15)
            minimum_pause_elapsed = (current_time - self.recovery_start_time) > 60.0 

            if minimum_pause_elapsed and heart_ok and resp_ok:
                self.state = "MONITORING"
                action = "hard_block_end"
            else:
                action = "hard_block_update"

        return action, metrics