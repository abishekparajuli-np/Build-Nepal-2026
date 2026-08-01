#!/bin/bash
# Quick Demo Setup Script for Hackathon Judges
# This sets up everything needed to run FarmWatch in 60 seconds

set -e

echo "🚀 FarmWatch Quick Demo Setup"
echo "================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10+"
    exit 1
fi

# Check if Node is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 18+"
    exit 1
fi

echo "✅ Python $(python3 --version) found"
echo "✅ Node $(node --version) found"
echo ""

# Backend setup
echo "📦 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "   Creating virtual environment..."
    python3 -m venv venv
fi

echo "   Activating virtual environment..."
source venv/bin/activate

echo "   Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt || echo "⚠️  Some packages may have failed - continuing..."

echo "   Generating demo data..."
cd ..
python3 generate_demo_data.py

echo "✅ Backend ready!"
echo ""

# Frontend setup
echo "📦 Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "   Installing npm dependencies..."
    npm install --silent
fi

echo "✅ Frontend ready!"
echo ""

# Start servers
echo "🎉 Setup complete! Starting servers..."
echo ""
echo "================================"
echo "FarmWatch is starting..."
echo "================================"
echo ""
echo "Backend API: http://localhost:5001"
echo "Frontend UI: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start backend in background
cd ../backend
source venv/bin/activate
python3 app.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend
cd ../frontend
npm run dev &
FRONTEND_PID=$!

# Trap Ctrl+C
trap "echo ''; echo 'Stopping servers...'; kill $BACKEND_PID $FRONTEND_PID; exit" INT

# Wait for both processes
wait
