import time
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, CollectionInvalid

class MongoDBHandler:
    def __init__(self, uri="mongodb+srv://neuro-steady-user:syx9X0MLs2ie9K5X@cluster0.wpdew4w.mongodb.net/?appName=Cluster0", db_name="neuro_steady"):
        """Initialise la connexion à MongoDB et crée les collections si nécessaire."""
        try:
            # serverSelectionTimeoutMS à 2000 permet de ne pas bloquer le script indéfiniment si la DB est hors ligne
            self.client = MongoClient(uri, serverSelectionTimeoutMS=2000)
            self.client.admin.command('ping') # Vérifie que la connexion est bien active
            self.db = self.client[db_name]
            
            # --- NOUVEAU : Création explicite des collections manquantes ---
            collections_requises = [
                'sessions', 
                'biometrics_raw', 
                'metrics_calc', 
                'events', 
                'nback_results'
            ]
            
            collections_existantes = self.db.list_collection_names()
            
            for col_name in collections_requises:
                if col_name not in collections_existantes:
                    try:
                        self.db.create_collection(col_name)
                        print(f"[Database] Création de la nouvelle collection : '{col_name}'")
                    except CollectionInvalid:
                        pass # Sécurité au cas où la collection soit créée entre-temps
            
            # Définition des 5 collections
            self.sessions_col = self.db['sessions']
            self.raw_data_col = self.db['biometrics_raw']
            self.metrics_col = self.db['metrics_calc']
            self.events_col = self.db['events']
            self.nback_col = self.db['nback_results'] 
            
            print(f"[Database] Connecté avec succès à MongoDB (Base: {db_name})")
            
        except ConnectionFailure:
            print("[Erreur Database] MongoDB introuvable. Avez-vous lancé le service (mongod) ?")
            self.db = None

    def log_session_start(self, session_id, run_name, config, mode):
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
        if self.db is None or not metrics: return
        document = {
            "session_id": session_id,
            "timestamp": time.time(),
            "state": metrics.get('state'),
            "mean_eda": metrics.get('mean_eda'),
            "mean_ppg": metrics.get('mean_ppg'),
            "mean_pzt": metrics.get('mean_pzt'),             # <-- Modifié
            "avg_scroll_rpm": metrics.get('avg_scroll_rpm'), # <-- Modifié
            "total_scrolls": metrics.get('total_scrolls')    # <-- Garanti d'être enregistré
        }
        try:
            self.metrics_col.insert_one(document)
        except Exception as e:
            print(f"[DB Error - log_metrics] {e}")

    def log_event(self, session_id, event_name, event_data=None):
        if self.db is None: return
        document = {
            "session_id": session_id,
            "timestamp": time.time(),
            "event_name": event_name,
            "event_data": event_data or {}
        }
        try:
            self.events_col.insert_one(document)
            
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

    def log_nback_results(self, nback_data):
        if self.db is None or not nback_data: return
        
        nback_data["timestamp"] = time.time()
        
        try:
            self.nback_col.insert_one(nback_data)
        except Exception as e:
            print(f"[DB Error - log_nback_results] {e}")