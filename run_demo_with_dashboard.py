#!/usr/bin/env python3
"""
Run DynoRL Demo with Real-time Dashboard
"""
import asyncio
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
import threading
import signal
import os

def run_dashboard():
    """Run the dashboard server"""
    dashboard_dir = Path(__file__).parent / "dashboard"
    os.chdir(dashboard_dir)
    
    try:
        subprocess.run([sys.executable, "server.py"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Dashboard server stopped")

def run_demo():
    """Run the demo"""
    try:
        subprocess.run([
            sys.executable, "-m", "demo.run_demo", 
            "--duration", "1800", 
            "--workload", "burst"
        ], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Demo stopped")

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n🛑 Shutting down...")
    os._exit(0)

def main():
    """Main function"""
    print("🚀 Starting DynoRL Demo with Real-time Dashboard")
    print("=" * 60)
    
    # Set up signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Start dashboard server in a separate thread
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    
    # Wait a moment for dashboard to start
    print("⏳ Starting dashboard server...")
    time.sleep(3)
    
    # Open browser
    print("🌐 Opening dashboard in browser...")
    webbrowser.open("http://localhost:8000")
    
    print("📊 Dashboard is running at: http://localhost:8000")
    print("🎯 Starting DynoRL demo...")
    print("=" * 60)
    
    try:
        # Run the demo
        run_demo()
    except KeyboardInterrupt:
        print("\n🛑 Demo interrupted")
    finally:
        print("✅ Demo completed")

if __name__ == "__main__":
    main()


