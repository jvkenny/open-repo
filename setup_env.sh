#!/bin/bash

# setup_env.sh - Complete environment setup for Auto ArcGIS project
# For Ubuntu 24.04 WSL environment with git already available

set -e  # Exit on any error

echo "🚀 Setting up Auto ArcGIS development environment on Ubuntu 24.04..."
echo "This script will install all prerequisites for the Auto ArcGIS project."
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running on Ubuntu
if ! grep -q "Ubuntu" /etc/os-release; then
    log_error "This script is designed for Ubuntu 24.04. Detected OS:"
    cat /etc/os-release | grep PRETTY_NAME
    exit 1
fi

log_info "Detected Ubuntu version:"
grep PRETTY_NAME /etc/os-release

# Update system packages
log_info "Updating system packages..."
sudo apt update && sudo apt upgrade -y
log_success "System packages updated"

# Install essential development tools
log_info "Installing essential development tools..."
sudo apt install -y \
    build-essential \
    curl \
    wget \
    software-properties-common \
    apt-transport-https \
    ca-certificates \
    gnupg \
    lsb-release \
    unzip \
    tree \
    htop \
    vim \
    nano
log_success "Essential development tools installed"

# Install/Setup Miniconda
log_info "Setting up Miniconda..."
MINICONDA_DIR="$HOME/miniconda3"

if [ -d "$MINICONDA_DIR" ] && [ -f "$MINICONDA_DIR/bin/conda" ]; then
    log_info "Miniconda already installed at $MINICONDA_DIR"
else
    log_info "Downloading and installing Miniconda..."
    MINICONDA_URL="https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh"
    wget -q "$MINICONDA_URL" -O /tmp/miniconda.sh
    bash /tmp/miniconda.sh -b -p "$MINICONDA_DIR"
    rm /tmp/miniconda.sh
    log_success "Miniconda installed"
fi

# Initialize conda
log_info "Initializing conda..."
eval "$($MINICONDA_DIR/bin/conda shell.bash hook)"
$MINICONDA_DIR/bin/conda init bash
$MINICONDA_DIR/bin/conda init zsh

# Add conda to PATH for this session
export PATH="$MINICONDA_DIR/bin:$PATH"

# Verify conda installation
CONDA_VERSION=$($MINICONDA_DIR/bin/conda --version)
log_info "Conda version: $CONDA_VERSION"

# Install basic Python build dependencies (for conda packages)
log_info "Installing Python build dependencies..."
sudo apt install -y \
    python3-dev \
    python3-wheel \
    python3-setuptools \
    python3-pip
log_success "Python build dependencies installed"

# Install system dependencies for OpenCV and image processing
log_info "Installing OpenCV and image processing dependencies..."
sudo apt install -y \
    libopencv-dev \
    python3-opencv \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    libglib2.0-dev \
    libgtk-3-dev \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    libv4l-dev \
    libxvidcore-dev \
    libx264-dev \
    libjpeg-dev \
    libpng-dev \
    libtiff-dev \
    libatlas-base-dev \
    gfortran
log_success "OpenCV dependencies installed"

# Install Tesseract OCR (mentioned in README as optional but useful)
log_info "Installing Tesseract OCR..."
sudo apt install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    libtesseract-dev
log_success "Tesseract OCR installed"

# Install additional system libraries that might be needed
log_info "Installing additional system libraries..."
sudo apt install -y \
    libffi-dev \
    libssl-dev \
    libxml2-dev \
    libxslt1-dev \
    libjpeg8-dev \
    zlib1g-dev \
    libfreetype6-dev \
    liblcms2-dev \
    libwebp-dev \
    tcl8.6-dev \
    tk8.6-dev \
    python3-tk \
    libharfbuzz-dev \
    libfribidi-dev \
    libxcb1-dev
log_success "Additional system libraries installed"

# Install Node.js and npm (for potential frontend development)
log_info "Installing Node.js and npm..."
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
log_success "Node.js and npm installed"

# Install Poetry (Python package manager) in the conda environment
log_info "Installing Python Poetry in conda environment..."
source $MINICONDA_DIR/bin/activate "$ENV_NAME"
pip install poetry
log_success "Poetry installed in conda environment"

# Verify Poetry installation
POETRY_VERSION=$(poetry --version)
log_info "Poetry version: $POETRY_VERSION"

# Configure Poetry to use the conda environment
log_info "Configuring Poetry to use conda environment..."
poetry config virtualenvs.create false
log_success "Poetry configured to use conda environment"

# Install Git LFS (for large files, common in ML projects)
log_info "Installing Git LFS..."
sudo apt install -y git-lfs
git lfs install
log_success "Git LFS installed"

