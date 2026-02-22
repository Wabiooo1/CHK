#!/bin/bash

# CHK PIRATAS - Panel de Control Launcher
# Para Linux y macOS

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

clear

echo -e "${CYAN}"
echo " ============================================"
echo "  🏴‍☠️ CHK PIRATAS - Panel de Control"
echo " ============================================"
echo -e "${NC}"

# Verificar Python
echo -e "${BLUE}🔍 Verificando Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Error: Python 3 no está instalado${NC}"
    echo ""
    echo "Por favor instala Python 3.10 o superior:"
    echo "  Ubuntu/Debian: sudo apt-get install python3"
    echo "  macOS: brew install python3"
    echo ""
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}✅ Python $PYTHON_VERSION detectado${NC}"

# Verificar Tkinter
echo -e "${BLUE}🔍 Verificando Tkinter...${NC}"
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo -e "${YELLOW}⚠️ Tkinter no está instalado${NC}"
    echo ""
    echo "Instalando Tkinter:"
    
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        sudo apt-get install -y python3-tk
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "En macOS, Tkinter debería venir con Python."
        echo "Si no funciona, reinstala Python con: brew reinstall python3"
    fi
fi

echo -e "${GREEN}✅ Tkinter disponible${NC}"

# Verificar dependencias
echo -e "${BLUE}🔍 Verificando dependencias...${NC}"
if [ ! -f "requirements.txt" ]; then
    echo -e "${YELLOW}⚠️ requirements.txt no encontrado${NC}"
else
    # Instalar dependencias si es necesario
    pip3 install -r requirements.txt --quiet 2>/dev/null
    echo -e "${GREEN}✅ Dependencias verificadas${NC}"
fi

# Ejecutar GUI
echo ""
echo -e "${GREEN}🚀 Iniciando Panel de Control...${NC}"
echo ""

python3 gui_main.py

# Verificar código de salida
if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}❌ Error al ejecutar el panel${NC}"
    echo ""
    echo "Posibles soluciones:"
    echo "  1. Instala las dependencias: pip3 install -r requirements.txt"
    echo "  2. Verifica que estás en el directorio correcto"
    echo "  3. Revisa el archivo GUI_README.md para más ayuda"
    echo ""
    read -p "Presiona Enter para salir..."
fi
