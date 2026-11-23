"""Interfaz de escritorio del MVP. Ejecutar: python gui_ransomworm.py."""

import csv
import networkx as nx
import tkinter as tk
from collections import Counter
from tkinter import filedialog, messagebox, ttk

from mvp_ransomworm import RedSimpleMVP


COLORES = {
    "SANO": "#16a085", "VULNERABLE": "#e5a323", "INFECTADO": "#e45756",
    "CUARENTENA": "#5689df", "BLOQUEADO": "#8e6bbd",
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
        self.tick = 0
        self.history = []
        self.variables = {}
        self.speed = tk.IntVar(value=600)
        self.status = tk.StringVar()
        self.counter = tk.StringVar()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Propagación de RansomWORM", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(frame, text="MVP · Router y switches de 8 puertos · Un tick representa un ciclo del modelo").pack(anchor="w", pady=(2, 14))
        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        sidebar = ttk.Frame(body, width=245)
        sidebar.pack(side="left", fill="y", padx=(0, 18))
        settings = ttk.LabelFrame(sidebar, text="Configuración inicial", padding=12)
        settings.pack(fill="x")
        for key, label, default in [
            ("num_nodos", "Cantidad de equipos (3–100)", "5"),
            ("seed", "Semilla aleatoria", "42"),
            ("prob_vulnerabilidad", "Probabilidad de vulnerabilidad (0–1)", "0.40"),
            ("prob_infeccion", "Probabilidad de infección (0–1)", "0.60"),
            ("prob_defensa_it", "Probabilidad de defensa (0–1)", "0.20"),
            ("tiempo_t", "Ciclos hasta el bloqueo", "3"),
        ]:
            ttk.Label(settings, text=label).pack(anchor="w", pady=(5, 2))
            var = tk.StringVar(value=default)
            self.variables[key] = var
            ttk.Entry(settings, textvariable=var, width=30).pack(fill="x")
        ttk.Button(settings, text="Aplicar y reiniciar", command=self.reset).pack(fill="x", pady=(14, 2))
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
        ttk.Label(sidebar, text="Inicio: PC-0 infectada, PC-1 y PC-2 vulnerables; el resto sano.\n\nLa configuración se aplica al reiniciar.", wraplength=235).pack(anchor="w")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, textvariable=self.counter, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        legend = ttk.Frame(right)
        legend.pack(fill="x", pady=6)
        for state, color in COLORES.items():
            tk.Label(legend, text="● " + state.title(), fg=color).pack(side="left", padx=(0, 12))
        self.network = tk.Canvas(right, background="#f3f6fa", highlightthickness=0, height=310)
        self.network.pack(fill="both", expand=True)
        self.network.bind("<Configure>", lambda event: self.draw_network())
        ttk.Label(right, text="Equipos por estado a lo largo del tiempo").pack(anchor="w", pady=(10, 0))
        self.chart = tk.Canvas(right, background="white", highlightthickness=0, height=145)
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda event: self.draw_chart())
        self.table = ttk.Treeview(right, columns=("pc", "state", "timer"), show="headings", height=5)
        for column, title in [("pc", "Equipo"), ("state", "Estado"), ("timer", "Ciclos infectado")]:
            self.table.heading(column, text=title)
            self.table.column(column, width=130, anchor="center")
        table_frame = ttk.Frame(right)
        table_frame.pack(fill="x", pady=(8, 0))
        self.table.pack(in_=table_frame, side="left", fill="x", expand=True)
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        ttk.Label(frame, textvariable=self.status).pack(anchor="w", pady=(10, 0))
        self.reset()

    def reset(self):
        try:
            config = {key: (int(var.get()) if key in ("seed", "num_nodos", "tiempo_t")
                            else float(var.get().replace(",", ".")))
                      for key, var in self.variables.items()}
            model = RedSimpleMVP(**config)
        except (ValueError, OverflowError) as error:
            messagebox.showerror("Configuración inválida", str(error), parent=self.root)
            return
        self.pause()
        self.model = model
        self.config = config
        self.tick = 0
        self.history = []
        self.record()
        self.status.set("Configuración aplicada. Lista para iniciar.")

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
        if not any(a.state == "INFECTADO" for a in self.model.agents):
            self.pause()
            self.status.set("Sin equipos infectados: propagación detenida. Podés seguir avanzando o reiniciar.")
        else:
            self.status.set("Simulación en ejecución." if self.running else "Se avanzó un tick.")

    def record(self):
        counts = Counter(a.state for a in self.model.agents)
        self.history.append({"tick": self.tick, **{s: counts[s] for s in COLORES}})
        self.counter.set(f"Tick {self.tick}   ·   {self.model.num_nodos} equipos   ·   {counts['INFECTADO']} infectados   ·   {counts['BLOQUEADO']} bloqueados")
        self.table.delete(*self.table.get_children())
        for agent in sorted(self.model.agents, key=lambda a: a.pos):
            self.table.insert("", "end", values=(f"PC-{agent.pos}", agent.state, agent.infection_timer))
        self.draw_network()
        self.draw_chart()

    def draw_network(self):
        if self.model is None:
            return
        canvas = self.network
        canvas.delete("all")
        w, h = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 240)
        grafo = self.model.G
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
                detalle = f"{nombre} | {dispositivo.state} | IP: {dispositivo.ip} | Mascara: {dispositivo.mascara} | Gateway: {dispositivo.gateway}"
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
                fields = ["tick", *COLORES, *self.config]
                writer = csv.DictWriter(output, fieldnames=fields)
                writer.writeheader()
                writer.writerows({**row, **self.config} for row in self.history)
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
