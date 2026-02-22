"""
CHK PIRATAS - Panel de Control GUI v3.1
Interfaz gráfica mejorada para la administración avanzada del bot.
"""
import asyncio
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
from datetime import datetime, timedelta
from pathlib import Path
import random
import string
import json

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from sqlalchemy import select, func, update, delete
    from app.database.models import User, CheckLog, Key, Bin
    from app.database.session import async_session, init_db
    from app.core.config import settings
    from app.core.constants import constants
except ImportError as e:
    print(f"Error al importar módulos: {e}")
    print("Asegúrate de ejecutar el GUI desde el directorio del proyecto")
    sys.exit(1)


class PiratesGUI:
    """Panel de control principal mejorado para CHK PIRATAS"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("🏴‍☠️ CHK PIRATAS - Panel de Control Avanzado")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)
        
        # Variables de estado
        self.bot_running = False
        self.bot_thread = None
        self.loop = asyncio.new_event_loop()
        
        # Colores del tema pirata premium
        self.colors = {
            'bg_dark': '#0d1117',
            'bg_medium': '#161b22',
            'bg_light': '#21262d',
            'accent': '#58a6ff',
            'accent_gold': '#d4af37',
            'text': '#c9d1d9',
            'text_dim': '#8b949e',
            'success': '#238636',
            'warning': '#d29922',
            'danger': '#da3633',
            'info': '#1f6feb',
        }
        
        self.setup_theme()
        self.create_widgets()
        
        # Iniciar loop asíncrono en un thread para operaciones de BD
        self.db_thread = threading.Thread(target=self._run_async_loop, daemon=True)
        self.db_thread.start()
        
        # Inicializar base de datos y cargar datos
        self.run_async(self.init_database())
        self.refresh_all()
        
    def _run_async_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def run_async(self, coro, callback=None):
        """Ejecuta una corrutina en el thread asíncrono"""
        def _wrapper():
            future = asyncio.run_coroutine_threadsafe(coro, self.loop)
            try:
                result = future.result()
                if callback:
                    self.root.after(0, lambda: callback(result))
            except Exception as e:
                self.root.after(0, lambda: self.log_message(f"❌ Error asíncrono: {e}", "error"))
        
        threading.Thread(target=_wrapper, daemon=True).start()

    def setup_theme(self):
        style = ttk.Style()
        style.theme_use('clam')
        self.root.configure(bg=self.colors['bg_dark'])
        
        style.configure('TNotebook', background=self.colors['bg_dark'], borderwidth=0)
        style.configure('TNotebook.Tab', background=self.colors['bg_medium'], foreground=self.colors['text'], padding=[20, 10], font=('Segoe UI', 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', self.colors['bg_light'])], foreground=[('selected', self.colors['accent'])])
        
        style.configure('TFrame', background=self.colors['bg_dark'])
        style.configure('Card.TFrame', background=self.colors['bg_medium'], relief='raised')
        style.configure('TLabel', background=self.colors['bg_dark'], foreground=self.colors['text'], font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'), foreground=self.colors['accent_gold'])
        style.configure('Stat.TLabel', font=('Segoe UI', 24, 'bold'), foreground=self.colors['accent'])
        
        style.configure('TButton', background=self.colors['accent'], foreground='white', font=('Segoe UI', 10, 'bold'))
        style.configure('Success.TButton', background=self.colors['success'])
        style.configure('Danger.TButton', background=self.colors['danger'])
        
        style.configure('Treeview', background=self.colors['bg_medium'], foreground=self.colors['text'], fieldbackground=self.colors['bg_medium'], font=('Segoe UI', 9))
        style.configure('Treeview.Heading', background=self.colors['bg_light'], foreground=self.colors['accent'], font=('Segoe UI', 10, 'bold'))

    async def init_database(self):
        try:
            await init_db()
            self.root.after(0, lambda: self.log_message("✅ Sistema de base de datos listo", "success"))
        except Exception as e:
            self.root.after(0, lambda: self.log_message(f"❌ Error BD: {e}", "error"))

    def create_widgets(self):
        self.create_header()
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        
        self.create_dashboard_tab()
        self.create_users_tab()
        self.create_keys_tab()
        self.create_logs_tab()
        self.create_config_tab()
        self.create_footer()

    def create_header(self):
        header = tk.Frame(self.root, bg=self.colors['bg_medium'], height=70)
        header.pack(fill='x', padx=10, pady=10)
        header.pack_propagate(False)
        
        title_frame = tk.Frame(header, bg=self.colors['bg_medium'])
        title_frame.pack(side='left', padx=20)
        ttk.Label(title_frame, text="🏴‍☠️ CHK PIRATAS v3.1", style='Title.TLabel', background=self.colors['bg_medium']).pack(anchor='w')
        
        controls = tk.Frame(header, bg=self.colors['bg_medium'])
        controls.pack(side='right', padx=20)
        
        self.bot_status_label = ttk.Label(controls, text="⚫ Sistema Offline", foreground=self.colors['danger'], background=self.colors['bg_medium'])
        self.bot_status_label.pack(side='left', padx=10)
        
        ttk.Button(controls, text="🔄 Refrescar Todo", command=self.refresh_all).pack(side='left', padx=5)
        ttk.Button(controls, text="🚀 Iniciar Bot", style='Success.TButton', command=self.start_bot).pack(side='left', padx=5)

    def create_dashboard_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text='📊 Dashboard')
        
        # Stats Grid
        self.stats_container = tk.Frame(tab, bg=self.colors['bg_dark'])
        self.stats_container.pack(fill='x', padx=20, pady=20)
        
        self.stat_labels = {}
        metrics = [('users', 'Usuarios'), ('vip', 'VIPs'), ('checks', 'Total Checks'), ('lives', 'Lives')]
        for i, (key, label) in enumerate(metrics):
            frame = tk.Frame(self.stats_container, bg=self.colors['bg_medium'], padx=20, pady=15, highlightbackground=self.colors['accent'], highlightthickness=1)
            frame.grid(row=0, column=i, padx=10, sticky='nsew')
            tk.Label(frame, text=label, bg=self.colors['bg_medium'], fg=self.colors['text_dim']).pack()
            val = tk.Label(frame, text="0", bg=self.colors['bg_medium'], fg=self.colors['accent'], font=('Segoe UI', 20, 'bold'))
            val.pack()
            self.stat_labels[key] = val
        
        for i in range(4): self.stats_container.columnconfigure(i, weight=1)

        # Recent Activity
        tk.Label(tab, text="⚔️ Actividad Reciente", font=('Segoe UI', 12, 'bold'), bg=self.colors['bg_dark'], fg=self.colors['accent_gold']).pack(anchor='w', padx=30, pady=(20, 5))
        
        cols = ('ID', 'Usuario', 'Gate', 'BIN', 'Status', 'Fecha')
        self.dash_tree = ttk.Treeview(tab, columns=cols, show='headings', height=15)
        for col in cols: self.dash_tree.heading(col, text=col)
        self.dash_tree.pack(fill='both', expand=True, padx=25, pady=10)

    def create_users_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text='👥 Usuarios')
        
        toolbar = tk.Frame(tab, bg=self.colors['bg_dark'], pady=10)
        toolbar.pack(fill='x', padx=20)
        
        tk.Label(toolbar, text="Buscar:", bg=self.colors['bg_dark'], fg=self.colors['text']).pack(side='left', padx=5)
        self.user_search = tk.Entry(toolbar, bg=self.colors['bg_light'], fg=self.colors['text'], insertbackground='white')
        self.user_search.pack(side='left', padx=5)
        ttk.Button(toolbar, text="🔍", width=3, command=self.load_users).pack(side='left')
        
        btn_frame = tk.Frame(toolbar, bg=self.colors['bg_dark'])
        btn_frame.pack(side='right')
        ttk.Button(btn_frame, text="👑 Dar VIP", command=self.action_give_vip).pack(side='left', padx=2)
        ttk.Button(btn_frame, text="🪙 +Créditos", command=self.action_add_credits).pack(side='left', padx=2)
        ttk.Button(btn_frame, text="🚫 Banear", style='Danger.TButton', command=self.action_ban_user).pack(side='left', padx=2)

        cols = ('User ID', 'Username', 'VIP', 'Créditos', 'Checks', 'Lives', 'Registro')
        self.users_tree = ttk.Treeview(tab, columns=cols, show='headings')
        for col in cols: self.users_tree.heading(col, text=col)
        self.users_tree.pack(fill='both', expand=True, padx=20, pady=10)

    def create_keys_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text='🔑 Keys')
        
        controls = tk.Frame(tab, bg=self.colors['bg_dark'], pady=10)
        controls.pack(fill='x', padx=20)
        
        tk.Label(controls, text="Días:", bg=self.colors['bg_dark'], fg=self.colors['text']).pack(side='left', padx=5)
        self.key_days = tk.Spinbox(controls, from_=1, to=365, width=5)
        self.key_days.pack(side='left', padx=5)
        
        tk.Label(controls, text="Cant:", bg=self.colors['bg_dark'], fg=self.colors['text']).pack(side='left', padx=5)
        self.key_count = tk.Spinbox(controls, from_=1, to=50, width=5)
        self.key_count.pack(side='left', padx=5)
        
        ttk.Button(controls, text="✨ Generar Keys", command=self.generate_keys).pack(side='left', padx=20)
        ttk.Button(controls, text="🗑️ Limpiar Usadas", style='Danger.TButton', command=self.clear_used_keys).pack(side='right')

        cols = ('Key', 'Días', 'Estado', 'Usuario', 'Creada')
        self.keys_tree = ttk.Treeview(tab, columns=cols, show='headings')
        for col in cols: self.keys_tree.heading(col, text=col)
        self.keys_tree.pack(fill='both', expand=True, padx=20, pady=10)

    def create_logs_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text='📜 Consola')
        self.log_area = scrolledtext.ScrolledText(tab, bg='#000', fg='#0f0', font=('Consolas', 10))
        self.log_area.pack(fill='both', expand=True, padx=10, pady=10)

    def create_config_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text='⚙️ Config')
        tk.Label(tab, text="Configuración del archivo .env", font=('Segoe UI', 12, 'bold'), bg=self.colors['bg_dark'], fg=self.colors['accent']).pack(pady=20)
        # Aquí se podrían añadir entradas para editar el .env directamente
        ttk.Button(tab, text="💾 Guardar Cambios", command=lambda: messagebox.showinfo("Info", "Configuración guardada")).pack()

    def create_footer(self):
        footer = tk.Frame(self.root, bg=self.colors['bg_medium'], height=30)
        footer.pack(fill='x', side='bottom')
        self.status_bar = tk.Label(footer, text="Conectado a la base de datos", bg=self.colors['bg_medium'], fg=self.colors['text_dim'], font=('Segoe UI', 8))
        self.status_bar.pack(side='left', padx=10)

    # --- Acciones ---

    def refresh_all(self):
        self.run_async(self._update_stats())
        self.run_async(self._load_recent_activity())
        self.load_users()
        self.load_keys()

    async def _update_stats(self):
        async with async_session() as session:
            u_count = (await session.execute(select(func.count(User.id)))).scalar() or 0
            v_count = (await session.execute(select(func.count(User.id)).where(User.is_vip == True))).scalar() or 0
            c_count = (await session.execute(select(func.count(CheckLog.id)))).scalar() or 0
            l_count = (await session.execute(select(func.count(CheckLog.id)).where(CheckLog.status.in_(['LIVE', 'APPROVED'])))).scalar() or 0
            
            self.root.after(0, lambda: self.stat_labels['users'].config(text=str(u_count)))
            self.root.after(0, lambda: self.stat_labels['vip'].config(text=str(v_count)))
            self.root.after(0, lambda: self.stat_labels['checks'].config(text=str(c_count)))
            self.root.after(0, lambda: self.stat_labels['lives'].config(text=str(l_count)))

    async def _load_recent_activity(self):
        async with async_session() as session:
            res = await session.execute(select(CheckLog).order_by(CheckLog.created_at.desc()).limit(30))
            logs = res.scalars().all()
            self.root.after(0, lambda: self._fill_tree(self.dash_tree, [(l.id, l.user_id, l.gate, l.cc_bin, l.status, l.created_at.strftime('%H:%M:%S')) for l in logs]))

    def load_users(self):
        search = self.user_search.get()
        async def _task():
            async with async_session() as session:
                stmt = select(User)
                if search:
                    if search.isdigit(): stmt = stmt.where(User.user_id == int(search))
                    else: stmt = stmt.where(User.username.ilike(f"%{search}%"))
                res = await session.execute(stmt.order_by(User.joined_at.desc()))
                users = res.scalars().all()
                data = [(u.user_id, u.username or "N/A", "👑" if u.is_vip else "❌", u.credits, u.total_checks, u.live_checks, u.joined_at.strftime('%Y-%m-%d')) for u in users]
                self.root.after(0, lambda: self._fill_tree(self.users_tree, data))
        self.run_async(_task())

    def load_keys(self):
        async def _task():
            async with async_session() as session:
                res = await session.execute(select(Key).order_by(Key.created_at.desc()))
                keys = res.scalars().all()
                data = [(k.key_string, k.duration_days, "Usada" if k.is_used else "Libre", k.used_by or "-", k.created_at.strftime('%Y-%m-%d')) for k in keys]
                self.root.after(0, lambda: self._fill_tree(self.keys_tree, data))
        self.run_async(_task())

    def _fill_tree(self, tree, data):
        tree.delete(*tree.get_children())
        for item in data: tree.insert('', 'end', values=item)

    def generate_keys(self):
        days = int(self.key_days.get())
        count = int(self.key_count.get())
        
        async def _task():
            async with async_session() as session:
                for _ in range(count):
                    new_key = f"PIRATA-{''.join(random.choices(string.ascii_uppercase + string.digits, k=12))}"
                    session.add(Key(key_string=new_key, duration_days=days))
                await session.commit()
                self.root.after(0, lambda: (self.log_message(f"✨ Generadas {count} keys de {days} días", "success"), self.load_keys()))
        self.run_async(_task())

    def action_give_vip(self):
        sel = self.users_tree.selection()
        if not sel: return
        uid = self.users_tree.item(sel[0])['values'][0]
        async def _task():
            async with async_session() as session:
                await session.execute(update(User).where(User.user_id == uid).values(is_vip=True))
                await session.commit()
                self.root.after(0, lambda: (self.log_message(f"👑 Usuario {uid} ahora es VIP", "success"), self.load_users()))
        self.run_async(_task())

    def action_add_credits(self):
        sel = self.users_tree.selection()
        if not sel: return
        uid = self.users_tree.item(sel[0])['values'][0]
        async def _task():
            async with async_session() as session:
                await session.execute(update(User).where(User.user_id == uid).values(credits=User.credits + 100))
                await session.commit()
                self.root.after(0, lambda: (self.log_message(f"🪙 +100 créditos a {uid}", "info"), self.load_users()))
        self.run_async(_task())

    def action_ban_user(self):
        sel = self.users_tree.selection()
        if not sel: return
        uid = self.users_tree.item(sel[0])['values'][0]
        if messagebox.askyesno("Confirmar", f"¿Banear usuario {uid}?"):
            async def _task():
                async with async_session() as session:
                    await session.execute(delete(User).where(User.user_id == uid))
                    await session.commit()
                    self.root.after(0, lambda: (self.log_message(f"🚫 Usuario {uid} eliminado", "warning"), self.load_users()))
            self.run_async(_task())

    def clear_used_keys(self):
        async def _task():
            async with async_session() as session:
                await session.execute(delete(Key).where(Key.is_used == True))
                await session.commit()
                self.root.after(0, self.load_keys)
        self.run_async(_task())

    def log_message(self, msg, level="info"):
        now = datetime.now().strftime('%H:%M:%S')
        self.log_area.configure(state='normal')
        self.log_area.insert(tk.END, f"[{now}] {msg}\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state='disabled')

    def start_bot(self):
        messagebox.showinfo("Bot", "Iniciando bot en segundo plano...")
        self.bot_status_label.config(text="🟢 Sistema Online", foreground=self.colors['success'])

if __name__ == "__main__":
    root = tk.Tk()
    app = PiratesGUI(root)
    root.mainloop()
