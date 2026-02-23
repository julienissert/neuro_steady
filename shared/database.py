#database.py
from pymongo import MongoClient
from datetime import datetime

class MongoDBHandler:
    def __init__(self, uri="mongodb+srv://fragmentdrive_db_user:YLjuU7gUK7KYy8r4@cluster0.wpdew4w.mongodb.net/?appName=Cluster0", db_name="neuro-steady"):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        self.client.admin.command('ping')
        print(f"[MongoDB] Connecté à la base '{db_name}'.")

    def log_session_start(self, session_id, run_name, config, mode):
        """Enregistre les métadonnées de la session et sa configuration (Méthode scientifique)."""
        self.db.sessions.insert_one({
            "session_id": session_id,
            "run_name": run_name,
            "start_time": datetime.utcnow(),
            "config": config,
            "mode": mode
        })
        print(f"[MongoDB] Configuration de la session '{run_name}' enregistrée.")

    def log_biometrics(self, session_id, raw_data_chunk):
        """Enregistre un bloc de données physiologiques brutes."""
        self.db.biometrics.insert_one({
            "session_id": session_id,
            "timestamp": datetime.utcnow(),
            "data": raw_data_chunk
        })

    def log_metrics(self, session_id, metrics):
        """Enregistre les métriques calculées (EDA moyen, RPM, scrolls) pour les graphiques."""
        document = {
            "session_id": session_id,
            "timestamp": datetime.utcnow()
        }
        document.update(metrics) # Ajoute le dico des métriques au document
        self.db.metrics.insert_one(document)

    def log_event(self, session_id, event_type, details):
        """Enregistre un événement (déclenchement de modulation)."""
        self.db.events.insert_one({
            "session_id": session_id,
            "timestamp": datetime.utcnow(),
            "event_type": event_type,
            "details": details
        })
        print(f"[Event] {event_type} enregistré : {details}")
        
    def log_nback_results(self, data):
        """Enregistre les résultats du test cognitif N-Back."""
        # On fait une copie pour que Mongo n'altère pas le dico original
        doc = data.copy()
        doc["timestamp"] = datetime.utcnow()
        self.db.nback_results.insert_one(doc)
        print(f"[MongoDB] Résultats N-Back ({doc.get('Session')}) enregistrés.")