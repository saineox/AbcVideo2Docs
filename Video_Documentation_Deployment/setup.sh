#!/bin/bash
# Video Documentation Project - Linux/macOS Setup Script
# Automatically installs dependencies and verifies setup

echo "================================================"
echo "Video Documentation Project - Setup"
echo "================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "[INFO] Python detected:"
python3 --version
echo ""

# Upgrade pip
echo "[INFO] Upgrading pip..."
python3 -m pip install --upgrade pip
echo ""

# Install requirements
echo "[INFO] Installing dependencies from requirements.txt..."
pip3 install -r requirements.txt
echo ""

# Check hardware acceleration support
echo "[INFO] Checking hardware acceleration support..."
python3 check_hardware.py
echo ""

# Create necessary directories
echo "[INFO] Creating directories..."
mkdir -p inputs outputs logs
echo "Created: inputs, outputs, logs"
echo ""

echo "================================================"
echo "Setup Complete!"
echo "================================================"
echo ""
echo "Next steps:"
echo "1. Place your video files in the 'inputs' folder"
echo "2. Edit 'config/settings.json' if needed"
echo "3. Run: python3 main.py"
echo ""
