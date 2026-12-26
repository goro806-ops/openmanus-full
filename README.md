# openmanus-full

OpenManus repository mirror and Render deployment setup.

> This is a lightweight mirror of [FoundationAgents/OpenManus](https://github.com/FoundationAgents/OpenManus) prepared for easy deployment.

## Quick Start (local)

1. Copy config:
   ```bash
   cp config/config.example.toml config/config.toml
   # Edit config.toml and add your LLM API key
   ```

2. Install:
   ```bash
   pip install -r requirements.txt
   # or: uv pip install -r requirements.txt
   ```

3. Run:
   ```bash
   python main.py
   ```

## Render Deployment

The `render.yaml` is included for one-click deploy on Render. Set the environment variables for your LLM provider in the Render dashboard.

Original project: https://github.com/FoundationAgents/OpenManus
