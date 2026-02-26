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

        for i, ax in enumerate(self.axs):
            ax.set_xlim(0, self.BUFFER_SIZE)
            if i == 1:  # Index 1 correspond à l'EDA
                # FIXE : L'EDA reste entre 0 et 1000 (ou ajuste selon tes besoins)
                ax.set_ylim(0, 1000)
                ax.set_autoscale_on(False)
            else:
                # DYNAMIQUE : Pour PPG et PZT
                ax.set_autoscale_on(True) 

    def update_axis(self, ax, buffer):
        """Ajuste dynamiquement les limites Y d'un axe avec une marge de 10%."""
        if len(buffer) > 0:
            ymin = min(buffer)
            ymax = max(buffer)
            margin = (ymax - ymin) * 0.1 if ymax != ymin else 1.0
            ax.set_ylim(ymin - margin, ymax + margin)

    def update(self, frame):
        while not self.data_queue.empty():
            data = self.data_queue.get()
            self.ppg_buffer.extend(data.get("ppg", []))
            self.eda_buffer.extend(data.get("eda", []))
            self.pzt_buffer.extend(data.get("pzt", []))

        # 1. Mise à jour PPG (Dynamique)
        if len(self.ppg_buffer) > 0:
            self.line_ppg.set_data(range(len(self.ppg_buffer)), list(self.ppg_buffer))
            self.update_axis(self.axs[0], self.ppg_buffer)

        # 2. Mise à jour EDA (Échelle FIXE)
        if len(self.eda_buffer) > 0:
            self.line_eda.set_data(range(len(self.eda_buffer)), list(self.eda_buffer))
            # On n'appelle PAS update_axis ici, donc l'échelle reste à (0, 1000)

        # 3. Mise à jour PZT (Dynamique)
        if len(self.pzt_buffer) > 0:
            self.line_pzt.set_data(range(len(self.pzt_buffer)), list(self.pzt_buffer))
            self.update_axis(self.axs[2], self.pzt_buffer)

        return self.line_ppg, self.line_eda, self.line_pzt

    def start(self):
        self.ani = animation.FuncAnimation(
            self.fig, 
            self.update, 
            interval=100, 
            cache_frame_data=False,
            blit=False 
        )
        plt.tight_layout()
        plt.show()