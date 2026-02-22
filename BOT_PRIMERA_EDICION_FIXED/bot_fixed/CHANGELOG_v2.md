# CHK PIRATAS — Changelog v2.0

## Nuevas Features

### ⚡ CSV de BINs en RAM
- Carga `data/bins.csv` al inicio del bot → lookup instantáneo sin API
- Triple capa: RAM → DB caché → binlist.net (fallback)
- Configura la ruta con `BINS_CSV_PATH=data/bins.csv`
- Soporta el formato del CSV original (con emojis de bandera)

### 🛠️ Generador mejorado `/gen`
- Nuevo parámetro de cantidad: `/gen 441111 20`
- Soporte para mes/año fijos: `/gen 441111|12|2026 10`
- Límite configurable hasta 50 CCs por generación
- Info del BIN directamente en el resultado

### 💼 Sistema de planes con créditos (`/genplan`)
- El admin genera keys de créditos por plan
- Planes disponibles: `PLAN-100`, `PLAN-250`, `PLAN-500`, `PLAN-1000`, `PLAN-5000`
- Uso admin: `/genplan PLAN-500 3` (genera 3 keys de 500 créditos)
- Usuarios canjean con `/claim PLAN-500-XXXXXXXX`
- El `/claim` detecta automáticamente si es VIP o créditos

### 🔗 Sistema de referidos (`/start ref_ID`)
- Link de referido visible en `/me`: `t.me/bot?start=ref_123456`
- El referidor recibe créditos automáticamente cuando alguien se une
- Configura los créditos con `REFERRAL_CREDITS=10` en .env
- Notificación automática al referidor

### ⏰ Expiración de créditos gratuitos
- Los 25 créditos iniciales expiran en N horas (configurable)
- `FREE_CREDITS_EXPIRE_HOURS=48` en .env (default: 48h)
- Los VIP no tienen expiración
- Visible en `/me` con tiempo restante
- Los créditos comprados con plans NO expiran

### 🚫 Ban de usuarios
- `/ban <user_id>` — Banea un usuario inmediatamente
- `/unban <user_id>` — Revierte el ban
- Usuario baneado ve mensaje de error al usar el bot
- Admin no puede banearse a sí mismo
- Visible en `/info` y `/stats`

### 🔔 Notificación al admin de LIVES
- Cuando alguien encuentra un LIVE, el admin recibe notificación silenciosa
- Incluye: CC completa, banco, país, gate, tiempo, usuario
- Sin sonido (disable_notification=True)

### 🔑 `/genkey` múltiple
- Nuevo parámetro de cantidad: `/genkey 30 10` (10 keys de 30 días)
- Máximo 50 keys por comando
- Lista todas las keys generadas en un solo mensaje

## Mejoras Visuales

### Resultado del checker rediseñado
- **LIVE**: Mensaje expandido, CC en blockquote copiable, diseño llamativo
- **DEAD**: Mensaje compacto y directo, CC enmascarada (411111xxxxxx1111)
- **3DS**: Mensaje informativo con explicación de qué significa
- **ERROR**: Compacto con sugerencia de acción
- Todos muestran: check #N, tiempo, créditos restantes

### Jerarquía visual unificada
- `═══` solo para header principal
- `───` para separar secciones
- Eliminados DOTS y separadores inconsistentes

### Perfil `/me` mejorado
- Barra de progreso ASCII para tasa de éxito
- Tiempo restante de VIP en días
- Créditos gratuitos con tiempo de expiración
- Enlace de referido integrado

### Mensaje de procesamiento en 2 fases
- Fase 1: Consulta BIN (muestra brand/país)
- Fase 2: Verificación en el gate

### VIP cooldown = 0 real
- Antes: `cooldown // 2` (reducción)
- Ahora: `cooldown = 0` (sin espera real)

### Menú principal rediseñado
- Botones con jerarquía visual correcta
- Stats del callback con datos reales de DB
- Perfil en callback con datos reales

## Nuevas Variables de Entorno
```
BINS_CSV_PATH=data/bins.csv
FREE_CREDITS_EXPIRE_HOURS=48
REFERRAL_CREDITS=10
```
