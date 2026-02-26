import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np

class RealTimePlotter:
    def __init__(self, data_queue):
        self.data_queue = data_queue
        
        self.BUFFER_SIZE = 1000
        self.ppg_buffer = deque(maxlen=self.BUFFER_SIZE)
        self.eda_buffer = deque(maxlen=self.BUFFER_SIZE)
        self.pzt_buffer = deque(maxlen=self.BUFFER_SIZE)

        self.fig, self.axs = plt.subplots(3, 1, figsize=(10, 8))
        
        self.line_ppg, = self.axs[0].plot([], [], color='red')
        self.line_eda, = self.axs[1].plot([], [], color='blue')
        self.line_pzt, = self.axs[2].plot([], [], color='green')

        self.axs[0].set_title("PPG (Rythme cardiaque)")
        self.axs[1].set_title("EDA (Activité électrodermale)")
        self.axs[2].set_title("PZT (Respiration)")

        for ax in self.axs:
            ax.set_xlim(0, self.BUFFER_SIZE)
            # On retire le ylim(0, 800) fixe pour laisser l'auto-ajustement
            ax.set_autoscale_on(True) 

    def update_axis(self, ax, buffer):
        """Ajuste dynamiquement les limites Y d'un axe avec une marge de 10%."""
        if len(buffer) > 0:
            ymin = min(buffer)
            ymax = max(buffer)
            # Ajout d'une petite marge pour la visibilité
            margin = (ymax - ymin) * 0.1 if ymax != ymin else 1.0
            ax.set_ylim(ymin - margin, ymax + margin)

    def update(self, frame):
        while not self.data_queue.empty():
            data = self.data_queue.get()
            # On s'assure que data est bien une liste avant d'étendre
            self.ppg_buffer.extend(data.get("ppg", []))
            self.eda_buffer.extend(data.get("eda", []))
            self.pzt_buffer.extend(data.get("pzt", []))

        # Mise à jour des données des lignes
        for line, buffer, ax in zip(
            [self.line_ppg, self.line_eda, self.line_pzt],
            [self.ppg_buffer, self.eda_buffer, self.pzt_buffer],
            self.axs
        ):
            if len(buffer) > 0:
                line.set_data(range(len(buffer)), list(buffer))
                # Ajustement automatique de l'échelle Y
                self.update_axis(ax, buffer)

        return self.line_ppg, self.line_eda, self.line_pzt

    def start(self):
        self.ani = animation.FuncAnimation(
            self.fig, 
            self.update, 
            interval=100, 
            cache_frame_data=False,
            blit=False  # On désactive blit pour permettre la mise à jour des axes
        )
        plt.tight_layout()
        plt.show()