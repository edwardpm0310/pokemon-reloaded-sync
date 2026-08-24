import os
import shutil
import tkinter as tk
from tkinter import messagebox, scrolledtext, filedialog
from datetime import datetime
import threading
import json
import zipfile
import tempfile
import re

# ========== CONFIGURACIÓN ==========
APPDATA = os.path.join(os.environ.get('APPDATA'), 'PokemonReloadedSync')
os.makedirs(APPDATA, exist_ok=True)
CONFIG_FILE = os.path.join(APPDATA, 'config.json')

# Número de backups a mantener (2 = actual + anterior)
MAX_BACKUPS = 2

def cargar_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except:
            return {"local": "", "drive": ""}
    return {"local": "", "drive": ""}

def guardar_config(local, drive):
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump({"local": local, "drive": drive}, f)
        return True
    except Exception as e:
        print(f"Error guardando config: {e}")
        return False

CARPETAS = ["partidas", "equipos", "capturas", "char_custom"]

def limpiar_backups_antiguos(drive_path, log_widget):
    """Mantiene solo los últimos MAX_BACKUPS backups en Drive"""
    try:
        patron = r"pokemon_save_backup_(\d{8}_\d{6})\.zip"
        backups = []
        
        for archivo in os.listdir(drive_path):
            match = re.match(patron, archivo)
            if match:
                fecha_str = match.group(1)
                try:
                    fecha = datetime.strptime(fecha_str, "%Y%m%d_%H%M%S")
                    ruta_completa = os.path.join(drive_path, archivo)
                    backups.append((fecha, ruta_completa, archivo))
                except:
                    continue
        
        # Ordenar por fecha (más reciente primero)
        backups.sort(key=lambda x: x[0], reverse=True)
        
        # Si hay más de MAX_BACKUPS, eliminar los más antiguos
        if len(backups) > MAX_BACKUPS:
            log_widget.insert(tk.END, f"\n🧹 Manteniendo solo los {MAX_BACKUPS} backups más recientes...\n")
            for i in range(MAX_BACKUPS, len(backups)):
                fecha, ruta, nombre = backups[i]
                try:
                    os.remove(ruta)
                    log_widget.insert(tk.END, f"🗑️ Eliminado: {nombre} ({fecha.strftime('%Y-%m-%d %H:%M:%S')})\n")
                except Exception as e:
                    log_widget.insert(tk.END, f"⚠️ Error eliminando {nombre}: {str(e)}\n")
            
            # Mostrar los backups que se mantienen
            log_widget.insert(tk.END, f"\n📁 Backups mantenidos:\n")
            for i in range(min(len(backups), MAX_BACKUPS)):
                fecha, ruta, nombre = backups[i]
                log_widget.insert(tk.END, f"   ✅ {nombre} ({fecha.strftime('%Y-%m-%d %H:%M:%S')})\n")
        
    except Exception as e:
        log_widget.insert(tk.END, f"⚠️ Error limpiando backups: {str(e)}\n")

