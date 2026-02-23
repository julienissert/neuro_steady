#bitalino_sensor.py
import time
import random
import bitalino
import math

class BitalinoMock:
    """Simule la carte Bitalino avec une évolution réaliste du stress dans le temps."""
    def __init__(self):
        self.is_connected = False
        self.start_time = None

    def connect(self):
        print("[Mock] Simulation de connexion Bitalino...")
        time.sleep(1)
        self.is_connected = True

    def start(self):
        print("[Mock] Démarrage de l'acquisition simulée. Phase de repos en cours...")
        self.start_time = time.time()

    def read(self):
        """Génère 100 valeurs avec une montée des biomarqueurs après 2 minutes."""
        if not self.start_time:
            return None
            
        elapsed_time = time.time() - self.start_time
        
        # --- MODÈLE D'ÉVOLUTION DU STRESS ---
        stress_onset_time = 20.0  # Le stress commence à monter après 120 sec (2 min)
        ramp_duration = 60.0       # La montée s'étale sur 60 sec
        
        # Astuce de dev : Pendant que tu codes, tu peux changer stress_onset_time à 10.0 
        # pour ne pas avoir à attendre 2 minutes à chaque test !

        # Calcul d'un multiplicateur de stress entre 0.0 (repos) et 1.0 (hyperstimulation)
        if elapsed_time < stress_onset_time:
            stress_factor = 0.0
        else:
            stress_factor = min(1.0, (elapsed_time - stress_onset_time) / ramp_duration)

        # --- DÉFINITION DES PLAGES DE VALEURS (Repos vs Stress) ---
        
        # 1. EDA (Conductance cutanée) : Montée très nette liée à la sudation/charge cognitive
        base_eda = 5.0
        stress_eda = 20.0
        current_eda_mean = base_eda + stress_factor * (stress_eda - base_eda)
        
        # 2. PPG (Rythme Cardiaque) : Augmentation de la fréquence et de l'amplitude
        base_ppg = 500.0
        stress_ppg = 650.0
        current_ppg_mean = base_ppg + stress_factor * (stress_ppg - base_ppg)
        # Fréquence cardiaque (1 Hz au repos -> 1.5 Hz sous stress)
        hr_freq = 1.0 + (stress_factor * 0.5)

        # 3. PZT (Respiration) : Le souffle devient plus court et rapide
        base_pzt = 520.0
        # Fréquence respiratoire (0.25 Hz = 15 cycles/min -> 0.4 Hz = 24 cycles/min)
        resp_freq = 0.25 + (stress_factor * 0.15)
        pzt_variance = 5 + (stress_factor * 15) # Le signal devient plus erratique sous stress

        # --- GÉNÉRATION DES 100 ÉCHANTILLONS ---
        ppg_data = []
        eda_data = []
        pzt_data = []

        # On génère 100 points représentant 100 millisecondes d'évolution
        for i in range(100):
            t = elapsed_time + (i * 0.001) # Temps exact pour la sinusoïde

            # Onde PPG (Cardiaque) + bruit naturel
            ppg_wave = math.sin(2 * math.pi * hr_freq * t) * 40
            ppg_data.append(current_ppg_mean + ppg_wave + random.uniform(-10, 10))

            # Onde EDA (Stress) + petits pics aléatoires (Phasic Skin Conductance Responses)
            eda_noise = random.uniform(-0.5, 0.5) 
            # Simule de gros pics soudains de stress quand le facteur de stress est haut
            if stress_factor > 0.5 and random.random() > 0.98:
                eda_noise += random.uniform(2, 5) 
            eda_data.append(current_eda_mean + eda_noise)

            # Onde PZT (Respiration)
            pzt_wave = math.sin(2 * math.pi * resp_freq * t) * 20
            pzt_data.append(base_pzt + pzt_wave + random.uniform(-pzt_variance, pzt_variance))

        return {
            "ppg": ppg_data,
            "eda": eda_data,
            "pzt": pzt_data
        }

    def stop(self):
        print("[Mock] Arrêt simulé.")
        self.start_time = None

class BitalinoReal:
    """Gère la vraie carte Bitalino via Bluetooth."""
    def __init__(self, mac_address='/dev/tty.BITalino-46-BB'): # On garde tty !
        self.mac_address = mac_address
        self.device = None
        self.sampling_rate = 1000
        self.channels = [1, 2, 3] 

    def connect(self):
        print(f"[Bitalino] Tentative de connexion à {self.mac_address}...")
        try:
            self.device = bitalino.BITalino(self.mac_address)
            print(f"[Bitalino] SUCCÈS. Version: {self.device.version()}")
        except Exception as e:
            print(f"\n[Erreur Critique Bitalino] Impossible de se connecter : {e}")
            print("Vérifiez que la carte est allumée et non connectée à un autre logiciel.")
            # On soulève l'erreur pour que le script principal s'arrête proprement
            raise e

    def start(self):
        try:
            self.device.start(self.sampling_rate, self.channels)
            print("[Bitalino] Acquisition ON.")
        except Exception as e:
            print(f"[Erreur Bitalino Start] : {e}")

    def read(self):
        """Lit les données disponibles et les formate pour MongoDB avec tolérance aux erreurs."""
        if not self.device:
            return None

        try:
            # On s'assure de la même logique que ton script de test
            n_samples = self.device.available()
            if n_samples == 0:
                return None
            
            raw_data = self.device.read(n_samples)
            
            # Extraction identique au script de test
            return {
                "ppg": raw_data[:, -3].tolist(),
                "eda": raw_data[:, -2].tolist(),
                "pzt": raw_data[:, -1].tolist()
            }
        except Exception as e:
            # En cas de micro-coupure Bluetooth, on ne fait pas planter le script complet !
            print(f"[Alerte Bitalino] Micro-coupure ou erreur de lecture : {e}")
            return None

    def stop(self):
        if self.device:
            try:
                self.device.stop()
                self.device.close()
                print("[Bitalino] Arrêt propre de la carte.")
            except Exception as e:
                print(f"[Bitalino] Erreur lors de l'arrêt : {e}")