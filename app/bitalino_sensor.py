import time
import random
import bitalino

class BitalinoMock:
    """Simule la carte Bitalino pour coder sans le matériel."""
    def __init__(self):
        self.is_connected = False

    def connect(self):
        print("[Mock] Simulation de connexion Bitalino...")
        time.sleep(1)
        self.is_connected = True

    def start(self):
        print("[Mock] Démarrage de l'acquisition simulée.")

    def read(self):
        """Génère 100 fausses valeurs pour simuler un paquet de 100ms à 1000Hz."""
        return {
            "ppg": [random.uniform(400, 600) for _ in range(100)],
            "eda": [random.uniform(10, 20) for _ in range(100)],
            "pzt": [random.uniform(500, 550) for _ in range(100)]
        }

    def stop(self):
        print("[Mock] Arrêt simulé.")


class BitalinoReal:
    """Gère la vraie carte Bitalino via Bluetooth."""
    def __init__(self, mac_address='/dev/cu.BITalino-46-BB'): # ou /dev/tty...
        self.mac_address = mac_address
        self.device = None
        self.sampling_rate = 1000
        self.channels = [1, 2, 3] # Canaux selon ton script

    def connect(self):
        print(f"[Bitalino] Tentative de connexion à {self.mac_address}...")
        self.device = bitalino.BITalino(self.mac_address)
        print(f"[Bitalino] SUCCÈS. Version: {self.device.version()}")

    def start(self):
        self.device.start(self.sampling_rate, self.channels)
        print("[Bitalino] Acquisition ON.")

    def read(self):
        """Lit les données disponibles et les formate pour MongoDB."""
        n_samples = self.device.available()
        if n_samples == 0:
            return None
        
        raw_data = self.device.read(n_samples)
        
        # Extraction des colonnes (basé sur ton script : -3=PPG, -2=EDA, -1=PZT)
        # On convertit en liste (.tolist()) car MongoDB n'accepte pas les arrays numpy purs
        return {
            "ppg": raw_data[:, -3].tolist(),
            "eda": raw_data[:, -2].tolist(),
            "pzt": raw_data[:, -1].tolist()
        }

    def stop(self):
        if self.device:
            self.device.stop()
            self.device.close()
            print("[Bitalino] Arrêt propre de la carte.")