#!/bin/bash
# Streamlit UI launcher for Personal Research Portal
# Usage: ./run_ui.sh

# Get script directory (project root)
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set PYTHONPATH to include project root
export PYTHONPATH="$PROJECT_ROOT:$PYTHONPATH"

# Activate virtual environment if it exists
if [ -d "$PROJECT_ROOT/.venv" ]; then
    echo "Activating virtual environment..."
    source "$PROJECT_ROOT/.venv/bin/activate"
fi

# Check if streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "Error: Streamlit not found. Please install dependencies:"
    echo "  pip install -r requirements.txt"
    exit 1
fi

echo "Starting Personal Research Portal UI..."
echo "Project root: $PROJECT_ROOT"
echo "PYTHONPATH: $PYTHONPATH"
echo ""

# Run Streamlit
streamlit run "$PROJECT_ROOT/src/app/app.py"
