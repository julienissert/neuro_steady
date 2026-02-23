import matplotlib
# Force l'utilisation du backend compatible Mac avant d'importer pyplot
matplotlib.use('macosx') 

import bitalino
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import sys
from collections import deque

# --- CONFIGURATION ---
macAddress = '/dev/tty.BITalino-46-BB' # <-- VERIFIE CE CHEMIN
acqChannels = [1, 2, 3] 
samplingRate = 1000      
window_seconds = 5       
downsample = 10          

# --- INITIALISATION ---
buffer_size = samplingRate * window_seconds
data_ppg = deque([0] * buffer_size, maxlen=buffer_size)
data_eda = deque([0] * buffer_size, maxlen=buffer_size)
data_pzt = deque([0] * buffer_size, maxlen=buffer_size)

# Calcul de l'axe X une seule fois
x_axis = np.linspace(0, window_seconds, int(buffer_size/downsample))

# Connexion
print(f"Tentative de connexion à {macAddress}...")
try:
    device = bitalino.BITalino(macAddress)
    device.start(samplingRate, acqChannels)
    print("Acquisition démarrée. Regarde la console pour voir les paquets arriver.")
except Exception as e:
    print(f"\nERREUR : {e}")
    sys.exit(1)

# --- MISE EN PLACE GRAPHIQUE ---
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, sharex=True, figsize=(10, 8))
plt.subplots_adjust(hspace=0.4)

# INITIALISATION AVEC DES DONNÉES (Lignes plates au départ)
# On utilise list(data_ppg)[::downsample] pour que la taille corresponde exactement à x_axis
zeros_to_plot = list(data_ppg)[::downsample]

ax1.set_title("PPG (Cœur) - A2")
ax1.set_ylabel("Raw")
# On trace directement les zéros pour que la ligne existe dès le début
line_ppg, = ax1.plot(x_axis, zeros_to_plot, lw=1.5, color='#d62728') 

ax2.set_title("EDA (Stress) - A3")
ax2.set_ylabel("Raw")
line_eda, = ax2.plot(x_axis, zeros_to_plot, lw=1.5, color='#1f77b4')

ax3.set_title("PZT (Respiration) - A4")
ax3.set_ylabel("Raw")
ax3.set_xlabel("Temps (s)")
line_pzt, = ax3.plot(x_axis, zeros_to_plot, lw=1.5, color='#2ca02c')

def update(frame):
    try:
        # On demande combien de données sont prêtes
        n_samples = device.available()
        
        # Si aucune donnée n'est prête, on ne fait rien
        if n_samples == 0:
            return line_ppg, line_eda, line_pzt
            
        # Lecture des données disponibles
        raw_data = device.read(n_samples) 
        
        # DEBUG : Affiche un point dans la console à chaque paquet reçu
        # Si tu ne vois pas de points, c'est que le BITalino n'envoie rien !
        print(".", end="", flush=True) 

    except Exception as e:
        print(f"Erreur Read: {e}")
        return line_ppg, line_eda, line_pzt

    if len(raw_data) > 0:
        # Extraction et mise à jour des buffers
        new_ppg = raw_data[:, -3]
        new_eda = raw_data[:, -2]
        new_pzt = raw_data[:, -1]

        data_ppg.extend(new_ppg)
        data_eda.extend(new_eda)
        data_pzt.extend(new_pzt)

        # Préparation pour affichage (conversion en list + downsampling)
        ppg_plot = list(data_ppg)[::downsample]
        eda_plot = list(data_eda)[::downsample]
        pzt_plot = list(data_pzt)[::downsample]
        
        # Mise à jour des données des courbes
        line_ppg.set_data(x_axis, ppg_plot)
        line_eda.set_data(x_axis, eda_plot)
        line_pzt.set_data(x_axis, pzt_plot)

        # Mise à jour des échelles Y (Auto-scale sur les 1000 derniers points réels)
        # On évite de prendre tout le buffer s'il est encore rempli de zéros au début
        def get_range(data_list):
            recent = data_list[-500:] # Regarde la dernière demi-seconde
            if np.max(recent) == 0 and np.min(recent) == 0: return 0, 1024 # Valeurs par défaut
            return np.min(recent) - 10, np.max(recent) + 10

        y_min, y_max = get_range(ppg_plot)
        ax1.set_ylim(y_min, y_max)
        
        y_min, y_max = get_range(eda_plot)
        ax2.set_ylim(y_min, y_max)
        
        y_min, y_max = get_range(pzt_plot)
        ax3.set_ylim(y_min, y_max)

    return line_ppg, line_eda, line_pzt

# Intervalle un peu plus long pour laisser le temps au Mac de dessiner
ani = animation.FuncAnimation(fig, update, interval=50, blit=False)

try:
    plt.show()
finally:
    print("\nFermeture...")
    device.stop()
    device.close()