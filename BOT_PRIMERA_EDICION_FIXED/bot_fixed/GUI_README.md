# 🏴‍☠️ CHK PIRATAS - Panel de Control GUI

## 📋 Descripción

Panel de control completo y estético para administrar tu bot de Telegram CHK PIRATAS. Interfaz gráfica moderna con tema pirata oscuro, construida con Tkinter.

![GUI Preview](https://i.imgur.com/placeholder.jpg)

---

## ✨ Características

### 📊 **Dashboard Principal**
- ✅ Estadísticas en tiempo real
- ✅ Cards visuales con métricas clave
- ✅ Actividad reciente de checks
- ✅ Top 10 usuarios más activos
- ✅ Gráficos de rendimiento

### 👥 **Gestión de Usuarios**
- ✅ Lista completa de usuarios
- ✅ Búsqueda por ID o username
- ✅ Dar VIP con duración personalizada
- ✅ Asignar créditos
- ✅ Modificar cooldown individual
- ✅ Eliminar usuarios
- ✅ Ver estadísticas detalladas

### ⚔️ **Gestión de Gates**
- ✅ Activar/desactivar gates
- ✅ Ver estadísticas por gate
- ✅ Configuración en tiempo real
- ✅ Tasa de éxito por gate

### 🔑 **Generador de Keys VIP**
- ✅ Generar múltiples keys
- ✅ Duración personalizable
- ✅ Ver keys generadas
- ✅ Copiar keys al portapapeles
- ✅ Eliminar keys
- ✅ Estado de uso (usado/no usado)

### 📜 **Sistema de Logs**
- ✅ Logs en tiempo real con colores
- ✅ Filtros por nivel (info, success, warning, error)
- ✅ Exportar logs a archivo
- ✅ Limpiar logs

### ⚙️ **Configuración**
- ✅ Editar configuración del bot
- ✅ Ver/modificar variables de entorno
- ✅ Guardar cambios
- ✅ Recargar configuración

### 🎨 **Diseño**
- ✅ Tema oscuro pirata profesional
- ✅ Colores personalizados
- ✅ Botones con estilos
- ✅ Tablas con scroll
- ✅ Responsive design
- ✅ Iconos emoji integrados

---

## 🚀 Instalación y Uso

### 1. **Requisitos Previos**

```bash
# Python 3.10 o superior
python --version

# Tkinter (generalmente viene con Python)
# En Linux, si no está instalado:
sudo apt-get install python3-tk
```

### 2. **Instalación**

El GUI usa las mismas dependencias del bot, no requiere instalación adicional.

```bash
# Si aún no has instalado las dependencias del bot:
pip install -r requirements.txt --break-system-packages
```

### 3. **Ejecutar el Panel**

```bash
# Desde el directorio del proyecto:
python gui_main.py
```

O en Windows, puedes hacer doble clic en `gui_main.py`.

---

## 📖 Guía de Uso

### 🎯 **Dashboard**

Al abrir el panel, verás:

1. **Estadísticas Principales**
   - Total de usuarios
   - Usuarios VIP
   - Total de checks
   - Lives y Deads
   - Tasa de éxito

2. **Actividad Reciente**
   - Últimos 20 checks realizados
   - Información en tiempo real

3. **Top Usuarios**
   - Ranking de usuarios más activos
   - Estadísticas individuales

### 👥 **Gestión de Usuarios**

#### Buscar Usuario:
1. Ingresa ID o username en el campo de búsqueda
2. Click en "Buscar"

#### Dar VIP:
1. Selecciona un usuario de la tabla
2. Click en "👑 Dar VIP"
3. Ingresa los días de duración
4. Confirma

#### Dar Créditos:
1. Selecciona un usuario
2. Click en "🪙 Dar Créditos"
3. Ingresa la cantidad
4. Confirma

#### Modificar Cooldown:
1. Selecciona un usuario
2. Click en "⏳ Cooldown"
3. Ingresa los segundos
4. Confirma

### ⚔️ **Gates**

#### Activar/Desactivar Gates:
1. Ve a la pestaña "⚔️ Gates"
2. Marca/desmarca los checkboxes
3. Click en "💾 Guardar Configuración"

#### Ver Estadísticas:
- La tabla muestra stats en tiempo real por gate
- Total, Lives, Deads, Tasa de éxito

### 🔑 **Keys VIP**

#### Generar Keys:
1. Ve a la pestaña "🔑 Keys VIP"
2. Ingresa:
   - Duración en días
   - Cantidad de keys
3. Click en "🎫 Generar Keys"

#### Copiar Key:
1. Selecciona una key de la tabla
2. Click en "📋 Copiar Seleccionada"
3. La key está en tu portapapeles

#### Eliminar Key:
1. Selecciona una key
2. Click en "🗑️ Eliminar"
3. Confirma

### 📜 **Logs**

#### Ver Logs:
- Los logs aparecen automáticamente en tiempo real
- Colores según nivel:
  - 🔵 Azul: Info
  - 🟢 Verde: Success
  - 🟡 Amarillo: Warning
  - 🔴 Rojo: Error

#### Filtrar Logs:
- Selecciona el radio button del nivel deseado
- "Todos" muestra todos los logs

#### Exportar:
- Click en "💾 Exportar Logs"
- Se guarda en `logs.txt`

#### Limpiar:
- Click en "🗑️ Limpiar Logs"

### ⚙️ **Configuración**

#### Editar Config:
1. Ve a la pestaña "⚙️ Configuración"
2. Modifica los valores deseados
3. Click en "💾 Guardar Configuración"

**Secciones disponibles:**
- 🤖 Bot (Token, Admin ID, Cooldown)
- 💰 Créditos (Iniciales, por check, VIP ilimitado)
- 🌐 URLs (Soporte, Imagen bienvenida)
- ⏱️ Sistema (Timeout, Database URL)

---

## 🎮 Controles del Bot

### ▶️ **Iniciar Bot**
- Click en "▶️ Iniciar Bot" en el header
- El bot se ejecuta en un thread separado
- Status cambia a "🟢 Bot Ejecutando"

### ⏹️ **Detener Bot**
- Click en "⏹️ Detener Bot"
- El bot se detiene de forma segura
- Status cambia a "⚫ Bot Detenido"

### 🔄 **Actualizar**
- Click en "🔄 Actualizar"
- Refresca todos los datos del panel

---

## ⌨️ Atajos de Teclado

- `F5` - Actualizar todos los datos (próximamente)
- `Ctrl+L` - Limpiar logs (próximamente)
- `Ctrl+Q` - Cerrar aplicación (próximamente)

---

## 🎨 Personalización del Tema

### Modificar Colores

Edita el diccionario `self.colors` en `gui_main.py`:

```python
self.colors = {
    'bg_dark': '#1a1a2e',      # Fondo oscuro principal
    'bg_medium': '#16213e',     # Fondo medio
    'bg_light': '#0f3460',      # Fondo claro
    'accent': '#e94560',        # Color acento (rojo pirata)
    'accent_light': '#ff6b81',  # Acento claro
    'text': '#eaeaea',          # Texto principal
    'text_dim': '#a0a0a0',      # Texto atenuado
    'success': '#2ecc71',       # Verde éxito
    'warning': '#f39c12',       # Amarillo advertencia
    'danger': '#e74c3c',        # Rojo peligro
    'info': '#3498db',          # Azul info
}
```

### Temas Preconfigurados

#### 🌊 **Tema Oceánico** (Azul)
```python
'accent': '#2980b9'
'accent_light': '#3498db'
```

#### 🔥 **Tema Fuego** (Naranja)
```python
'accent': '#e67e22'
'accent_light': '#f39c12'
```

#### 💜 **Tema Púrpura** (Morado)
```python
'accent': '#8e44ad'
'accent_light': '#9b59b6'
```

---

## 🐛 Solución de Problemas

### ❌ **Error: "ModuleNotFoundError: No module named 'tkinter'"**

**Linux:**
```bash
sudo apt-get install python3-tk
```

**macOS:**
```bash
brew install python-tk
```

**Windows:**
Tkinter debería venir incluido. Reinstala Python asegurándote de marcar "tcl/tk and IDLE".

### ❌ **Error: "No module named 'app'"**

Asegúrate de ejecutar el GUI desde el directorio raíz del proyecto:
```bash
cd CHKPIRATAS_MEJORADO
python gui_main.py
```

### ❌ **Panel se ve distorsionado**

Aumenta la resolución mínima de la ventana:
```python
self.root.minsize(1200, 700)  # Ajusta estos valores
```

### ❌ **Los datos no se cargan**

1. Verifica que la base de datos existe: `data/piratas.db`
2. Ejecuta el bot al menos una vez para crear las tablas
3. Revisa los logs en la pestaña "📜 Logs"

---

## 📊 Rendimiento

### Optimización

El panel está optimizado para:
- ✅ Manejar miles de usuarios
- ✅ Actualizar datos en tiempo real
- ✅ No bloquear la interfaz
- ✅ Usar threads para operaciones largas

### Límites Recomendados

- **Usuarios en tabla:** Hasta 10,000 (con búsqueda)
- **Logs visibles:** Últimos 1,000 mensajes
- **Actualización automática:** Cada 30 segundos (configurable)

---

## 🔮 Próximas Características

- [ ] Gráficos con matplotlib/plotly
- [ ] Exportar reportes PDF
- [ ] Modo claro/oscuro toggle
- [ ] Notificaciones del sistema
- [ ] Broadcast de mensajes
- [ ] Editor de mensajes del bot
- [ ] Backup/restauración de BD
- [ ] Multi-idioma
- [ ] Temas personalizables
- [ ] Dashboard widgets personalizables

---

## 🤝 Contribuciones

¿Quieres mejorar el panel? Ideas bienvenidas:

1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

---

## 📝 Notas Importantes

### ⚠️ **Seguridad**

- ❌ NO compartas capturas con tokens visibles
- ❌ NO ejecutes el panel en servidores públicos
- ✅ Mantén actualizado el `.env`
- ✅ Usa contraseñas fuertes para Admin ID

### 💡 **Consejos**

- Usa el panel en tu máquina local
- Actualiza los datos regularmente
- Revisa los logs frecuentemente
- Haz backups de la base de datos

---

## 📞 Soporte

¿Problemas o preguntas?

- 📧 Email: soporte@chkpiratas.com
- 💬 Telegram: @tu_usuario
- 🐛 Issues: GitHub Issues
- 📚 Docs: [Documentación completa](#)

---

## 📄 Licencia

Este panel es parte del proyecto CHK PIRATAS.

---

## 🎉 Créditos

**Desarrollado con ❤️ por:**
- Claude (Anthropic)
- Comunidad CHK PIRATAS

**Tecnologías:**
- Python 3.10+
- Tkinter
- SQLAlchemy
- Aiogram
- AsyncIO

---

**🏴‍☠️ ¡Que los vientos soplen a tu favor, Almirante! ⚓**
