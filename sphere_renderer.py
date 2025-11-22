import numpy as np

class SphereRenderer:
    """
    Рендерер освещённости на сфере с поддержкой нескольких точечных источников,
    фона, диффузного и зеркального отражения (модель Фонга).
    Все расчёты — в СИ (метры, Вт/ср). Ввод и вывод — в миллиметрах.
    """

    def render_sphere(self, W, H, Wres, Hres, xS, yS, zS, radius, xO, yO, zO,
                      ka, kd, ks, n, xL1, yL1, zL1, I01, xL2, yL2, zL2, I02):
        """
        Рендерит карту яркости сферы на экране.

        Параметры (все длины — в мм, I0 — в Вт/ср):
            W, H: размеры экрана (мм)
            Wres, Hres: разрешение (пиксели)
            xS, yS, zS: центр сферы (мм)
            radius: радиус сферы (мм)
            xO, yO, zO: положение наблюдателя (мм)
            ka, kd, ks: коэффициенты материала (0–1)
            n: степень зеркального отражения (glossiness)
            xL1/yL1/zL1/I01, xL2/yL2/zL2/I02: источники света

        Возвращает:
            image_data: uint8 изображение (0–255)
            brightness: карта яркости (условные единицы)
            sphere_mask: булев массив — где сфера видна
            X_mm, Y_mm: координаты экрана в мм
            params_out: параметры (в мм)
        """
        # --- Перевод из мм в метры ---
        to_m = lambda x: x / 1000.0
        W_m, H_m = to_m(W), to_m(H)
        xS_m, yS_m, zS_m = to_m(xS), to_m(yS), to_m(zS)
        radius_m = to_m(radius)
        xO_m, yO_m, zO_m = to_m(xO), to_m(yO), to_m(zO)
        xL1_m, yL1_m, zL1_m = to_m(xL1), to_m(yL1), to_m(zL1)
        xL2_m, yL2_m, zL2_m = to_m(xL2), to_m(yL2), to_m(zL2)

        # --- Сетка экрана (Z = 0) в метрах ---
        x_screen = np.linspace(-W_m / 2, W_m / 2, Wres)
        y_screen = np.linspace(-H_m / 2, H_m / 2, Hres)
        X_screen, Y_screen = np.meshgrid(x_screen, y_screen)  # (Hres, Wres)

        # --- Геометрия ---
        center = np.array([xS_m, yS_m, zS_m])
        observer = np.array([xO_m, yO_m, zO_m])

        # --- Источники света ---
        sources = []
        if I01 > 0:
            sources.append({'pos': np.array([xL1_m, yL1_m, zL1_m]), 'I0': float(I01)})
        if I02 > 0:
            sources.append({'pos': np.array([xL2_m, yL2_m, zL2_m]), 'I0': float(I02)})

        # --- Лучи от наблюдателя к пикселям (Z_экрана = 0) ---
        dx = X_screen - xO_m
        dy = Y_screen - yO_m
        dz = np.full_like(dx, -zO_m)  # Z_пикселя = 0 → dz = 0 - zO = -zO
        ray_dirs = np.stack([dx, dy, dz], axis=-1)  # (Hres, Wres, 3)

        # --- Пересечение луча со сферой: |O + t*D - C|² = R² ---
        O_minus_C = observer - center  # (3,)
        O_minus_C = O_minus_C[None, None, :]  # (1, 1, 3)

        D = ray_dirs
        a = np.sum(D * D, axis=-1)
        b = 2 * np.sum(D * O_minus_C, axis=-1)
        c = np.sum(O_minus_C * O_minus_C, axis=-1) - radius_m ** 2

        discriminant = b * b - 4 * a * c
        sphere_mask = discriminant >= 0
        brightness = np.zeros((Hres, Wres))

        if np.any(sphere_mask):
            # Решаем квадратное уравнение
            a_v = a[sphere_mask]
            b_v = b[sphere_mask]
            disc_v = discriminant[sphere_mask]

            sqrt_disc = np.sqrt(disc_v)
            t1 = (-b_v - sqrt_disc) / (2 * a_v)
            t2 = (-b_v + sqrt_disc) / (2 * a_v)

            # Выбираем ближайшее положительное пересечение
            t = np.full_like(t1, np.inf)
            valid_t1 = t1 > 1e-6
            valid_t2 = (~valid_t1) & (t2 > 1e-6)
            t[valid_t1] = t1[valid_t1]
            t[valid_t2] = t2[valid_t2]

            has_intersection = t != np.inf
            if not np.any(has_intersection):
                sphere_mask[:] = False
            else:
                # Обновляем маску: только видимые точки
                full_mask = np.zeros_like(sphere_mask, dtype=bool)
                full_mask[sphere_mask] = has_intersection
                sphere_mask = full_mask

                t_final = t[has_intersection]
                D_valid = D[sphere_mask]
                P = observer + t_final[:, None] * D_valid  # (N, 3)

                # Нормаль к сфере
                N = P - center
                N_norm = np.linalg.norm(N, axis=1, keepdims=True)
                N = N / N_norm

                # Фоновое освещение
                I_ambient = ka

                # Диффузное и зеркальное
                I_diffuse = np.zeros(P.shape[0])
                I_specular = np.zeros(P.shape[0])

                for src in sources:
                    # Вектор к источнику
                    L_vec = src['pos'] - P
                    dist_sq = np.sum(L_vec ** 2, axis=1)
                    dist = np.sqrt(dist_sq)
                    L = L_vec / dist[:, None]

                    # Вектор к наблюдателю
                    V_vec = observer - P
                    V = V_vec / np.linalg.norm(V_vec, axis=1, keepdims=True)

                    # Полуотражающий вектор
                    H = L + V
                    H_norm = np.linalg.norm(H, axis=1, keepdims=True)
                    H = np.divide(H, H_norm, where=H_norm > 0, out=np.zeros_like(H))

                    # Скалярные произведения
                    N_dot_L = np.clip(np.sum(N * L, axis=1), 0.0, None)
                    N_dot_H = np.clip(np.sum(N * H, axis=1), 0.0, None)

                    # Накопление компонент с затуханием 1/r²
                    I_diffuse += kd * src['I0'] * N_dot_L / dist_sq
                    I_specular += ks * src['I0'] * (N_dot_H ** n) / dist_sq

                total = I_ambient + I_diffuse + I_specular
                brightness[sphere_mask] = total

        # --- Подготовка изображения для отображения ---
        image_data = np.zeros((Hres, Wres), dtype=np.uint8)
        valid_brightness = brightness[sphere_mask]

        if valid_brightness.size > 0:
            b_min, b_max = valid_brightness.min(), valid_brightness.max()
            if b_max > b_min:
                normalized = (brightness - b_min) / (b_max - b_min)
            else:
                normalized = np.zeros_like(brightness)
            image_data = np.clip(normalized * 255, 0, 255).astype(np.uint8)
            image_data[~sphere_mask] = 0

        # --- Возврат координат в мм для визуализации ---
        X_mm = X_screen * 1000.0
        Y_mm = Y_screen * 1000.0

        params_out = {
            'W': W, 'H': H, 'Wres': Wres, 'Hres': Hres,
            'xS': xS, 'yS': yS, 'zS': zS, 'radius': radius,
            'xO': xO, 'yO': yO, 'zO': zO,
            'ka': ka, 'kd': kd, 'ks': ks, 'n': n,
            'xL1': xL1, 'yL1': yL1, 'zL1': zL1, 'I01': I01,
            'xL2': xL2, 'yL2': yL2, 'zL2': zL2, 'I02': I02
        }

        return image_data, brightness, sphere_mask, X_mm, Y_mm, params_out

    def print_statistics(self, brightness_map, sphere_mask, params):
        """Выводит статистику по освещённости в Вт/м²."""
        valid = brightness_map[sphere_mask]
        if valid.size == 0:
            print("Сфера не видна на экране.")
            return

        print("\n" + "=" * 60)
        print("Освещённость на поверхности сферы (Вт/м²):")
        print(f"Максимальная: {valid.max():.6e}")
        print(f"Минимальная:  {valid.min():.6e}")
        print(f"Средняя:       {valid.mean():.6e}")
        print("=" * 60)