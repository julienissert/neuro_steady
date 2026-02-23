import os

# --- LOOK & FEEL ---
BG_COLOR = "#FDFDFD"
ACCENT_BLUE = "#3498DB"
SOFT_GREEN = "#A2D19E"
SOFT_RED = "#F08080"
SOFT_GRAY = "#DCDDE1"

# --- PROTOCOL ---
N_BACK = 2
TOTAL_TRIALS = 30
TARGET_COUNT = 10
STIM_DURATION = 1200
ISI_DURATION = 800

# --- DYNAMIC PATH MANAGEMENT ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Dossier des données brutes
RESULTS_DIR = os.path.join(PROJECT_ROOT, "raw_results")
if not os.path.exists(RESULTS_DIR):
    os.makedirs(RESULTS_DIR)

CSV_PATH = os.path.join(RESULTS_DIR, "neurosteady_research_data.csv")

# Dossier pour les graphiques (Analyse)
ANALYSIS_DIR = os.path.join(PROJECT_ROOT, "analysis", "plots")
if not os.path.exists(ANALYSIS_DIR):
    os.makedirs(ANALYSIS_DIR)