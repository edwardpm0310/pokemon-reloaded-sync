import os
import shutil
import tkinter as tk
from tkinter import messagebox, scrolledtext, filedialog
from datetime import datetime
import threading
import json

# ========== CONFIGURACIÓN ==========
CONFIG_FILE = "config.json"

def cargar_config():
    """Carga la configuración desde archivo JSON"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {"local": "", "drive": ""}

def guardar_config(local, drive):
    """Guarda la configuración en archivo JSON"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump({"local": local, "drive": drive}, f)

def seleccionar_carpeta(titulo):
    """Abre diálogo para seleccionar carpeta"""
    carpeta = filedialog.askdirectory(title=titulo)
    return carpeta

# ========== FUNCIONES DE SINCRONIZACIÓN ==========

CARPETAS = ["partidas", "equipos", "capturas", "char_custom"]

def copiar_carpetas(origen, destino, direccion, log_widget):
    """Copia todas las carpetas de origen a destino (sobrescribe todo)"""
    total_copiados = 0
    total_errores = 0
    
    for nombre in CARPETAS:
        origen_path = os.path.join(origen, nombre)
        destino_path = os.path.join(destino, nombre)
        
        log_widget.insert(tk.END, f"\n{'='*60}\n")
        log_widget.insert(tk.END, f"📁 Procesando: {nombre}\n")
        log_widget.see(tk.END)
        
        if not os.path.exists(origen_path):
            log_widget.insert(tk.END, f"⚠️ Origen no existe: {origen_path}\n")
            continue
        
        try:
            if os.path.exists(destino_path):
                log_widget.insert(tk.END, f"🗑️ Eliminando destino: {destino_path}\n")
                shutil.rmtree(destino_path)
            
            os.makedirs(destino_path, exist_ok=True)
            
            log_widget.insert(tk.END, f"📄 Copiando: {origen_path} → {destino_path}\n")
            
            for item in os.listdir(origen_path):
                src = os.path.join(origen_path, item)
                dst = os.path.join(destino_path, item)
                if os.path.isdir(src):
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    shutil.copy2(src, dst)
                total_copiados += 1
            
            log_widget.insert(tk.END, f"✅ {nombre}: archivos copiados\n")
            
        except Exception as e:
            log_widget.insert(tk.END, f"❌ Error en {nombre}: {str(e)}\n")
            total_errores += 1
    
    return total_copiados, total_errores