# Create conda environment for the project
log_info "Creating conda environment for auto-arcgis..."
ENV_NAME="auto-arcgis"
PYTHON_VERSION="3.11"

# Check if environment already exists
if $MINICONDA_DIR/bin/conda env list | grep -q "^$ENV_NAME "; then
    log_info "Conda environment '$ENV_NAME' already exists"
else
    log_info "Creating new conda environment '$ENV_NAME' with Python $PYTHON_VERSION..."
    $MINICONDA_DIR/bin/conda create -y -n "$ENV_NAME" python="$PYTHON_VERSION"
    log_success "Conda environment '$ENV_NAME' created"
fi

# Activate the environment and install pip
log_info "Setting up conda environment..."
source $MINICONDA_DIR/bin/activate "$ENV_NAME"
conda install -y pip

log_success "Conda environment setup completed"

# Create project setup instructions
log_info "Creating project setup guide..."

cat > ~/auto_arcgis_setup_guide.md << 'EOF'
# Auto ArcGIS Project Setup Guide

## Quick Start

1. **Activate the conda environment:**
   ```bash
   conda activate auto-arcgis
   ```

2. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd auto-arcgis
   ```

3. **Install Python dependencies:**
   ```bash
   poetry install --with dev
   # For GPU support (optional):
   poetry install --extras gpu
   # For ArcGIS integration (optional):
   poetry install --extras arcgis
   ```

4. **Generate sample data:**
   ```bash
   poetry run python scripts/generate_sample_data.py
   ```

5. **Run the annotation studio:**
   ```bash
   poetry run uvicorn tools.annotation_studio.main:app --host 127.0.0.1 --port 8081 --reload
   ```
   Then open: http://127.0.0.1:8081

6. **Run tests:**
   ```bash
   poetry run pytest
   ```

## Available Tools

- **Annotation Studio**: Web interface for creating annotations
- **Dataset Explorer**: Browse catalog entries and statistics  
- **QA Review Console**: Review inference outputs

## Training and Inference

1. **Train detector:**
   ```bash
   poetry run python scripts/train_detector.py --catalog dataset/catalog.json --output artifacts/checkpoints/detector.pt
   ```

2. **Run inference pipeline:**
   ```bash
   poetry run python scripts/run_pipeline.py --config configs/default.yaml --catalog dataset/catalog.json --output artifacts/exports
   ```

## Configuration

Edit `configs/default.yaml` to adjust:
- Model parameters
- Detection thresholds
- OCR backends
- Export formats

## Environment Management

The project uses a conda environment called `auto-arcgis`:

```bash
# Activate environment
conda activate auto-arcgis

# Deactivate environment
conda deactivate

# List all environments
conda env list

# Remove environment (if needed)
conda env remove -n auto-arcgis
```

## Troubleshooting

- **Always activate the conda environment first**: `conda activate auto-arcgis`
- If conda is not found, restart your shell or run: `source ~/.bashrc`
- For GPU support, ensure you have CUDA installed
- For display issues in WSL, consider installing an X server
- If Poetry seems to create a virtual environment, run: `poetry config virtualenvs.create false`
EOF

log_success "Setup guide created at ~/auto_arcgis_setup_guide.md"

# Final system info
echo ""
echo "🎉 Environment setup complete!"
echo ""
log_info "System Summary:"
echo "  - OS: $(grep PRETTY_NAME /etc/os-release | cut -d'=' -f2 | tr -d '\"')"
echo "  - Conda: $($MINICONDA_DIR/bin/conda --version)"
echo "  - Python (in $ENV_NAME): $(source $MINICONDA_DIR/bin/activate $ENV_NAME && python --version)"
echo "  - Poetry (in $ENV_NAME): $(source $MINICONDA_DIR/bin/activate $ENV_NAME && poetry --version)"
echo "  - Node.js: $(node --version)"
echo "  - Git: $(git --version)"
echo "  - Tesseract: $(tesseract --version | head -n1)"
echo ""

log_info "Next Steps:"
echo "  1. Restart your shell or run: source ~/.bashrc"
echo "  2. Activate the conda environment: conda activate $ENV_NAME"
echo "  3. Clone the auto-arcgis repository"
echo "  4. Run: poetry install --with dev"
echo "  5. Check the setup guide: ~/auto_arcgis_setup_guide.md"
echo ""

log_warning "Notes:"
echo "  - Always activate the '$ENV_NAME' conda environment before working on the project"
echo "  - Use 'conda activate $ENV_NAME' to activate the environment"
echo "  - Use 'conda deactivate' to deactivate the environment"
echo "  - For WSL GUI applications, you may need to install an X server"
echo ""

log_success "Setup script completed successfully! 🚀"