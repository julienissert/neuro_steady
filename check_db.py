from pymongo import MongoClient
import json
from bson import json_util

def check_database():
    print("🔄 Connexion à MongoDB en cours...")
    uri = "mongodb+srv://fragmentdrive_db_user:YLjuU7gUK7KYy8r4@cluster0.wpdew4w.mongodb.net/?appName=Cluster0"
    
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        db = client["neuro_steady"] # On utilise bien l'underscore
        
        print("\n=== VÉRIFICATION RÉELLE DE LA BASE NEURO_STEADY ===")
        collections = db.list_collection_names()
        print(f"Collections trouvées sur le serveur : {collections}")

        # 1. Vérification Metrics (Là où tu viens d'écrire)
        print("\n--- Données Metrics (metrics_calc) ---")
        # On pointe sur le nom exact vu dans ton log de succès
        count = db.metrics_calc.count_documents({}) 
        print(f"Nombre total de documents dans metrics_calc : {count}")
        
        dernier = db.metrics_calc.find_one(sort=[("_id", -1)]) 
        if dernier:
            print("Dernier document inséré :")
            print(json.dumps(dernier, default=json_util.default, indent=4))

        # 2. Vérification Session Instagram
        print("\n--- Autres Collections ---")
        print(f"Sessions (sessions) : {db.sessions.count_documents({})}")
        print(f"Événements (events) : {db.events.count_documents({})}")
        # Attention aux noms ici aussi (biometrics_raw sur ton image)
        print(f"Bio brutes (biometrics_raw) : {db.biometrics_raw.count_documents({})}")
        
    except Exception as e:
        print(f"\nErreur de connexion : {e}")

    except Exception as e:
        print(f"\nErreur de connexion : {e}")

if __name__ == "__main__":
    check_database()