def ejecutar_sincronizacion(direccion, log_widget, btn_subir, btn_bajar, lbl_estado, config):
    """Ejecuta la sincronización en un hilo separado"""
    local = config["local"]
    drive = config["drive"]
    
    if not local or not drive:
        messagebox.showerror("Error", "Primero configura las rutas")
        return
    
    btn_subir.config(state=tk.DISABLED)
    btn_bajar.config(state=tk.DISABLED)
    lbl_estado.config(text=f"🔄 Sincronizando... ({direccion})", fg="orange")
    log_widget.delete(1.0, tk.END)
    log_widget.insert(tk.END, f"{'='*60}\n")
    log_widget.insert(tk.END, f"🚀 INICIANDO SINCRONIZACIÓN - {direccion}\n")
    log_widget.insert(tk.END, f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    log_widget.insert(tk.END, f"{'='*60}\n\n")
    
    def tarea():
        try:
            if direccion == 'SUBIR':
                origen, destino = local, drive
                texto_dir = "LOCAL → DRIVE"
            else:
                origen, destino = drive, local
                texto_dir = "DRIVE → LOCAL"
            
            log_widget.insert(tk.END, f"📂 Origen: {origen}\n")
            log_widget.insert(tk.END, f"📂 Destino: {destino}\n")
            log_widget.insert(tk.END, f"🔄 Dirección: {texto_dir}\n\n")
            
            if not os.path.exists(origen):
                log_widget.insert(tk.END, f"❌ ERROR: Carpeta origen no existe\n")
                lbl_estado.config(text="❌ Error: Carpeta origen no existe", fg="red")
                btn_subir.config(state=tk.NORMAL)
                btn_bajar.config(state=tk.NORMAL)
                return
            
            total, errores = copiar_carpetas(origen, destino, direccion, log_widget)
            
            log_widget.insert(tk.END, f"\n{'='*60}\n")
            log_widget.insert(tk.END, f"✅ Sincronización completada\n")
            log_widget.insert(tk.END, f"📊 Archivos copiados: {total}\n")
            if errores > 0:
                log_widget.insert(tk.END, f"⚠️ Errores: {errores}\n")
            log_widget.insert(tk.END, f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_widget.see(tk.END)
            
            if errores == 0:
                lbl_estado.config(text=f"✅ Completado ({total} archivos)", fg="green")
            else:
                lbl_estado.config(text=f"⚠️ Completado con {errores} errores", fg="red")
            
        except Exception as e:
            log_widget.insert(tk.END, f"\n❌ ERROR FATAL: {str(e)}\n")
            lbl_estado.config(text="❌ Error en sincronización", fg="red")
        finally:
            btn_subir.config(state=tk.NORMAL)
            btn_bajar.config(state=tk.NORMAL)
    
    threading.Thread(target=tarea, daemon=True).start()

def crear_interfaz():
    """Crea la interfaz gráfica"""
    config = cargar_config()
    
    ventana = tk.Tk()
    ventana.title("Pokémon Reloaded - Sincronizador de Partidas")
    ventana.geometry("850x700")
    ventana.resizable(True, True)
    
    # Frame superior con info
    frame_info = tk.Frame(ventana, bg="#f0f0f0", pady=10)
    frame_info.pack(fill=tk.X)
    
    tk.Label(frame_info, text="🗂️ Pokémon Reloaded Sync", font=("Arial", 16, "bold"), bg="#f0f0f0").pack()
    
    # Frame de rutas
    frame_rutas = tk.Frame(ventana, pady=10)
    frame_rutas.pack(fill=tk.X, padx=10)
    
    tk.Label(frame_rutas, text="📂 Ruta LOCAL del juego:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
    frame_local = tk.Frame(frame_rutas)
    frame_local.pack(fill=tk.X, pady=2)
    lbl_local = tk.Label(frame_local, text=config["local"] if config["local"] else "No seleccionada", 
                         font=("Arial", 9), fg="blue", bg="white", relief=tk.SUNKEN, anchor=tk.W)
    lbl_local.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    btn_local = tk.Button(frame_local, text="📁", command=lambda: seleccionar_ruta('local', lbl_local, ventana))
    btn_local.pack(side=tk.RIGHT)
    
    tk.Label(frame_rutas, text="☁️ Ruta en Google Drive:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(5,0))
    frame_drive = tk.Frame(frame_rutas)
    frame_drive.pack(fill=tk.X, pady=2)
    lbl_drive = tk.Label(frame_drive, text=config["drive"] if config["drive"] else "No seleccionada",
                         font=("Arial", 9), fg="blue", bg="white", relief=tk.SUNKEN, anchor=tk.W)
    lbl_drive.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    btn_drive = tk.Button(frame_drive, text="📁", command=lambda: seleccionar_ruta('drive', lbl_drive, ventana))
    btn_drive.pack(side=tk.RIGHT)
    
    # Botones de acción
    frame_botones = tk.Frame(ventana, pady=15)
    frame_botones.pack()
    
    def get_config():
        return {"local": lbl_local.cget("text"), "drive": lbl_drive.cget("text")}
    
    btn_subir = tk.Button(frame_botones, text="⬆️ SUBIR a Drive", 
                          font=("Arial", 12, "bold"), bg="#4CAF50", fg="white",
                          padx=30, pady=10, width=20)
    btn_subir.pack(side=tk.LEFT, padx=10)
    
    btn_bajar = tk.Button(frame_botones, text="⬇️ BAJAR desde Drive", 
                          font=("Arial", 12, "bold"), bg="#2196F3", fg="white",
                          padx=30, pady=10, width=20)
    btn_bajar.pack(side=tk.LEFT, padx=10)
    
    def seleccionar_ruta(tipo, label, ventana):
        carpeta = filedialog.askdirectory(title=f"Seleccionar ruta {tipo}")
        if carpeta:
            label.config(text=carpeta)
            config_actual = {"local": lbl_local.cget("text"), "drive": lbl_drive.cget("text")}
            guardar_config(config_actual["local"], config_actual["drive"])
    
    btn_subir.config(command=lambda: ejecutar_sincronizacion('SUBIR', log_widget, btn_subir, btn_bajar, lbl_estado, get_config()))
    btn_bajar.config(command=lambda: ejecutar_sincronizacion('BAJAR', log_widget, btn_subir, btn_bajar, lbl_estado, get_config()))
    
    # Estado
    lbl_estado = tk.Label(ventana, text="✅ Listo", font=("Arial", 10), fg="green")
    lbl_estado.pack(pady=5)
    
    # Log
    frame_log = tk.Frame(ventana)
    frame_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    tk.Label(frame_log, text="📋 Log de sincronización:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
    
    log_widget = scrolledtext.ScrolledText(frame_log, font=("Consolas", 9), 
                                            bg="#1e1e1e", fg="#d4d4d4",
                                            insertbackground="white")
    log_widget.pack(fill=tk.BOTH, expand=True)
    
    # Footer
    tk.Label(ventana, text="⚠️ Las carpetas en el destino se REEMPLAZAN completamente | La configuración se guarda en config.json", 
             font=("Arial", 8), fg="gray").pack(pady=5)
    
    ventana.mainloop()

if __name__ == "__main__":
    crear_interfaz()