import asyncio
import random
import httpx

BASE_URL = "http://127.0.0.1:8000"
FAULTS = ["db_lock", "latency_spike", "corrupt_cache", "connection_leak"]
ITEMS = ["Sonar Sensor", "Thruster Blade", "Titanium Hull", "Battery Cell"]


async def simulate_customer_traffic(client: httpx.AsyncClient):
    while True:
        try:
            payload = {
                "item": random.choice(ITEMS),
                "amount": round(random.uniform(50.0, 500.0), 2),
            }
            resp = await client.post(f"{BASE_URL}/orders", json=payload, timeout=5.0)
            if resp.status_code == 200:
                print(f"[TRAFFIC] Order succeeded: {resp.json()}")
            else:
                print(f"[TRAFFIC] Order failed ({resp.status_code}): {resp.text}")
        except Exception as e:
            print(f"[TRAFFIC] Request error: {e}")

        await asyncio.sleep(2.0)


async def inject_random_chaos(client: httpx.AsyncClient):
    await asyncio.sleep(8.0)  # Let service run cleanly for 8s first
    while True:
        fault = random.choice(FAULTS)
        try:
            await client.post(f"{BASE_URL}/admin/inject_chaos", params={"fault_type": fault})
            print(f"\n>>> [CHAOS MONKEY] Injected fault: {fault} <<<\n")
        except Exception as e:
            print(f"[CHAOS MONKEY] Failed to inject chaos: {e}")

        # Inject a new fault every 15 to 25 seconds
        await asyncio.sleep(random.uniform(15.0, 25.0))


async def run_environment():
    async with httpx.AsyncClient() as client:
        await asyncio.gather(
            simulate_customer_traffic(client),
            inject_random_chaos(client),
        )


if __name__ == "__main__":
    asyncio.run(run_environment())
