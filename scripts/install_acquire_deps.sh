#!/bin/bash
# Install dependencies for auto-acquisition script
# Run with: bash scripts/install_acquire_deps.sh

echo "=== Installing Auto-Acquisition Dependencies ==="
echo ""

# Check if we're in a virtual environment
if [ -n "$VIRTUAL_ENV" ]; then
    echo "✓ Virtual environment detected: $VIRTUAL_ENV"
    echo "Installing to virtual environment..."
    pip install requests pyyaml python-slugify
else
    echo "⚠️  No virtual environment detected"
    echo "Installing to user site-packages..."
    python3 -m pip install --user requests pyyaml python-slugify
fi

echo ""
echo "=== Verifying Installation ==="
python -c "import requests; import yaml; from slugify import slugify; print('✓ All dependencies installed successfully')" 2>/dev/null || \
python3 -c "import requests; import yaml; from slugify import slugify; print('✓ All dependencies installed successfully')"

echo ""
echo "=== Testing Acquire Script ==="
if [ -n "$VIRTUAL_ENV" ]; then
    python scripts/acquire_sources.py --help | head -5
else
    python3 scripts/acquire_sources.py --help | head -5
fi

echo ""
echo "✓ Installation complete!"
echo ""
echo "Run the script with:"
if [ -n "$VIRTUAL_ENV" ]; then
    echo "  python scripts/acquire_sources.py --dry-run"
else
    echo "  python3 scripts/acquire_sources.py --dry-run"
fi
