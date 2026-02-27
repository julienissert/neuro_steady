import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import numpy as np
from shared.ns_config import SESSIONS_DIR, USERS_DIR, GLOBAL_DIR, SOFT_GREEN, SOFT_RED

class ResearchAnalyzer:
    def __init__(self, db_handler):
        self.db = db_handler
        sns.set_theme(style="whitegrid")

    def plot_session(self, session_id):
        """Rapport individuel par session. Nom : repport_[id].png."""
        data = self.db.get_session_full_data(session_id)
        if not data['nback'] or not data['metrics']: return
        
        df_nb = pd.DataFrame(data['nback'])
        df_met = pd.DataFrame(data['metrics'])
        df_met['time_sec'] = np.arange(len(df_met)) * 0.5
        
        fig, axs = plt.subplots(5, 1, figsize=(12, 22))
        plt.subplots_adjust(hspace=0.4)

        # 1. N-Back
        sns.barplot(data=df_nb, x="Session", y="Hit_Rate", hue="Session", ax=axs[0], 
                    palette={"PRE": SOFT_GREEN, "POST": SOFT_RED}, order=["PRE", "POST"], legend=False)
        axs[0].set_title(f"Impact Cognitif - {session_id}", fontweight='bold')
        axs[0].set_ylabel("Hit Rate"); axs[0].set_ylim(0, 1.1)

        # 2-5. Physio avec Unités (Raw strings r"" pour éviter les Warnings)
        cfg = [
            ('mean_eda', 'blue', 'Stress (EDA)', r'$\mu S$'),
            ('mean_ppg', 'red', 'Activité Cardiaque (PPG)', 'u.a.'),
            ('mean_pzt', 'green', 'Respiration (PZT)', 'u.a.'),
            ('current_rpm', 'purple', 'Engagement (Scroll)', 'RPM')
        ]

        for i, (col, color, title, unit) in enumerate(cfg, 1):
            if col in df_met.columns:
                axs[i].plot(df_met['time_sec'], df_met[col], color=color, lw=2)
                if i == 1: axs[i].fill_between(df_met['time_sec'], df_met[col], color=color, alpha=0.1)
            axs[i].set_title(title, fontweight='bold'); axs[i].set_ylabel(unit)

        path = os.path.join(SESSIONS_DIR, f"repport_{session_id}.png")
        plt.savefig(path, bbox_inches='tight', dpi=300); plt.close()

    def plot_user(self, run_name):
        """Historique User : Superposition + Moyenne Sujet. Nom : [nom].png."""
        sessions = self.db.get_user_sessions(run_name)
        if not sessions: return

        all_m, all_nb = [], []
        for s in sessions:
            data = self.db.get_session_full_data(s['session_id'])
            if data['metrics']:
                df = pd.DataFrame(data['metrics'])
                df['rel_time'] = np.arange(len(df)) * 0.5
                df['session_id'] = s['session_id']
                all_m.append(df)
            if data['nback']:
                all_nb.append(pd.DataFrame(data['nback']))

        # Correction de l'erreur "duplicate labels" avec ignore_index=True
        if not all_m or not all_nb: return
        df_metrics_all = pd.concat(all_m, ignore_index=True)
        df_nback_all = pd.concat(all_nb, ignore_index=True)

        fig, axs = plt.subplots(5, 1, figsize=(12, 25))
        plt.subplots_adjust(hspace=0.4)

        sns.lineplot(data=df_nback_all, x="timestamp", y="Hit_Rate", hue="Session", marker="o", ax=axs[0])
        axs[0].set_title(f"Historique Utilisateur : {run_name}", fontweight='bold')

        phys_cfg = [('mean_eda','blue',r'$\mu S$'),('mean_ppg','red','u.a.'),('mean_pzt','green','u.a.'),('current_rpm','purple','RPM')]
        for i, (col, color, unit) in enumerate(phys_cfg, 1):
            if col in df_metrics_all.columns:
                # Tracé de CHAQUE courbe de session en arrière-plan
                sns.lineplot(data=df_metrics_all, x="rel_time", y=col, hue="session_id", palette="Greys", alpha=0.2, ax=axs[i], legend=False)
                # Tracé de la MOYENNE du sujet en couleur
                sns.lineplot(data=df_metrics_all, x="rel_time", y=col, color=color, lw=3, ax=axs[i], label="Moyenne Sujet")
            axs[i].set_ylabel(unit); axs[i].set_title(f"Tendances : {col}", fontweight='bold')

        plt.savefig(os.path.join(USERS_DIR, f"{run_name}.png"), bbox_inches='tight'); plt.close()

    def plot_global(self):
        """Rapport Global de Cohorte (Toutes les courbes moyennes)."""
        data = self.db.get_global_research_data()
        if not data['nback'] or not data['metrics']: return
        
        df_nb = pd.DataFrame(data['nback'])
        df_met = pd.DataFrame(data['metrics'])
        df_met['rel_time'] = df_met.groupby('session_id').cumcount() * 0.5

        fig, axs = plt.subplots(5, 1, figsize=(12, 22))
        plt.subplots_adjust(hspace=0.4)

        # Cognition (Boxplots)
        sns.boxplot(data=df_nb, x="Session", y="Hit_Rate", hue="Session", ax=axs[0], 
                    palette={"PRE": SOFT_GREEN, "POST": SOFT_RED}, order=["PRE", "POST"], legend=False)
        axs[0].set_title("Impact Global sur la Mémoire", fontweight='bold')

        # Physiologie Globale (Courbes de moyennes avec intervalle de confiance)
        gl_cfg = [('mean_eda','blue',r'$\mu S$'),('mean_ppg','red','u.a.'),('mean_pzt','green','u.a.'),('current_rpm','purple','RPM')]
        for i, (col, color, unit) in enumerate(gl_cfg, 1):
            if col in df_met.columns:
                sns.lineplot(data=df_met, x="rel_time", y=col, ax=axs[i], color=color)
            axs[i].set_ylabel(unit); axs[i].set_title(f"Moyenne Cohorte : {col}", fontweight='bold')

        plt.savefig(os.path.join(GLOBAL_DIR, "global_report.png"), bbox_inches='tight'); plt.close()

    def run_full_report(self):
        print("\n📊 GÉNÉRATION DU PACK DE RECHERCHE...")
        self.plot_global()
        sessions = self.db.get_all_sessions()
        users = set(s['run_name'] for s in sessions)
        for s in sessions: self.plot_session(s['session_id'])
        for u in users: self.plot_user(u)
        print("✅ Rapports terminés et triés (Crashs résolus).")