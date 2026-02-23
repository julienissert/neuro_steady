from pymongo import MongoClient
from datetime import datetime

class MongoDBHandler:
    def __init__(self, uri="mongodb+srv://fragmentdrive_db_user:YLjuU7gUK7KYy8r4@cluster0.wpdew4w.mongodb.net/?appName=Cluster0", db_name="neuro-steady"):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        # Vérification de la connexion
        self.client.admin.command('ping')
        print(f"[MongoDB] Connecté à la base '{db_name}'.")

    def log_biometrics(self, session_id, raw_data_chunk):
        """Enregistre un bloc de données physiologiques."""
        self.db.biometrics.insert_one({
            "session_id": session_id,
            "timestamp": datetime.utcnow(),
            "data": raw_data_chunk # Contient les listes de PPG, EDA, PZT
        })

    def log_event(self, session_id, event_type, details):
        """Enregistre un événement (scroll, friction, test cognitif)."""
        self.db.events.insert_one({
            "session_id": session_id,
            "timestamp": datetime.utcnow(),
            "event_type": event_type,
            "details": details
        })
        print(f"[Event] {event_type} enregistré.")