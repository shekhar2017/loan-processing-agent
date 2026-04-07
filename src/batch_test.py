"""
Simple Batch Test Script for Loan Processing Agent
No external dependencies required beyond httpx.
"""
import asyncio
import json
import httpx
import sys
import time
from pathlib import Path
from datetime import datetime

BASE_URL = "http://localhost:8000"


async def run_test(scenario: dict, verbose: bool = True) -> dict:
    """Run a single test scenario."""
    scenario_id = scenario.get("id", "unknown")
    request_text = scenario.get("request", "")
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"SCENARIO: {scenario.get('name', scenario_id)}")
        print(f"{'='*60}")
        print(f"Request: {request_text[:100]}...")
    
    start_time = time.time()
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/api/orchestrate",
                json={"message": request_text},
                timeout=120
            )
            
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                success = data.get("success", True)
                
                if verbose:
                    print(f"Status: {'✓ SUCCESS' if success else '✗ FAILED'}")
                    print(f"Duration: {duration:.2f}s")
                    print(f"Execution Flow: {' → '.join(data.get('execution_order', []))}")
                    
                    final_response = data.get("final_response", "")
                    if final_response:
                        print(f"\nResponse Preview:")
                        print(f"  {final_response[:300]}{'...' if len(final_response) > 300 else ''}")
                
                return {
                    "scenario_id": scenario_id,
                    "success": success,
                    "duration": duration,
                    "response": data
                }
            else:
                if verbose:
                    print(f"Status: ✗ HTTP Error {response.status_code}")
                
                return {
                    "scenario_id": scenario_id,
                    "success": False,
                    "duration": duration,
                    "error": f"HTTP {response.status_code}"
                }
                
    except Exception as e:
        duration = time.time() - start_time
        if verbose:
            print(f"Status: ✗ Exception: {e}")
        
        return {
            "scenario_id": scenario_id,
            "success": False,
            "duration": duration,
            "error": str(e)
        }


async def run_batch_tests(scenario_ids: list = None, quick: bool = False):
    """Run batch tests."""
    
    # Load scenarios
    scenarios_path = Path(__file__).parent / "test_scenarios.json"
    with open(scenarios_path, "r") as f:
        all_scenarios = json.load(f)
    
    scenarios = all_scenarios.get("scenarios", [])
    
    # Filter if specific IDs provided
    if scenario_ids:
        scenarios = [s for s in scenarios if s.get("id") in scenario_ids]
    
    # Quick mode - just run first 3
    if quick:
        scenarios = scenarios[:3]
    
    print(f"\n{'#'*60}")
    print(f"# LOAN PROCESSING AGENT - BATCH TEST")
    print(f"# Running {len(scenarios)} scenario(s)")
    print(f"# Started: {datetime.now().isoformat()}")
    print(f"{'#'*60}")
    
    # Health check
    try:
        async with httpx.AsyncClient() as client:
            health = await client.get(f"{BASE_URL}/health", timeout=10)
            if health.status_code != 200:
                print("\n✗ Agent API not healthy. Start with: uvicorn app:app --reload")
                return
    except:
        print("\n✗ Agent API not available. Start with: uvicorn app:app --reload")
        return
    
    print("\n✓ Agent API is healthy")
    
    results = []
    for scenario in scenarios:
        result = await run_test(scenario)
        results.append(result)
        await asyncio.sleep(0.5)  # Small delay between tests
    
    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    
    passed = sum(1 for r in results if r.get("success"))
    failed = len(results) - passed
    total_duration = sum(r.get("duration", 0) for r in results)
    
    print(f"\nTotal: {len(results)} | Passed: {passed} | Failed: {failed}")
    print(f"Total Duration: {total_duration:.2f}s")
    print(f"Average Duration: {total_duration/len(results):.2f}s per scenario")
    
    if failed > 0:
        print("\nFailed Scenarios:")
        for r in results:
            if not r.get("success"):
                print(f"  - {r.get('scenario_id')}: {r.get('error', 'Unknown error')}")
    
    # Save results
    results_file = Path(__file__).parent / "test_results.json"
    with open(results_file, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "total_duration_seconds": total_duration,
            "results": results
        }, f, indent=2, default=str)
    
    print(f"\nResults saved to: {results_file}")
    
    return results


# Quick test scenarios for demos
QUICK_DEMOS = [
    {
        "id": "quick_mortgage",
        "name": "Quick Mortgage Demo",
        "request": "I want to apply for a $400,000 mortgage. My credit score is 750 and I earn $180,000 per year. Please check my eligibility and calculate loan terms."
    },
    {
        "id": "quick_personal",
        "name": "Quick Personal Loan Demo",
        "request": "I need a $10,000 personal loan. Credit score 720, income $65,000. What are my terms?"
    },
    {
        "id": "quick_full_flow",
        "name": "Quick Full Flow Demo",
        "request": "Process my complete mortgage application for $350,000. Run document verification, eligibility check, calculate terms, and prepare the loan packet. Credit score 765, income $150,000."
    }
]


async def run_quick_demo():
    """Run quick demo scenarios."""
    print("\n" + "="*60)
    print("QUICK DEMO MODE")
    print("="*60)
    
    for scenario in QUICK_DEMOS:
        await run_test(scenario)
        await asyncio.sleep(1)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--quick":
            asyncio.run(run_quick_demo())
        elif sys.argv[1] == "--all":
            asyncio.run(run_batch_tests())
        elif sys.argv[1] == "--help":
            print("""
Loan Processing Agent - Batch Test Script

Usage:
    python batch_test.py              # Run quick tests (first 3 scenarios)
    python batch_test.py --quick      # Run quick demo scenarios
    python batch_test.py --all        # Run all scenarios
    python batch_test.py scenario_id  # Run specific scenario(s)
    
Examples:
    python batch_test.py standard_mortgage
    python batch_test.py standard_mortgage personal_loan_quick
""")
        else:
            # Specific scenario IDs
            asyncio.run(run_batch_tests(scenario_ids=sys.argv[1:]))
    else:
        asyncio.run(run_batch_tests(quick=True))
