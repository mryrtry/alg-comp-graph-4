import tkinter as tk
from tkinter import ttk
from sphere_renderer import SphereRenderer
from visualization import Visualization

class SphereLightingApp:
    """
    Основной класс приложения, управляющий GUI и координирующий работу
    рендерера сферы и визуализации.
    """
    def __init__(self, root):
        self.root = root
        self.root.title("Расчет яркости на сфере от точечных источников")
        # Словарь для хранения переменных tkinter, связанных с параметрами
        self.params = {
            'W': tk.DoubleVar(value=1000),
            'H': tk.DoubleVar(value=1000),
            'Wres': tk.IntVar(value=400),
            'Hres': tk.IntVar(value=400),
            'xS': tk.DoubleVar(value=0),
            'yS': tk.DoubleVar(value=0),
            'zS': tk.DoubleVar(value=600),
            'radius': tk.DoubleVar(value=200),
            'xO': tk.DoubleVar(value=0),
            'yO': tk.DoubleVar(value=0),
            'zO': tk.DoubleVar(value=2000),
            'ka': tk.DoubleVar(value=0.1),
            'kd': tk.DoubleVar(value=0.7),
            'ks': tk.DoubleVar(value=0.8),
            'n': tk.DoubleVar(value=128),
            'xL1': tk.DoubleVar(value=300),
            'yL1': tk.DoubleVar(value=300),
            'zL1': tk.DoubleVar(value=800),
            'I01': tk.DoubleVar(value=1000),
            'xL2': tk.DoubleVar(value=-300),
            'yL2': tk.DoubleVar(value=-300),
            'zL2': tk.DoubleVar(value=800),
            'I02': tk.DoubleVar(value=500),
        }
        # Создаем экземпляры рендерера и визуализации
        self.renderer = SphereRenderer()
        self.visualizer = Visualization()

        self.setup_ui()

    def setup_ui(self):
        """Создает элементы пользовательского интерфейса."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # --- Фрейм для параметров с прокруткой ---
        params_frame_outer = ttk.LabelFrame(main_frame, text="Параметры расчета", padding="5")
        params_frame_outer.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        # Canvas и Scrollbar
        canvas = tk.Canvas(params_frame_outer, height=400) # Ограничиваем высоту
        scrollbar = ttk.Scrollbar(params_frame_outer, orient="vertical", command=canvas.yview)
        params_frame = ttk.Frame(canvas)

        params_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=params_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # --- Параметры ---
        # Вспомогательная функция для создания строки параметра (слайдер + поле ввода)
        def add_param_row(label_text, var, from_, to_, is_int=False):
            row = params_frame.grid_size()[1] # Получаем текущую строку
            ttk.Label(params_frame, text=label_text).grid(row=row, column=0, sticky=tk.W, pady=2)

            # Слайдер
            slider = ttk.Scale(params_frame, from_=from_, to=to_, variable=var, orient='horizontal')
            slider.grid(row=row, column=1, sticky=(tk.W, tk.E), padx=(5, 0))

            # Поле ввода
            entry = ttk.Entry(params_frame, textvariable=var, width=10)
            entry.grid(row=row, column=2, padx=(5, 0))

            # Функция валидации и привязки к полю ввода
            def validate_entry(event=None):
                try:
                    val = float(var.get())
                    if is_int:
                        val = int(round(val))
                        var.set(val) # Устанавливаем округленное значение обратно в переменную
                    # Ограничение значений
                    if val < from_:
                        var.set(from_)
                    elif val > to_:
                        var.set(to_)
                except (ValueError, tk.TclError):
                    # Если введено не число, возвращаем к предыдущему значению
                    var.set(from_)

            entry.bind("<Return>", validate_entry)
            entry.bind("<FocusOut>", validate_entry)

        # Добавляем параметры в интерфейс
        add_param_row("Ширина экрана W [мм]:", self.params['W'], 100, 10000)
        add_param_row("Высота экрана H [мм]:", self.params['H'], 100, 10000)
        add_param_row("Разрешение X [пикс.]:", self.params['Wres'], 200, 800, is_int=True)
        add_param_row("Разрешение Y [пикс.]:", self.params['Hres'], 200, 800, is_int=True)

        ttk.Label(params_frame, text="--- Параметры сферы ---").grid(row=params_frame.grid_size()[1], column=0, sticky=tk.W, pady=(10, 2))
        add_param_row("X центра сферы [мм]:", self.params['xS'], -10000, 10000)
        add_param_row("Y центра сферы [мм]:", self.params['yS'], -10000, 10000)
        add_param_row("Z центра сферы [мм]:", self.params['zS'], 100, 10000)
        add_param_row("Радиус сферы [мм]:", self.params['radius'], 1, 5000)

        ttk.Label(params_frame, text="--- Параметры наблюдателя ---").grid(row=params_frame.grid_size()[1], column=0, sticky=tk.W, pady=(10, 2))
        add_param_row("X наблюдателя [мм]:", self.params['xO'], -10000, 10000)
        add_param_row("Y наблюдателя [мм]:", self.params['yO'], -10000, 10000)
        add_param_row("Z наблюдателя [мм]:", self.params['zO'], 0, 10000)

        ttk.Label(params_frame, text="--- Параметры материала ---").grid(row=params_frame.grid_size()[1], column=0, sticky=tk.W, pady=(10, 2))
        add_param_row("k_a (фоновый):", self.params['ka'], 0.0, 1.0)
        add_param_row("k_d (диффузный):", self.params['kd'], 0.0, 1.0)
        add_param_row("k_s (бликовый):", self.params['ks'], 0.0, 1.0)
        add_param_row("n (glossiness):", self.params['n'], 1, 512, is_int=True)

        ttk.Label(params_frame, text="--- Источник 1 ---").grid(row=params_frame.grid_size()[1], column=0, sticky=tk.W, pady=(10, 2))
        add_param_row("X источника 1 [мм]:", self.params['xL1'], -10000, 10000)
        add_param_row("Y источника 1 [мм]:", self.params['yL1'], -10000, 10000)
        add_param_row("Z источника 1 [мм]:", self.params['zL1'], 100, 10000)
        add_param_row("I0 источника 1 [Вт/ср]:", self.params['I01'], 0.01, 10000)

        ttk.Label(params_frame, text="--- Источник 2 ---").grid(row=params_frame.grid_size()[1], column=0, sticky=tk.W, pady=(10, 2))
        add_param_row("X источника 2 [мм]:", self.params['xL2'], -10000, 10000)
        add_param_row("Y источника 2 [мм]:", self.params['yL2'], -10000, 10000)
        add_param_row("Z источника 2 [мм]:", self.params['zL2'], 100, 10000)
        add_param_row("I0 источника 2 [Вт/ср]:", self.params['I02'], 0.01, 10000)

        # Кнопка запуска расчета и визуализации
        ttk.Button(params_frame, text="Рассчитать и визуализировать", command=self.render_and_visualize).grid(row=params_frame.grid_size()[1], column=0, columnspan=3, pady=10)

        # --- Размещение Canvas и Scrollbar ---
        canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # --- Фрейм для визуализации ---
        viz_frame = ttk.Frame(main_frame)
        viz_frame.grid(row=0, column=1, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10)
        self.visualizer.setup_canvas(viz_frame)

        # --- Конфигурация весов для растягивания ---
        main_frame.columnconfigure(0, weight=0) # params_frame_outer не растягивается по ширине
        main_frame.columnconfigure(1, weight=1) # viz_frame растягивается
        main_frame.rowconfigure(0, weight=1) # Оба фрейма растягиваются по высоте
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        params_frame.columnconfigure(1, weight=1) # Слайдер растягивается внутри строки параметра
        params_frame_outer.columnconfigure(0, weight=1)
        params_frame_outer.rowconfigure(0, weight=1)

    def render_and_visualize(self):
        try:
            params_values = {k: v.get() for k, v in self.params.items()}

            # Получаем X_mm, Y_mm!
            image_data, brightness_map, sphere_mask, X_mm, Y_mm, params_out = self.renderer.render_sphere(
                **params_values)

            self.visualizer.visualize(image_data, brightness_map, sphere_mask, X_mm, Y_mm, params_out)

            self.renderer.print_statistics(brightness_map, sphere_mask, params_out)

            # Сохраняем как на экране!
            self.visualizer.save_render_as_seen(image_data, X_mm, Y_mm, "sphere_render.png")

        except Exception as e:
            import traceback
            print(f"Ошибка: {e}")
            traceback.print_exc()

if __name__ == "__main__":
    root = tk.Tk()
    app = SphereLightingApp(root)
    root.mainloop()