def crear_zip(origen, destino_zip, log_widget):
    """Crea un archivo ZIP con las 4 carpetas"""
    try:
        log_widget.insert(tk.END, f"📦 Creando ZIP...\n")
        log_widget.see(tk.END)
        
        total_archivos = 0
        with zipfile.ZipFile(destino_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for nombre in CARPETAS:
                carpeta_path = os.path.join(origen, nombre)
                if not os.path.exists(carpeta_path):
                    log_widget.insert(tk.END, f"⚠️ {nombre}: no existe, omitida\n")
                    continue
                
                for raiz, dirs, archivos in os.walk(carpeta_path):
                    for archivo in archivos:
                        ruta_completa = os.path.join(raiz, archivo)
                        arcname = os.path.relpath(ruta_completa, origen)
                        zipf.write(ruta_completa, arcname)
                        total_archivos += 1
                
                log_widget.insert(tk.END, f"✅ {nombre}: comprimida\n")
                log_widget.see(tk.END)
        
        if os.path.exists(destino_zip):
            tamaño = os.path.getsize(destino_zip)
            log_widget.insert(tk.END, f"✅ ZIP creado: {total_archivos} archivos, {tamaño/1024:.1f} KB\n")
            return True, total_archivos
        else:
            log_widget.insert(tk.END, f"❌ Error: No se pudo crear el ZIP\n")
            return False, 0
            
    except Exception as e:
        log_widget.insert(tk.END, f"❌ Error creando ZIP: {str(e)}\n")
        return False, 0

def extraer_zip(origen_zip, destino, log_widget):
    """Extrae un archivo ZIP en la carpeta destino"""
    try:
        if not os.path.exists(origen_zip):
            log_widget.insert(tk.END, f"❌ Error: No existe el ZIP\n")
            return False, 0
        
        if os.path.getsize(origen_zip) == 0:
            log_widget.insert(tk.END, f"❌ Error: El ZIP está vacío (0 bytes)\n")
            return False, 0
        
        log_widget.insert(tk.END, f"📦 Extrayendo ZIP...\n")
        log_widget.see(tk.END)
        
        total_archivos = 0
        with zipfile.ZipFile(origen_zip, 'r') as zipf:
            zipf.extractall(destino)
            total_archivos = len(zipf.namelist())
        
        log_widget.insert(tk.END, f"✅ ZIP extraído: {total_archivos} archivos\n")
        return True, total_archivos
        
    except zipfile.BadZipFile:
        log_widget.insert(tk.END, f"❌ Error: El archivo ZIP está corrupto\n")
        return False, 0
    except Exception as e:
        log_widget.insert(tk.END, f"❌ Error extrayendo ZIP: {str(e)}\n")
        return False, 0

def obtener_backup_reciente(drive_path, log_widget):
    """Encuentra el backup más reciente en Drive"""
    try:
        patron = r"pokemon_save_backup_(\d{8}_\d{6})\.zip"
        backups = []
        
        for archivo in os.listdir(drive_path):
            match = re.match(patron, archivo)
            if match:
                fecha_str = match.group(1)
                try:
                    fecha = datetime.strptime(fecha_str, "%Y%m%d_%H%M%S")
                    ruta_completa = os.path.join(drive_path, archivo)
                    backups.append((fecha, ruta_completa, archivo))
                except:
                    continue
        
        if not backups:
            return None
        
        backups.sort(key=lambda x: x[0], reverse=True)
        return backups[0]  # El más reciente
        
    except Exception as e:
        log_widget.insert(tk.END, f"⚠️ Error buscando backups: {str(e)}\n")
        return None

def ejecutar_sincronizacion(direccion, log_widget, btn_subir, btn_bajar, lbl_estado, config):
    local = config["local"]
    drive = config["drive"]
    
    if not local or not drive:
        messagebox.showerror("Error", "Primero configura las rutas")
        return
    
    if not os.path.exists(local):
        messagebox.showerror("Error", f"La carpeta local no existe:\n{local}")
        return
    
    btn_subir.config(state=tk.DISABLED)
    btn_bajar.config(state=tk.DISABLED)
    lbl_estado.config(text=f"🔄 Sincronizando... ({direccion})", fg="orange")
    log_widget.delete(1.0, tk.END)
    log_widget.insert(tk.END, f"{'='*60}\n")
    log_widget.insert(tk.END, f"🚀 INICIANDO SINCRONIZACIÓN - {direccion}\n")
    log_widget.insert(tk.END, f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    log_widget.insert(tk.END, f"{'='*60}\n\n")
    log_widget.see(tk.END)
    
    def tarea():
        try:
            if direccion == 'SUBIR':
                # Crear nombre de backup con timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                zip_drive = os.path.join(drive, f"pokemon_save_backup_{timestamp}.zip")
                
                log_widget.insert(tk.END, f"📂 Origen (local): {local}\n")
                log_widget.insert(tk.END, f"📂 Destino (Drive): {drive}\n")
                log_widget.insert(tk.END, f"🔄 Dirección: LOCAL → DRIVE (ZIP)\n\n")
                log_widget.see(tk.END)
                
                # Verificar que las carpetas tengan contenido
                tiene_contenido = False
                for nombre in CARPETAS:
                    carpeta = os.path.join(local, nombre)
                    if os.path.exists(carpeta) and os.listdir(carpeta):
                        tiene_contenido = True
                        break
                
                if not tiene_contenido:
                    log_widget.insert(tk.END, f"⚠️ ADVERTENCIA: Las carpetas están vacías\n")
                    respuesta = messagebox.askyesno(
                        "Carpetas vacías",
                        "Las carpetas de guardado están vacías.\n"
                        "¿Seguro que quieres subirlas?\n\n"
                        "Si no has guardado partida, cancela y guarda primero."
                    )
                    if not respuesta:
                        lbl_estado.config(text="❌ Cancelado por el usuario", fg="orange")
                        btn_subir.config(state=tk.NORMAL)
                        btn_bajar.config(state=tk.NORMAL)
                        return
                
                # Crear ZIP
                temp_zip = os.path.join(tempfile.gettempdir(), f"backup_{timestamp}.zip")
                success, total = crear_zip(local, temp_zip, log_widget)
                
                if not success:
                    lbl_estado.config(text="❌ Error creando ZIP", fg="red")
                    btn_subir.config(state=tk.NORMAL)
                    btn_bajar.config(state=tk.NORMAL)
                    return
                
                if total == 0:
                    log_widget.insert(tk.END, f"⚠️ El ZIP está vacío (0 archivos)\n")
                    respuesta = messagebox.askyesno(
                        "ZIP vacío",
                        "El ZIP no contiene archivos.\n"
                        "¿Seguro que quieres subirlo?"
                    )
                    if not respuesta:
                        lbl_estado.config(text="❌ Cancelado por el usuario", fg="orange")
                        btn_subir.config(state=tk.NORMAL)
                        btn_bajar.config(state=tk.NORMAL)
                        return
                
                # Copiar ZIP a Drive con timestamp
                log_widget.insert(tk.END, f"\n📤 Subiendo ZIP a Drive...\n")
                shutil.copy2(temp_zip, zip_drive)
                
                # Verificar que se copió correctamente
                if os.path.exists(zip_drive) and os.path.getsize(zip_drive) > 0:
                    tamaño = os.path.getsize(zip_drive)
                    log_widget.insert(tk.END, f"✅ ZIP subido: {tamaño/1024:.1f} KB\n")
                    
                    # Limpiar backups antiguos (mantener solo los 2 más recientes)
                    limpiar_backups_antiguos(drive, log_widget)
                    
                    lbl_estado.config(text=f"✅ Subida completada ({total} archivos)", fg="green")
                else:
                    log_widget.insert(tk.END, f"❌ Error: No se pudo copiar el ZIP\n")
                    lbl_estado.config(text="❌ Error al subir", fg="red")
                
                # Limpiar temporal
                try:
                    os.remove(temp_zip)
                except:
                    pass
                
            else:  # BAJAR
                log_widget.insert(tk.END, f"📂 Origen (Drive): {drive}\n")
                log_widget.insert(tk.END, f"📂 Destino (local): {local}\n")
                log_widget.insert(tk.END, f"🔄 Dirección: DRIVE → LOCAL (ZIP)\n\n")
                log_widget.see(tk.END)
                
                # Buscar el backup más reciente
                backup = obtener_backup_reciente(drive, log_widget)
                
                if not backup:
                    log_widget.insert(tk.END, f"❌ Error: No hay backups en Drive\n")
                    log_widget.insert(tk.END, f"\n💡 Sugerencia: Primero sube una partida desde la otra PC.\n")
                    lbl_estado.config(text="❌ No hay backups en Drive", fg="red")
                    btn_subir.config(state=tk.NORMAL)
                    btn_bajar.config(state=tk.NORMAL)
                    return
                
                fecha, zip_drive, nombre = backup
                tamaño_zip = os.path.getsize(zip_drive)
                
                if tamaño_zip == 0:
                    log_widget.insert(tk.END, f"❌ Error: El ZIP está vacío (0 bytes)\n")
                    lbl_estado.config(text="❌ ZIP vacío", fg="red")
                    btn_subir.config(state=tk.NORMAL)
                    btn_bajar.config(state=tk.NORMAL)
                    return
                
                log_widget.insert(tk.END, f"📦 Backup encontrado: {nombre}\n")
                log_widget.insert(tk.END, f"   Fecha: {fecha.strftime('%Y-%m-%d %H:%M:%S')}\n")
                log_widget.insert(tk.END, f"   Tamaño: {tamaño_zip/1024:.1f} KB\n\n")
                
                # Descargar ZIP a temporal
                temp_zip = os.path.join(tempfile.gettempdir(), nombre)
                log_widget.insert(tk.END, f"📥 Descargando ZIP desde Drive...\n")
                shutil.copy2(zip_drive, temp_zip)
                
                # Verificar que se descargó correctamente
                if not os.path.exists(temp_zip) or os.path.getsize(temp_zip) == 0:
                    log_widget.insert(tk.END, f"❌ Error al descargar el ZIP\n")
                    lbl_estado.config(text="❌ Error al descargar", fg="red")
                    btn_subir.config(state=tk.NORMAL)
                    btn_bajar.config(state=tk.NORMAL)
                    return
                
                # Extraer ZIP en local
                success, total = extraer_zip(temp_zip, local, log_widget)
                
                if success:
                    lbl_estado.config(text=f"✅ Descarga completada ({total} archivos)", fg="green")
                else:
                    lbl_estado.config(text="❌ Error al extraer ZIP", fg="red")
                
                # Limpiar temporal
                try:
                    os.remove(temp_zip)
                except:
                    pass
            
            log_widget.insert(tk.END, f"\n{'='*60}\n")
            log_widget.insert(tk.END, f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_widget.see(tk.END)
            
        except Exception as e:
            log_widget.insert(tk.END, f"\n❌ ERROR FATAL: {str(e)}\n")
            lbl_estado.config(text="❌ Error en sincronización", fg="red")
        finally:
            btn_subir.config(state=tk.NORMAL)
            btn_bajar.config(state=tk.NORMAL)
    
    threading.Thread(target=tarea, daemon=True).start()

def seleccionar_ruta(tipo, label, ventana):
    carpeta = filedialog.askdirectory(title=f"Seleccionar ruta {tipo}")
    if carpeta:
        label.config(text=carpeta)
        config_actual = {"local": lbl_local.cget("text"), "drive": lbl_drive.cget("text")}
        guardar_config(config_actual["local"], config_actual["drive"])

def crear_interfaz():
    config = cargar_config()
    
    ventana = tk.Tk()
    ventana.title("Pokémon Reloaded - Sincronizador de Partidas (2 Backups)")
    ventana.geometry("850x750")
    ventana.resizable(True, True)
    
    frame_info = tk.Frame(ventana, bg="#f0f0f0", pady=10)
    frame_info.pack(fill=tk.X)
    
    tk.Label(frame_info, text="🗂️ Pokémon Reloaded Sync", font=("Arial", 16, "bold"), bg="#f0f0f0").pack()
    tk.Label(frame_info, text="📦 Mantiene los 2 backups más recientes (actual + anterior)", font=("Arial", 10), bg="#f0f0f0").pack()
    tk.Label(frame_info, text=f"Config: {CONFIG_FILE}", font=("Arial", 8), bg="#f0f0f0", fg="gray").pack()
    
    frame_rutas = tk.Frame(ventana, pady=10)
    frame_rutas.pack(fill=tk.X, padx=10)
    
    global lbl_local, lbl_drive
    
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
    
    # Aviso importante
    frame_aviso = tk.Frame(ventana, bg="#fff3cd", pady=5)
    frame_aviso.pack(fill=tk.X, padx=10, pady=5)
    tk.Label(frame_aviso, text="💡 En Drive se guardan los 2 backups más recientes (actual + anterior)", 
             font=("Arial", 9), bg="#fff3cd", fg="#856404").pack()
    tk.Label(frame_aviso, text="   Los backups más antiguos se eliminan automáticamente", 
             font=("Arial", 9), bg="#fff3cd", fg="#856404").pack()
    
    frame_botones = tk.Frame(ventana, pady=15)
    frame_botones.pack()
    
    def get_config():
        return {"local": lbl_local.cget("text"), "drive": lbl_drive.cget("text")}
    
    btn_subir = tk.Button(frame_botones, text="⬆️ SUBIR a Drive (ZIP)", 
                          font=("Arial", 12, "bold"), bg="#4CAF50", fg="white",
                          padx=30, pady=10, width=22)
    btn_subir.pack(side=tk.LEFT, padx=10)
    
    btn_bajar = tk.Button(frame_botones, text="⬇️ BAJAR desde Drive (ZIP)", 
                          font=("Arial", 12, "bold"), bg="#2196F3", fg="white",
                          padx=30, pady=10, width=22)
    btn_bajar.pack(side=tk.LEFT, padx=10)
    
    btn_subir.config(command=lambda: ejecutar_sincronizacion('SUBIR', log_widget, btn_subir, btn_bajar, lbl_estado, get_config()))
    btn_bajar.config(command=lambda: ejecutar_sincronizacion('BAJAR', log_widget, btn_subir, btn_bajar, lbl_estado, get_config()))
    
    lbl_estado = tk.Label(ventana, text="✅ Listo", font=("Arial", 10), fg="green")
    lbl_estado.pack(pady=5)
    
    frame_log = tk.Frame(ventana)
    frame_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    tk.Label(frame_log, text="📋 Log de sincronización:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
    
    log_widget = scrolledtext.ScrolledText(frame_log, font=("Consolas", 9), 
                                            bg="#1e1e1e", fg="#d4d4d4",
                                            insertbackground="white")
    log_widget.pack(fill=tk.BOTH, expand=True)
    
    tk.Label(ventana, text="⚠️ Los archivos se SOBRESCRIBEN | La configuración se guarda en AppData", 
             font=("Arial", 8), fg="gray").pack(pady=5)
    
    ventana.mainloop()

if __name__ == "__main__":
    crear_interfaz()