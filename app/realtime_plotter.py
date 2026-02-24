#realtime_plotter.py
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque

class RealTimePlotter:
    def __init__(self, data_queue):
        self.data_queue = data_queue
        
        self.BUFFER_SIZE = 1000
        self.ppg_buffer = deque(maxlen=self.BUFFER_SIZE)
        self.eda_buffer = deque(maxlen=self.BUFFER_SIZE)
        self.pzt_buffer = deque(maxlen=self.BUFFER_SIZE)

        self.fig, self.axs = plt.subplots(3, 1, figsize=(10, 8))
        
        self.line_ppg, = self.axs[0].plot([], [])
        self.line_eda, = self.axs[1].plot([], [])
        self.line_pzt, = self.axs[2].plot([], [])

        self.axs[0].set_title("PPG")
        self.axs[1].set_title("EDA")
        self.axs[2].set_title("PZT")

        for ax in self.axs:
            ax.set_xlim(0, self.BUFFER_SIZE)
            ax.set_ylim(0, 800)

    def update(self, frame):
        while not self.data_queue.empty():
            data = self.data_queue.get()
            self.ppg_buffer.extend(data["ppg"])
            self.eda_buffer.extend(data["eda"])
            self.pzt_buffer.extend(data["pzt"])

        self.line_ppg.set_data(range(len(self.ppg_buffer)), self.ppg_buffer)
        self.line_eda.set_data(range(len(self.eda_buffer)), self.eda_buffer)
        self.line_pzt.set_data(range(len(self.pzt_buffer)), self.pzt_buffer)

        return self.line_ppg, self.line_eda, self.line_pzt

    def start(self):
        # --- CORRECTION ICI : Ajout de cache_frame_data=False ---
        self.ani = animation.FuncAnimation(
            self.fig, 
            self.update, 
            interval=100, 
            cache_frame_data=False
        )
        plt.tight_layout()
        plt.show()