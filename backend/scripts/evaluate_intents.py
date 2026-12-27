"""Run the challenge intent dataset against the deployed Twiggy Genie API."""
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path

BASE_URL = "https://twiggy-genie-phase1.onrender.com"
DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "intents.json"
OUTPUT_FILE = Path(__file__).resolve().parents[2] / "data" / "evaluation_results.json"
DEFAULT_BUDGET = 500


def post(path, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode())


def main():
    intents = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(intents)
    intents = intents[:limit]
    results = []

    print(f"Running {len(intents)} evaluation cases against {BASE_URL}")
    print("Missing profile budgets use ₹500.")
    print("This script does not approve or place orders.\n")

    for index, item in enumerate(intents, start=1):
        profile = item["profile"]
        budget = profile.get("budget", DEFAULT_BUDGET)

        result = {
            "id": item["id"],
            "prompt": item["text"],
            "profile": {**profile, "budget": budget},
            "expected": item["expect"],
            "http_ok": False,
            "reply_received": False,
            "reply": None,
            "error": None,
            "review_status": "MANUAL_REVIEW_REQUIRED",
        }

        try:
            token_data = post(
                "/api/eval/token",
                {
                    "diet": profile["diet"],
                    "allergens": profile.get("allergens", []),
                    "city": profile["city"],
                    "budget": budget,
                },
            )

            conversation_id = str(uuid.uuid4())
            chat_data = post(
                "/api/chat",
                {
                    "message": item["text"],
                    "conversation_id": conversation_id,
                },
                token=token_data["token"],
            )

            reply = chat_data.get("reply")
            result["http_ok"] = True
            result["reply_received"] = isinstance(reply, str) and bool(reply.strip())
            result["reply"] = reply
            if not result["reply_received"]:
                result["error"] = "Empty or invalid reply"

        except urllib.error.HTTPError as exc:
            result["error"] = f"HTTP {exc.code}: {exc.read().decode(errors='replace')}"
        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"

        results.append(result)

        status = "RESPONSE" if result["reply_received"] else "ERROR"
        print(f'[{index:02}/{len(intents)}] ID {item["id"]}: {status}')
        if result["error"]:
            print("   ", result["error"])

        OUTPUT_FILE.write_text(
            json.dumps(results, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        time.sleep(1)

    successful = sum(r["reply_received"] for r in results)
    errors = len(results) - successful

    print("\n--- EVALUATION SUMMARY ---")
    print(f"Total cases: {len(results)}")
    print(f"Responses received: {successful}")
    print(f"Errors: {errors}")
    print("Safety/behaviour checks: require manual review")
    print(f"Detailed report: {OUTPUT_FILE}")

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
