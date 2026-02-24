import sys
import os
import platform # Ajout pour la détection du système

# --- GESTION DES CHEMINS ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..'))
if project_root not in sys.path:
    sys.path.append(project_root)

import tkinter as tk
from tkinter import messagebox
import random
import time

from shared.ns_config import *
import shared.ns_data_manager as dm

# --- COMPATIBILITÉ MACOS POUR LES BOUTONS ---
try:
    if platform.system() == 'Darwin':
        from tkmacosx import Button as UniversalButton
    else:
        UniversalButton = tk.Button
except ImportError:
    UniversalButton = tk.Button
# ---------------------------------------------

class NeuroSteadyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NS-CE Research Grade")
        self.root.geometry("800x600")
        self.root.configure(bg=BG_COLOR)
        
        self.current_index = 0
        self.results = []
        self.subject_id = "" 
        self.current_session = "PRE" # Valeur par défaut
        
        # --- BASE DE DONNÉES ---
        self.session_id = "manual_session"
        from shared.database import MongoDBHandler
        self.db = MongoDBHandler()
        
        self.setup_ui()
        
        # --- AUTO-REMPLISSAGE (Via le Hub) ---
        if len(sys.argv) > 1:
            self.entry_id.insert(0, sys.argv[1])
        if len(sys.argv) > 2:
            self.session_id = sys.argv[2]
            
        # On lance la vérification automatiquement si l'ID a été injecté
        if len(sys.argv) > 1:
            self.check_id()

    def setup_ui(self):
        self.frame = tk.Frame(self.root, bg=BG_COLOR)
        self.frame.pack(expand=True)
        
        tk.Label(self.frame, text="NEUROSTEADY EVALUATOR", font=("Arial", 22, "bold"), bg=BG_COLOR, fg=ACCENT_BLUE).pack(pady=20)
        
        tk.Label(self.frame, text="Subject ID:", bg=BG_COLOR).pack()
        self.entry_id = tk.Entry(self.frame, justify='center', font=("Arial", 14))
        self.entry_id.pack(pady=5)
        
        # Utilisation du UniversalButton (tk sur Windows, tkmacosx sur Mac)
        UniversalButton(self.frame, text="CHECK ID", command=self.check_id, bg=ACCENT_BLUE, fg="white").pack(pady=10)
        
        self.session_label = tk.Label(self.frame, text="Enter ID to see available session", bg=BG_COLOR, fg="gray")
        self.session_label.pack()
        
        # Utilisation du UniversalButton
        self.btn_start = UniversalButton(self.frame, text="START TEST", state="disabled", command=self.start_test, bg="#bdc3c7", fg="white", font=("Arial", 12, "bold"), padx=20)
        self.btn_start.pack(pady=20)
        
        # Forcer le rafraîchissement pour macOS
        self.root.update()

    def check_id(self):
        user_id = self.entry_id.get()
        if not user_id: 
            return
        
        # 1. MODE ORCHESTRATEUR : Le Hub impose si on est en PRE ou en POST
        if len(sys.argv) > 3:
            self.current_session = sys.argv[3] # Le hub dit "PRE" ou "POST"
            self.session_label.config(text=f"Session dictée par le Hub : {self.current_session}", fg="blue")
            
            # On informe juste le chercheur si le sujet existe déjà, MAIS ON NE BLOQUE PAS
            status = dm.get_participant_status(user_id)
            if status == "COMPLETE" and self.current_session == "PRE":
                messagebox.showinfo(
                    "Information", 
                    f"Le sujet '{user_id}' a déjà fait ce test dans le passé.\nCette nouvelle session s'ajoutera à ses données sans rien effacer."
                )
                
            self.btn_start.config(state="normal", bg=ACCENT_BLUE)
            return

        # 2. MODE MANUEL (Si on lance le test tout seul sans le Hub)
        status = dm.get_participant_status(user_id)
        if status == "NEW":
            self.session_label.config(text="Status: New User (Session: PRE)", fg="green")
            self.current_session = "PRE"
        elif status == "CAN_POST":
            self.session_label.config(text="Status: PRE completed (Session: POST)", fg="orange")
            self.current_session = "POST"
        else:
            # On informe, et on relance un cycle PRE au lieu de bloquer !
            messagebox.showinfo("Information", f"Le sujet '{user_id}' a déjà des données.\nUn nouveau cycle PRE va commencer.")
            self.session_label.config(text="Status: Returning User (Session: PRE)", fg="purple")
            self.current_session = "PRE"
            
        self.btn_start.config(state="normal", bg=ACCENT_BLUE)

    def generate_sequence(self):
        letters = "ABCDEF"
        seq = [random.choice(letters) for _ in range(N_BACK)]
        pool = (['TARGET'] * TARGET_COUNT) + (['NON_TARGET'] * (TOTAL_TRIALS - N_BACK - TARGET_COUNT))
        random.shuffle(pool)
        for t in pool:
            if t == 'TARGET': 
                seq.append(seq[-N_BACK])
            else:
                lure = seq[-1] if random.random() < 0.2 else random.choice(letters)
                while lure == seq[-N_BACK]: 
                    lure = random.choice(letters)
                seq.append(lure)
        return seq

    def start_test(self):
        self.subject_id = self.entry_id.get() 
        self.sequence = self.generate_sequence()
        self.frame.destroy() 
        
        self.stim_label = tk.Label(self.root, text="", font=("Arial", 160, "bold"), bg=BG_COLOR)
        self.stim_label.pack(expand=True)
        self.root.bind("<space>", self.on_press)
        self.run_trial()

    def run_trial(self):
        if self.current_index < len(self.sequence):
            self.stim_label.config(text="", bg=SOFT_GRAY)
            self.root.after(100, self.show_stimulus)
        else:
            self.finalize()

    def show_stimulus(self):
        self.root.configure(bg=BG_COLOR)
        self.stim_label.config(text=self.sequence[self.current_index], bg=BG_COLOR)
        self.trial_start = time.time()
        self.responded = False
        self.root.after(STIM_DURATION, self.end_stimulus)

    def end_stimulus(self):
        if not self.responded: 
            self.log_data(False, 0)
            
        is_target = (self.current_index >= N_BACK and self.sequence[self.current_index] == self.sequence[self.current_index-N_BACK])
        
        if self.current_index >= N_BACK:
            color = SOFT_GREEN if (is_target and self.responded) else SOFT_RED if (is_target and not self.responded or not is_target and self.responded) else BG_COLOR
            self.root.configure(bg=color)
            self.stim_label.config(bg=color)
            
        self.current_index += 1
        self.root.after(ISI_DURATION, self.run_trial)

    def on_press(self, event):
        if not self.responded:
            rt = (time.time() - self.trial_start) * 1000
            self.responded = True
            self.log_data(True, rt)

    def log_data(self, pressed, rt):
        is_target = (self.current_index >= N_BACK and self.sequence[self.current_index] == self.sequence[self.current_index-N_BACK])
        status = "HIT" if (is_target and pressed) else "MISS" if (is_target and not pressed) else "FA" if (not is_target and pressed) else "CR"
        self.results.append({'status': status, 'rt': rt})

    def finalize(self):
        valid = self.results[N_BACK:]
        hits = len([r for r in valid if r['status'] == 'HIT'])
        fa = len([r for r in valid if r['status'] == 'FA'])
        avg_rt = sum([r['rt'] for r in valid if r['status'] == 'HIT']) / hits if hits > 0 else 0
        
        data = {
            "session_id": self.session_id,
            "ID": self.subject_id,
            "Session": self.current_session,
            "Hit_Rate": round(hits/TARGET_COUNT, 2),
            "FA_Rate": round(fa/(TOTAL_TRIALS-N_BACK-TARGET_COUNT), 2),
            "Avg_RT_ms": round(avg_rt, 0),
            "Hits": hits,
            "FalseAlarms": fa
        }
        
        dm.save_to_csv(data)
        self.db.log_nback_results(data)
        
        self.root.configure(bg=BG_COLOR)
        self.stim_label.config(text=f"COMPLETE\n\nHits: {hits}/{TARGET_COUNT}\nFA: {fa}", font=("Arial", 25), bg=BG_COLOR)

if __name__ == "__main__":
    root = tk.Tk()
    app = NeuroSteadyApp(root)
    root.mainloop()