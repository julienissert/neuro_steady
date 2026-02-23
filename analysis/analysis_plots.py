import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys

# --- CONFIGURATION DU CHEMIN D'IMPORT ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..'))
sys.path.append(project_root)

try:
    from shared.ns_config import CSV_PATH, ANALYSIS_DIR, SOFT_GREEN, SOFT_RED
except ImportError:
    print("Erreur : Impossible de trouver le package 'src'.")
    sys.exit()

# Palette explicite
COLORS = {"PRE": SOFT_GREEN, "POST": SOFT_RED}

def generate_research_plots():
    if not os.path.exists(CSV_PATH):
        print(f"[-] Erreur : Fichier introuvable à : {CSV_PATH}")
        return

    df = pd.read_csv(CSV_PATH)
    if df.empty:
        print("[-] Le fichier CSV est vide.")
        return

    sns.set_theme(style="whitegrid")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    plt.subplots_adjust(wspace=0.3)

    # --- GRAPHIQUE A : Précision (Hit Rate) ---
    sns.barplot(
        data=df, x="Session", y="Hit_Rate", hue="Session",
        palette=COLORS, ax=ax1, capsize=.1, errorbar="sd", 
        order=["PRE", "POST"], legend=False
    )
    ax1.set_title("Working Memory Accuracy", fontsize=14, fontweight='bold', pad=15)
    ax1.set_ylabel("Hit Rate (0.0 to 1.0)", fontsize=12)
    ax1.set_ylim(0, 1.1)

    # --- GRAPHIQUE B : Vitesse (Avg RT) ---
    sns.barplot(
        data=df, x="Session", y="Avg_RT_ms", hue="Session",
        palette=COLORS, ax=ax2, capsize=.1, errorbar="sd", 
        order=["PRE", "POST"], legend=False
    )
    ax2.set_title("Cognitive Processing Speed", fontsize=14, fontweight='bold', pad=15)
    ax2.set_ylabel("Mean Response Time (ms)", fontsize=12)

    plt.suptitle("NeuroSteady Protocol: Impact of Digital Content on Cognitive Functions", 
                 fontsize=16, fontweight='bold', y=1.02)

    output_path = os.path.join(ANALYSIS_DIR, "results_comparison.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    
    print(f"[+] Analyse réussie ! Graphique sauvegardé dans : {output_path}")
    plt.show()

if __name__ == "__main__":
    generate_research_plots()