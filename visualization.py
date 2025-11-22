import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np

class Visualization:
    def __init__(self):
        self.fig = None
        self.canvas = None

    def setup_canvas(self, parent_frame):
        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def visualize(self, image_data, brightness_map, sphere_mask, X_mm, Y_mm, params):
        if self.fig is None:
            raise RuntimeError("Canvas не инициализирован.")

        self.fig.clear()
        ax = self.fig.add_subplot(111)

        extent = [X_mm.min(), X_mm.max(), Y_mm.min(), Y_mm.max()]
        ax.imshow(image_data, cmap='gray', extent=extent, origin='lower')
        ax.plot(params['xS'], params['yS'], 'ro', markersize=5, label='Центр сферы')
        ax.plot(params['xL1'], params['yL1'], 'bx', markersize=6, label='Источник 1')
        if params['I02'] > 0:
            ax.plot(params['xL2'], params['yL2'], 'gx', markersize=6, label='Источник 2')

        ax.set_title('Карта яркости на сфере')
        ax.set_xlabel('X [мм]')
        ax.set_ylabel('Y [мм]')
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.6)

        self.fig.tight_layout()
        self.canvas.draw()

    def save_render_as_seen(self, image_data, X_mm, Y_mm, filename='sphere_render.png', dpi=150):
        """Сохраняет ТОЛЬКО изображение, как оно выглядит на экране, без осей."""
        x_min, x_max = X_mm.min(), X_mm.max()
        y_min, y_max = Y_mm.min(), Y_mm.max()
        aspect = (x_max - x_min) / (y_max - y_min)

        # Размер фигуры в дюймах для правильного соотношения
        height_inch = 6
        width_inch = height_inch * aspect

        fig = plt.figure(figsize=(width_inch, height_inch), dpi=dpi)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()

        ax.imshow(
            image_data,
            cmap='gray',
            extent=[x_min, x_max, y_min, y_max],
            origin='lower',
            aspect='auto'
        )

        fig.savefig(
            filename,
            dpi=dpi,
            bbox_inches='tight',
            pad_inches=0,
            facecolor='white'
        )
        plt.close(fig)
        print(f"Рендер сохранён как '{filename}'")