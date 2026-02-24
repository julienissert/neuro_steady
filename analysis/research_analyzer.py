import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from shared.ns_config import SESSIONS_DIR, USERS_DIR, GLOBAL_DIR, SOFT_GREEN, SOFT_RED

class ResearchAnalyzer:
    def __init__(self, db_handler):
        self.db = db_handler
        sns.set_theme(style="whitegrid")

    def plot_session(self, session_id):
        """Analyse précise d'une session (Impact PRE/POST + Stress)."""
        data = self.db.get_session_full_data(session_id)
        if not data['nback']: return
        
        df_nb = pd.DataFrame(data['nback'])
        plt.figure(figsize=(8, 6))
        sns.barplot(data=df_nb, x="Session", y="Hit_Rate", palette={"PRE": SOFT_GREEN, "POST": SOFT_RED}, order=["PRE", "POST"])
        plt.title(f"Impact Cognitif - Session: {session_id}")
        plt.ylim(0, 1.1)
        
        path = os.path.join(SESSIONS_DIR, f"session_{session_id}.png")
        plt.savefig(path); plt.close()
        print(f"[+] Graphique session généré : {path}")

    def plot_user(self, run_name):
        """Suivi de l'évolution d'un utilisateur spécifique."""
        history = self.db.get_user_history(run_name)
        if not history: return
        
        df = pd.DataFrame(history)
        plt.figure(figsize=(10, 5))
        sns.lineplot(data=df, x="timestamp", y="Hit_Rate", hue="Session", marker="o")
        plt.title(f"Historique Utilisateur : {run_name}")
        
        path = os.path.join(USERS_DIR, f"user_{run_name}.png")
        plt.savefig(path); plt.close()

    def plot_global(self):
        """Moyenne générale de tous les sujets (Analyse de Cohorte)."""
        results = self.db.get_all_results_global()
        if not results: return
        
        df = pd.DataFrame(results)
        plt.figure(figsize=(10, 6))
        sns.boxplot(data=df, x="Session", y="Hit_Rate", palette={"PRE": SOFT_GREEN, "POST": SOFT_RED}, order=["PRE", "POST"])
        plt.title("Analyse Globale de Cohorte (Tous les utilisateurs)")
        
        path = os.path.join(GLOBAL_DIR, "global_report.png")
        plt.savefig(path); plt.close()
        print(f"[+] Rapport Global généré : {path}")

    def run_full_report(self):
        """Boucle sur toute la base de données pour tout générer."""
        print("\n📊 Génération du rapport complet en cours...")
        self.plot_global()
        sessions = self.db.get_all_sessions()
        users = set()
        for s in sessions:
            self.plot_session(s['session_id'])
            users.add(s['run_name'])
        for u in users:
            self.plot_user(u)
        print("✅ Tous les dossiers ont été mis à jour dans analysis/plots/")