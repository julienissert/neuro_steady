from pymongo import MongoClient
import json
from bson import json_util

def check_database():
    print("🔄 Connexion à MongoDB en cours...")
    # La même URI que dans ton fichier database.py
    uri = "mongodb+srv://fragmentdrive_db_user:YLjuU7gUK7KYy8r4@cluster0.wpdew4w.mongodb.net/?appName=Cluster0"
    
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        db = client["neuro-steady"]
        
        print("\n===  VÉRIFICATION DE LA BASE NEURO-STEADY ===")
        collections = db.list_collection_names()
        print(f"Collections trouvées : {collections}")

        # 1. Vérification N-Back
        print("\n--- Résultats N-Back ---")
        nback_count = db.nback_results.count_documents({})
        print(f"Nombre total de tests N-Back enregistrés : {nback_count}")
        
        dernier_test = db.nback_results.find_one(sort=[("timestamp", -1)]) # -1 pour avoir le plus récent
        if dernier_test:
            print("\nDétail du DERNIER test N-Back enregistré :")
            # json_util aide à afficher proprement les dates créées par Mongo
            print(json.dumps(dernier_test, default=json_util.default, indent=4))

        # 2. Vérification Session Instagram
        print("\n--- Données de Session (Instagram/Bitalino) ---")
        print(f"Nombre de sessions lancées : {db.sessions.count_documents({})}")
        print(f"Nombre d'événements (modulations) : {db.events.count_documents({})}")
        print(f"Nombre de blocs de métriques (RPM, EDA) : {db.metrics.count_documents({})}")
        print(f"Nombre de blocs physiologiques (données brutes) : {db.biometrics.count_documents({})}")
        
        print("\n TOUT FONCTIONNE ! Tes données sont bien dans le Cloud.")

    except Exception as e:
        print(f"\nErreur de connexion : {e}")

if __name__ == "__main__":
    check_database()