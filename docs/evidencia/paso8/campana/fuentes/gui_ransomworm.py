"""Interfaz de escritorio del MVP. Ejecutar: python gui_ransomworm.py."""

import csv
import json
import networkx as nx
import tkinter as tk
from collections import Counter
from tkinter import filedialog, messagebox, ttk

from mvp_ransomworm import RedSimpleMVP
from politicas_red import PERFILES
from escenarios_red import leer_escenario


COLORES = {
    "SANO": "#16a085", "VULNERABLE": "#e5a323", "INFECTADO": "#e45756",
    "CUARENTENA": "#5689df", "BLOQUEADO": "#8e6bbd",
    "LATENTE": "#c084fc", "ELIMINADO": "#64748b",
}


class SimulacionGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("RansomWORM · Simulación de red")
        self.root.geometry("1180x800")
        self.root.minsize(950, 700)
        self.running = False
        self.pending = None
        self.model = None
        self.escenario_path = None
        self.perfil_variable = tk.StringVar(value='escenario')
        self.tick = 0
        self.history = []
        self.variables = {}
        self.speed = tk.IntVar(value=600)
        self.status = tk.StringVar()
        self.counter = tk.StringVar()
        self.defense_status = tk.StringVar()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Propagación de RansomWORM", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(frame, text="MVP · Router y switches de 8 puertos · Un tick representa un ciclo del modelo").pack(anchor="w", pady=(2, 14))
        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        sidebar_container = ttk.Frame(body)
        sidebar_container.pack(side='left', fill='y', padx=(0, 18))
        self.sidebar_canvas = tk.Canvas(sidebar_container, width=265, highlightthickness=0)
        self.sidebar_canvas.pack(side='left', fill='both', expand=True)
        sidebar_scroll = ttk.Scrollbar(sidebar_container, orient='vertical', command=self.sidebar_canvas.yview)
        sidebar_scroll.pack(side='right', fill='y')
        self.sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)
        sidebar = ttk.Frame(self.sidebar_canvas)
        sidebar_window = self.sidebar_canvas.create_window(0, 0, window=sidebar, anchor='nw')
        sidebar.bind('<Configure>', lambda event: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox('all')))
        self.sidebar_canvas.bind('<Configure>', lambda event: self.sidebar_canvas.itemconfigure(sidebar_window, width=event.width))
        settings = ttk.LabelFrame(sidebar, text="Configuración inicial", padding=12)
        settings.pack(fill="x")
        for key, label, default in [
            ("num_nodos", "Equipos de la red didáctica (2–100)", "5"),
            ("seed", "Semilla aleatoria", "42"),
            ("prob_vulnerabilidad", "Vulnerabilidad inicial del resto (0–1)", "0.40"),
            ("prob_infeccion", "Probabilidad de infección (0–1)", "0.60"),
            ("prob_defensa_it", "Observación de contactos (0–1)", "0.20"),
            ("tiempo_t", "Ciclos hasta el bloqueo", "3"),
            ("latencia", "Ticks de latencia", "1"),
            ("presupuesto_descubrimiento", "Consultas por origen/tick", "3"),
            ("presupuesto_intentos", "Intentos por origen/tick", "1"),
            ("preferencia_local", "Preferencia por subred local (0–1)", "0.8"),
        ]:
            ttk.Label(settings, text=label).pack(anchor="w", pady=(5, 2))
            var = tk.StringVar(value=default)
            self.variables[key] = var
            ttk.Entry(settings, textvariable=var, width=30).pack(fill="x")
        ttk.Button(settings, text="Aplicar y reiniciar", command=self.reset).pack(fill="x", pady=(14, 2))
        ttk.Button(settings, text="Abrir escenario JSON", command=self.cargar_escenario).pack(fill="x", pady=2)
        ttk.Button(settings, text="Usar red didáctica", command=self.usar_demo).pack(fill="x", pady=2)
        ttk.Label(settings, text='Política de contactos al reiniciar').pack(anchor='w', pady=(6, 0))
        ttk.Combobox(settings, textvariable=self.perfil_variable,
                     values=('escenario', *PERFILES), state='readonly').pack(fill='x')
        ttk.Label(settings, text="Reiniciar borra el historial actual.", wraplength=220).pack(anchor="w")
        controls = ttk.LabelFrame(sidebar, text="Simulación", padding=12)
        controls.pack(fill="x", pady=12)
        self.play_button = ttk.Button(controls, text="▶ Iniciar", command=self.toggle)
        self.play_button.pack(fill="x")
        self.step_button = ttk.Button(controls, text="Avanzar un tick", command=self.step)
        self.step_button.pack(fill="x", pady=6)
        ttk.Label(controls, text="Intervalo entre ticks (ms)").pack(anchor="w")
        ttk.Scale(controls, from_=100, to=1500, variable=self.speed).pack(fill="x")
        ttk.Button(controls, text="Exportar historial CSV", command=self.export).pack(fill="x", pady=(8, 0))
        ttk.Label(sidebar, text="Red didáctica: computadora1 propagando; computadora2 y 3 vulnerables. El resto sortea vulnerabilidad solo al inicio.\n\nEn JSON se usan sus equipos y estados iniciales. La configuración se aplica al reiniciar.", wraplength=235).pack(anchor="w")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, textvariable=self.counter, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(right, textvariable=self.defense_status).pack(anchor='w')
        legend = ttk.Frame(right)
        legend.pack(fill="x", pady=6)
        for state, color in COLORES.items():
            tk.Label(legend, text="● " + state.title(), fg=color).pack(side="left", padx=(0, 12))
        self.network = tk.Canvas(right, background="#f3f6fa", highlightthickness=0, height=310)
        self.network.pack(fill="both", expand=True)
        self.network.bind("<Configure>", lambda event: self.draw_network())
        ttk.Label(right, text="Resumen visual por equipo (la tabla muestra atributos independientes)").pack(anchor="w", pady=(10, 0))
        self.chart = tk.Canvas(right, background="white", highlightthickness=0, height=145)
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda event: self.draw_chart())
        self.table = ttk.Treeview(right, columns=("pc", "infection", "vulnerable", "isolated", "available", "encrypted", "timer"), show="headings", height=5)
        for column, title in [("pc", "Equipo"), ("infection", "Infección"), ("vulnerable", "Vulnerable"), ("isolated", "Aislado"), ("available", "Disponible"), ("encrypted", "Cifrado"), ("timer", "Ticks desde compromiso")]:
            self.table.heading(column, text=title)
            self.table.column(column, width=105, minwidth=65, anchor="center")
        table_frame = ttk.Frame(right)
        table_frame.pack(fill="x", pady=(8, 0))
        self.table.pack(in_=table_frame, side="left", fill="x", expand=True)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        ttk.Label(frame, textvariable=self.status).pack(anchor="w", pady=(10, 0))
        self.reset()

    def reset(self, usar_parametros_escenario=False):
        try:
            config = {key: (int(var.get()) if key in ("seed", "num_nodos", "tiempo_t", "latencia", "presupuesto_descubrimiento", "presupuesto_intentos")
                            else float(var.get().replace(",", ".")))
                      for key, var in self.variables.items()}
            perfil = self.perfil_variable.get()
            parametros_propagacion = {k: config.pop(k) for k in ('presupuesto_descubrimiento', 'presupuesto_intentos', 'preferencia_local')}
            defensa = None
            if self.escenario_path:
                defensa = leer_escenario(self.escenario_path)['defensa']
                if usar_parametros_escenario:
                    config['prob_defensa_it'] = defensa['prob_observacion']
                else:
                    defensa['prob_observacion'] = config['prob_defensa_it']
            if usar_parametros_escenario and self.escenario_path:
                declarados = leer_escenario(self.escenario_path)['propagacion']
                parametros_propagacion = {k: declarados[k] for k in parametros_propagacion}
            model = RedSimpleMVP(**config, escenario=self.escenario_path,
                                 perfil=None if perfil == 'escenario' else perfil,
                                 propagacion=parametros_propagacion, defensa=defensa)
        except (ValueError, OverflowError, OSError) as error:
            messagebox.showerror("Configuración inválida", str(error), parent=self.root)
            return False
        self.pause()
        self.model = model
        self.config = config
        self.config.update(parametros_propagacion)
        self.variables['prob_defensa_it'].set(str(model.defensor.config['prob_observacion']))
        for clave, valor in parametros_propagacion.items():
            self.variables[clave].set(str(valor))
        self.config['num_nodos'] = model.num_nodos
        self.config['escenario'] = str(self.escenario_path) if self.escenario_path else 'demo'
        self.config['perfil'] = model.politica.get('nombre', 'personalizada')
        self.variables['num_nodos'].set(str(model.num_nodos))
        self.tick = 0
        self.history = []
        self.record()
        self.status.set(f"Escenario {model.G.graph['escenario']['id']}: {model.num_nodos} equipos. Política: {self.config['perfil']}.")
        return True

    def cargar_escenario(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[('Escenario JSON', '*.json')])
        if path:
            anterior = self.escenario_path
            self.escenario_path = path
            if not self.reset(usar_parametros_escenario=True):
                self.escenario_path = anterior

    def usar_demo(self):
        anterior = self.escenario_path
        self.escenario_path = None
        if not self.reset():
            self.escenario_path = anterior

    def pause(self):
        self.running = False
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None
        self.play_button.configure(text="▶ Iniciar")
        self.step_button.configure(state="normal")

    def toggle(self):
        if self.running:
            self.pause()
            self.status.set("Simulación pausada.")
        else:
            self.running = True
            self.play_button.configure(text="⏸ Pausar")
            self.step_button.configure(state="disabled")
            self.loop()

    def loop(self):
        self.pending = None
        if self.running:
            self.step()
            if self.running:
                self.pending = self.root.after(max(100, int(self.speed.get())), self.loop)

    def step(self):
        self.model.step()
        self.tick += 1
        self.record()
        if not self.model.hay_actividad_pendiente:
            self.pause()
            self.status.set("Sin actividad prevista: pausa automática. Puede quedar infección aislada o cifrada; no implica limpieza.")
        else:
            self.status.set("Simulación en ejecución." if self.running else "Se avanzó un tick.")

    def record(self):
        counts = Counter(a.state for a in self.model.agents)
        self.history.append({"tick": self.tick, **{s: counts[s] for s in COLORES}})
        trabajo = self.model.actividad.instantanea()["metricas"]
        d = self.model.defensor
        self.defense_status.set(f"Defensor: {d.config['prioridad']} · Cola {len(d.cola)} · "
                                f"Alertas {len(d.alertas)} · Capacidad {d.config['capacidad']}/tick")
        self.counter.set(f"Trabajo {trabajo['solicitudes_completadas']}/{trabajo['solicitudes_generadas']} ? Tick {self.tick} · {self.model.num_nodos} equipos · {sum(a.tiene_infeccion for a in self.model.agents)} con infección · {sum(a.cifrado for a in self.model.agents)} cifrados")
        self.table.delete(*self.table.get_children())
        for agent in sorted(self.model.agents, key=lambda a: a.pos):
            self.table.insert("", "end", values=(agent.pos, agent.infeccion, agent.vulnerabilidades['worm'], agent.aislado, agent.disponible, agent.cifrado, agent.infection_timer))
        self.draw_network()
        self.draw_chart()

    def draw_network(self):
        if self.model is None:
            return
        canvas = self.network
        canvas.delete("all")
        w, h = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 240)
        grafo = self.model.defensor.red_efectiva()
        layout = nx.spring_layout(grafo, seed=42)
        points = {nombre: (55 + (float(pos[0]) + 1) * (w - 110) / 2,
                           35 + (float(pos[1]) + 1) * (h - 85) / 2)
                  for nombre, pos in layout.items()}
        for origen, destino, datos in grafo.edges(data=True):
            x1, y1 = points[origen]
            x2, y2 = points[destino]
            activo = (datos.get("activo", True) and grafo.nodes[origen].get("activo", True)
                      and grafo.nodes[destino].get("activo", True))
            canvas.create_line(x1, y1, x2, y2, fill="#c6d1e0" if activo else "#e45756",
                               dash=() if activo else (4, 3))
            if self.model.num_nodos <= 20:
                for nombre, otro in ((origen, destino), (destino, origen)):
                    puerto = datos.get("puertos", {}).get(nombre)
                    if puerto is not None:
                        x, y = points[nombre]
                        ox, oy = points[otro]
                        canvas.create_text(x * .7 + ox * .3, y * .7 + oy * .3,
                                           text=str(puerto), fill="#64748b")
        for nombre, datos in grafo.nodes(data=True):
            x, y = points[nombre]
            dispositivo = datos.get("dispositivo")
            tag = f"nodo_{nombre}"
            if datos["tipo"] == "computadora":
                size = 17 if self.model.num_nodos <= 20 else 7
                canvas.create_oval(x-size, y-size, x+size, y+size,
                                   fill=COLORES[dispositivo.state], outline="white", tags=tag)
                detalle = f"{nombre} | Rol: {dispositivo.rol} | Servicios: {sorted(dispositivo.servicios)} | Departamento: {dispositivo.departamento} | VLAN: {dispositivo.vlan} | Infección: {dispositivo.infeccion} | Aislado: {dispositivo.aislado} | Disponible: {dispositivo.disponible} | Cifrado: {dispositivo.cifrado} | IP: {dispositivo.ip} | Mascara: {dispositivo.mascara} | Gateway: {dispositivo.gateway}"
            else:
                activo = datos.get("activo", True)
                color = ("#2563a6" if datos["tipo"] == "router" else "#23364d") if activo else "#94a3b8"
                if datos["tipo"] == "router":
                    canvas.create_oval(x-23, y-23, x+23, y+23,
                                       fill=color, outline="#163858", width=2, tags=tag)
                    # Cuatro flechas radiales: símbolo de enrutamiento.
                    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        canvas.create_line(x+dx*5, y+dy*5, x+dx*15, y+dy*15,
                                           arrow="last", arrowshape=(5, 6, 3),
                                           fill="white", width=2, tags=tag)
                else:
                    canvas.create_rectangle(x-24, y-20, x+24, y+20,
                                            fill=color, outline="#163858", width=2, tags=tag)
                    # Ocho puertos visibles en el frente del switch.
                    for fila in range(2):
                        for columna in range(4):
                            px, py = x-17+columna*9, y-9+fila*11
                            canvas.create_rectangle(px, py, px+6, py+6,
                                                    fill="#a8d8ed", outline="", tags=tag)
                canvas.create_text(x, y+34, text=nombre, fill="#23364d", tags=tag)
                detalle = f"{nombre} | Puertos: {dispositivo.estado_puertos()}"
            if datos["tipo"] == "computadora" and self.model.num_nodos <= 20:
                canvas.create_text(x, y+26, text=nombre, fill="#23364d", tags=tag)
            canvas.tag_bind(tag, "<Button-1>", lambda event, texto=detalle: self.status.set(texto))

    def draw_chart(self):
        canvas = self.chart
        canvas.delete("all")
        if not self.history:
            return
        w, h = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 120)
        left, top, bottom = 38, 12, h - 25
        canvas.create_line(left, top, left, bottom, w - 15, bottom, fill="#a3afbf")
        canvas.create_text(left-8, top, text=str(self.model.num_nodos), anchor="e")
        canvas.create_text(left-8, bottom, text="0", anchor="e")
        canvas.create_text(left, h-10, text="0")
        canvas.create_text(w-20, h-10, text=str(self.tick))
        for state, color in COLORES.items():
            points = [(left + row["tick"] / max(1, self.tick) * (w-left-20),
                       bottom - row[state] / self.model.num_nodos * (bottom-top)) for row in self.history]
            if len(points) > 1:
                canvas.create_line(*[v for point in points for v in point], fill=color, width=2)
            else:
                x, y = points[0]
                canvas.create_oval(x-2, y-2, x+2, y+2, fill=color, outline=color)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv", initialfile="ransomworm_historial.csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                fields = ["version_modelo", "tick", *COLORES, *self.config, "equipos_json", "politica_json", "propagacion_json", "conocimiento_json", "actividad_json", "config_actividad_json", "defensa_json", "auditoria_defensa_json"]
                writer = csv.DictWriter(output, fieldnames=fields)
                writer.writeheader()
                writer.writerows({"version_modelo": self.model.VERSION, **row, **self.config,
                                  "equipos_json": json.dumps(self.model.historia[row['tick']]['equipos'], ensure_ascii=False),
                                  "politica_json": json.dumps(self.model.politica, ensure_ascii=False),
                                  "propagacion_json": json.dumps(self.model.propagador.config, ensure_ascii=False),
                                  "conocimiento_json": json.dumps(self.model.historia[row['tick']]['conocimiento'], ensure_ascii=False),
                                  "actividad_json": json.dumps(self.model.historia[row['tick']]['actividad'], ensure_ascii=False),
                                  "config_actividad_json": json.dumps(self.model.actividad.config, ensure_ascii=False),
                                  "defensa_json": json.dumps(self.model.historia[row['tick']]['defensa'], ensure_ascii=False),
                                  "auditoria_defensa_json": json.dumps(self.model.historia[row['tick']]['auditoria_defensa'], ensure_ascii=False)}
                                 for row in self.history)
        except OSError as error:
            messagebox.showerror("No se pudo exportar", str(error), parent=self.root)
            return
        self.status.set(f"Historial exportado: {path}")

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    SimulacionGUI(root)
    root.mainloop()
