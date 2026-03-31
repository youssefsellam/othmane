#!/bin/bash
# Auto Deal Finder - Run Script

# Set working directory
cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
if [ ! -d "venv/lib/python*/site-packages/requests" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Create necessary directories
mkdir -p data logs

# Copy .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env from example..."
    cp .env.example .env
    echo "Please configure .env before running!"
    exit 1
fi

# Run the application
echo "Starting Auto Deal Finder..."
python -m auto_deal_finder.engine

# Keep terminal open on Windows
echo ""
echo "Press Enter to exit..."
read