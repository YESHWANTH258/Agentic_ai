import subprocess
import sys
import time

"""
MAIN ORCHESTRATOR
Runs all agents with a single command.

Agents started:
1. hugging.py        (vision + detection)
2. caption.py        (image captioning)
3. alert_listener.py (decision + alerts)
4. csrnet_infer.py   (optional dashboard)

Stop with CTRL+C
"""

AGENTS = [
    ("Vision Agent", "hugging.py"),
    ("Caption Agent", "caption1.py"),
    ("Alert Listener", "listener.py"),
]

OPTIONAL_AGENTS = [
    ("Dashboard", "csrnet_infer.py")
]

processes = []


def start_agent(name, script):
    print(f"🚀 Starting {name}: {script}")
    try:
        p = subprocess.Popen([sys.executable, script])
        processes.append((name, p))
        time.sleep(1)  # slight delay for stability
    except Exception as e:
        print(f"❌ Failed to start {name}: {e}")


if __name__ == "__main__":
    print("\n==============================")
    print("🧠 Agentic Crowd Monitoring System")
    print("==============================\n")

    # Start mandatory agents
    for name, script in AGENTS:
        start_agent(name, script)

    # Ask for dashboard
    choice = input("\nStart dashboard (csrnet_infer.py)? [y/n]: ").strip().lower()
    if choice == 'y':
        for name, script in OPTIONAL_AGENTS:
            start_agent(name, script)

    print("\n✅ All agents are running")
    print("Press CTRL+C to stop all agents")

    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down all agents...")
        for name, p in processes:
            print(f"Stopping {name}")
            p.terminate()
        print("✅ System stopped cleanly")
