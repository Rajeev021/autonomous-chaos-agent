import argparse
import asyncio
import uvicorn

from environment.mock_service import app
from environment.chaos_monkey import run_environment
from orchestrator import AutonomyOrchestrator

async def start_mock_server():
    config = uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning")
    server = uvicorn.Server(config)
    await server.serve()

async def main(goal: str):
    orchestrator = AutonomyOrchestrator(goal=goal)

    # Boot server first, then run chaos simulation and autonomous agent concurrently
    server_task = asyncio.create_task(start_mock_server())
    await asyncio.sleep(1.5)  # Give Uvicorn 1.5s to bind port 8000

    await asyncio.gather(
        server_task,
        run_environment(),
        orchestrator.run(),
    )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Autonomous Chaos-Recovery Agent")
    parser.add_argument(
        "--goal",
        type=str,
        default="Keep the e-commerce service healthy, process all incoming orders, and maintain zero data corruption.",
        help="Single high-level instruction for the autonomous agent",
    )
    args = parser.parse_args()

    try:
        asyncio.run(main(args.goal))
    except KeyboardInterrupt:
        print("\n🛑 Mission stopped by operator. Check memory/mission_logs.db for full telemetry.")
