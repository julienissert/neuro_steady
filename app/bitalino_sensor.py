#bitalino_sensor.py
import time
import random
import bitalino
import math
import platform
import bitalino


class BitalinoMock:
    """Simule la carte Bitalino avec une évolution réaliste du stress dans le temps (4 Phases)."""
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
        """Génère 100 valeurs avec des phases de repos, montée, plateau et récupération."""
        if not self.start_time:
            return None
            
        elapsed_time = time.time() - self.start_time
        
        # --- NOUVEAU MODÈLE D'ÉVOLUTION DU STRESS (4 PHASES) ---
        # Vous pouvez ajuster ces durées (en secondes) pour vos tests rapides
        phase_1_rest = 120.0       # 1. Repos initial
        phase_2_ramp = 30.0       # 2. Montée du stress (Hyperstimulation due au scroll)
        phase_3_plateau = 20.0    # 3. Plateau (L'utilisateur est en plein "mindless scrolling")
        phase_4_recovery = 30.0   # 4. Descente (Récupération suite à une friction ou arrêt)
        
        # Calcul des marqueurs de temps (T1, T2, T3, T4)
        t1 = phase_1_rest
        t2 = t1 + phase_2_ramp
        t3 = t2 + phase_3_plateau
        t4 = t3 + phase_4_recovery

        # Calcul d'un multiplicateur de stress dynamique
        if elapsed_time < t1:
            # Phase 1 : Repos total
            stress_factor = 0.0 
        elif elapsed_time < t2:
            # Phase 2 : Montée progressive (de 0.0 à 1.0)
            stress_factor = (elapsed_time - t1) / phase_2_ramp
        elif elapsed_time < t3:
            # Phase 3 : Plateau max
            # On ajoute une petite ondulation sinusoïdale pour que le plateau ne soit pas 100% plat (plus réaliste)
            stress_factor = 1.0 + (math.sin(elapsed_time * 0.5) * 0.05)
        elif elapsed_time < t4:
            # Phase 4 : Descente / Récupération (de 1.0 vers 0.0)
            stress_factor = 1.0 - ((elapsed_time - t3) / phase_4_recovery)
        else:
            # Phase 5 : Retour à l'état de repos final
            stress_factor = 0.0
            
        # Sécurité : on borne la valeur entre 0.0 et 1.0
        stress_factor = max(0.0, min(1.0, stress_factor))

        # --- DÉFINITION DES PLAGES DE VALEURS ---
        
        # 1. EDA : Montée très nette liée à la charge cognitive
        base_eda = 5.0
        stress_eda = 20.0
        # Ajout d'une dérive lente "organique" (Slow drift typique de la conductance cutanée)
        eda_drift = math.sin(elapsed_time * 0.1) * 1.5 
        current_eda_mean = base_eda + (stress_factor * (stress_eda - base_eda)) + eda_drift
        
        # 2. PPG : Augmentation de la fréquence et de l'amplitude
        base_ppg = 500.0
        stress_ppg = 650.0
        current_ppg_mean = base_ppg + stress_factor * (stress_ppg - base_ppg)
        hr_freq = 1.0 + (stress_factor * 0.5) # Fréquence cardiaque (1 Hz repos -> 1.5 Hz stress)

        # 3. PZT : Le souffle devient plus court et rapide
        base_pzt = 520.0
        resp_freq = 0.25 + (stress_factor * 0.15) # Fréquence respiratoire (15 -> 24 cycles/min)
        pzt_variance = 5 + (stress_factor * 15)

        # --- GÉNÉRATION DES 100 ÉCHANTILLONS ---
        ppg_data = []
        eda_data = []
        pzt_data = []

        for i in range(100):
            t = elapsed_time + (i * 0.001)

            # Onde PPG (Cardiaque) + bruit naturel
            ppg_wave = math.sin(2 * math.pi * hr_freq * t) * 40
            ppg_data.append(current_ppg_mean + ppg_wave + random.uniform(-10, 10))

            # Onde EDA (Stress) + pics phasiques aléatoires
            eda_noise = random.uniform(-0.5, 0.5) 
            if stress_factor > 0.5 and random.random() > 0.98:
                eda_noise += random.uniform(2, 5) # Simule une réponse galvanique soudaine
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
    """Gère la vraie carte Bitalino via Bluetooth (Auto-détection Mac/Windows)."""
    def __init__(self, mac_address=None):
        # Détection de l'OS
        self.os_type = platform.system()
        
        # Gestion intelligente de l'adresse par défaut
        if mac_address is None:
            if self.os_type == 'Windows':
                # Sur Windows, c'est généralement un port COM
                self.mac_address = 'COM3' 
            else:
                # Sur Mac, c'est un chemin dans /dev/
                self.mac_address = '/dev/tty.BITalino-46-BB'
        else:
            self.mac_address = mac_address

        # Nettoyage spécifique pour Windows : s'assurer que le port est en majuscule (ex: com3 -> COM3)
        if self.os_type == 'Windows':
            self.mac_address = self.mac_address.upper()

        self.device = None
        self.sampling_rate = 1000
        self.channels = [1, 2, 3] 
        self.samples_to_read = 100

    def connect(self):
        print(f"[Bitalino] Système détecté : {self.os_type}")
        print(f"[Bitalino] Tentative de connexion sur : {self.mac_address}...")
        try:
            # La bibliothèque bitalino gère le format 'COMx' pour Win et '/dev/tty' pour Mac
            self.device = bitalino.BITalino(self.mac_address)
            print(f"[Bitalino] SUCCÈS. Version: {self.device.version()}")
        except Exception as e:
            print(f"\n[Erreur Critique Bitalino] Impossible de se connecter sur {self.mac_address}")
            if self.os_type == 'Windows':
                print("💡 Conseil Windows : Vérifiez que le port COM correspond bien à celui")
                print("   indiqué dans vos paramètres Bluetooth (Port Sortant).")
            else:
                print("💡 Conseil Mac : Vérifiez que l'appareil est bien jumelé dans vos Réglages Système.")
            raise e

    def start(self):
        try:
            self.device.start(self.sampling_rate, self.channels)
            print("[Bitalino] Acquisition ON.")
        except Exception as e:
            print(f"[Erreur Bitalino Start] : {e}")

    def read(self):
        """Lit les données de la carte de manière bloquante."""
        if not self.device:
            return None

        try:
            raw_data = self.device.read(self.samples_to_read)
            
            if len(raw_data) == 0:
                return None
                
            return {
                "ppg": raw_data[:, -3].tolist(),
                "eda": raw_data[:, -2].tolist(),
                "pzt": raw_data[:, -1].tolist()
            }
            
        except Exception as e:
            print(f"[Alerte Bitalino] Erreur de lecture : {e}")
            return None

    def stop(self):
        if self.device:
            try:
                self.device.stop()
                self.device.close()
                print("[Bitalino] Arrêt propre de la carte.")
            except Exception as e:
                print(f"[Bitalino] Erreur lors de l'arrêt : {e}")