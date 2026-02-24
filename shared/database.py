from pymongo import MongoClient
from datetime import datetime

class MongoDBHandler:
    def __init__(self, uri="mongodb+srv://fragmentdrive_db_user:YLjuU7gUK7KYy8r4@cluster0.wpdew4w.mongodb.net/?appName=Cluster0", db_name="neuro-steady"):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        try:
            self.client.admin.command('ping')
            print(f"[MongoDB] Connecté pour l'extraction de recherche.")
        except Exception as e:
            print(f"[MongoDB] Erreur de connexion : {e}")

    # --- MÉTHODES D'ÉCRITURE ---
    def log_session_start(self, session_id, run_name, config, mode):
        self.db.sessions.insert_one({
            "session_id": session_id, "run_name": run_name,
            "start_time": datetime.utcnow(), "config": config, "mode": mode
        })

    def log_biometrics(self, session_id, raw_data_chunk):
        self.db.biometrics.insert_one({
            "session_id": session_id, "timestamp": datetime.utcnow(), "data": raw_data_chunk
        })

    def log_metrics(self, session_id, metrics):
        document = {"session_id": session_id, "timestamp": datetime.utcnow()}
        document.update(metrics)
        self.db.metrics.insert_one(document)

    def log_event(self, session_id, event_type, details):
        self.db.events.insert_one({
            "session_id": session_id, "timestamp": datetime.utcnow(), 
            "event_type": event_type, "details": details
        })

    def log_nback_results(self, data):
        doc = data.copy()
        doc["timestamp"] = datetime.utcnow()
        self.db.nback_results.insert_one(doc)

    # --- MÉTHODES D'EXTRACTION ---
    def get_all_sessions(self):
        return list(self.db.sessions.find().sort("start_time", -1))

    def get_session_full_data(self, session_id):
        return {
            "nback": list(self.db.nback_results.find({"session_id": session_id})),
            "metrics": list(self.db.metrics.find({"session_id": session_id}).sort("timestamp", 1))
        }

    def get_user_sessions(self, run_name):
        return list(self.db.sessions.find({"run_name": run_name}).sort("start_time", 1))

    def get_global_research_data(self):
        return {
            "nback": list(self.db.nback_results.find()),
            "metrics": list(self.db.metrics.find().sort("timestamp", 1))
        }