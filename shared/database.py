import time
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

class MongoDBHandler:
    def __init__(self, uri="mongodb://localhost:27017/", db_name="neuro_steady"):
        """Initialise la connexion à MongoDB et prépare les collections."""
        try:
            # serverSelectionTimeoutMS à 2000 permet de ne pas bloquer le script indéfiniment si la DB est hors ligne
            self.client = MongoClient(uri, serverSelectionTimeoutMS=2000)
            self.client.admin.command('ping') # Vérifie que la connexion est bien active
            self.db = self.client[db_name]
            
            # Définition des 4 collections
            self.sessions_col = self.db['sessions']
            self.raw_data_col = self.db['biometrics_raw']
            self.metrics_col = self.db['metrics_calc']
            self.events_col = self.db['events']
            
            print(f"[Database] Connecté avec succès à MongoDB (Base: {db_name})")
        except ConnectionFailure:
            print("[Erreur Database] MongoDB introuvable. Avez-vous lancé le service (mongod) ?")
            self.db = None

    def log_session_start(self, session_id, run_name, config, mode):
        """Enregistre les métadonnées de l'expérience au démarrage."""
        if self.db is None: return
        
        document = {
            "session_id": session_id,
            "subject_id": run_name,
            "mode": mode,
            "condition": config.get('condition'),
            "thresholds": {
                "eda_threshold": config.get('eda_threshold'),
                "ppg_threshold": config.get('ppg_threshold'),
                "rpm_threshold": config.get('rpm_threshold')
            },
            "timestamp_start": time.time(),
            "status": "running"
        }
        try:
            self.sessions_col.insert_one(document)
        except Exception as e:
            print(f"[DB Error - log_session_start] {e}")

    def log_biometrics(self, session_id, data_chunk):
        """Enregistre les données brutes du capteur (Tableaux de 100 valeurs)."""
        if self.db is None or not data_chunk: return
        
        document = {
            "session_id": session_id,
            "timestamp": time.time(),
            "raw_ppg": data_chunk.get('ppg', []),
            "raw_eda": data_chunk.get('eda', []),
            "raw_pzt": data_chunk.get('pzt', [])
        }
        try:
            self.raw_data_col.insert_one(document)
        except Exception as e:
            print(f"[DB Error - log_biometrics] {e}")

    def log_metrics(self, session_id, metrics):
        """Enregistre les indicateurs physiologiques moyennés toutes les 0.5s."""
        if self.db is None or not metrics: return
        
        document = {
            "session_id": session_id,
            "timestamp": time.time(),
            "state": metrics.get('state'),
            "mean_eda": metrics.get('mean_eda'),
            "mean_ppg": metrics.get('mean_ppg'),
            "resp_cpm": metrics.get('resp_cpm'),
            "current_scroll_rpm": metrics.get('current_scroll_rpm'),
            "total_scrolls": metrics.get('total_scrolls')
        }
        try:
            self.metrics_col.insert_one(document)
        except Exception as e:
            print(f"[DB Error - log_metrics] {e}")

    def log_event(self, session_id, event_name, event_data=None):
        """Enregistre les actions déclenchées (blocages, frictions, fin)."""
        if self.db is None: return
        
        document = {
            "session_id": session_id,
            "timestamp": time.time(),
            "event_name": event_name,
            "event_data": event_data or {}
        }
        try:
            self.events_col.insert_one(document)
            
            # Si c'est la fin de session, on met aussi à jour la collection sessions
            if event_name == "session_end":
                self.sessions_col.update_one(
                    {"session_id": session_id},
                    {"$set": {
                        "status": "completed", 
                        "timestamp_end": time.time(),
                        "final_scrolls": event_data.get("total_scrolls", 0)
                    }}
                )
        except Exception as e:
            print(f"[DB Error - log_event] {e}")