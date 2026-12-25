#!/usr/bin/env python3
"""
Digital Judiciary Case Management and Court Record Database System
Course: DATABASE MANAGEMENT SYSTEMS (CD252IA)
Application Entry Point for Windows VS Code Environment
"""
import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    # Production constraint: FLASK_DEBUG=0 unless development environment
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    print(f"Starting Digital Judiciary Application on port {port} (Debug: {debug_mode})...")
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
