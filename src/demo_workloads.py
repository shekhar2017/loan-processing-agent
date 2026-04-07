"""
Demo Workload Runner for Loan Processing Agent
Provides interactive and batch demo scenarios for showcasing the multi-agent system.
"""
import asyncio
import json
import httpx
import argparse
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.markdown import Markdown
from rich.syntax import Syntax

console = Console()

# Default endpoints
DEFAULT_BASE_URL = "http://localhost:8000"
CHAT_ENDPOINT = "/api/orchestrate"
HEALTH_ENDPOINT = "/health"


class DemoWorkloadRunner:
    """Runs demo workloads against the loan processing agent."""
    
    def __init__(self, base_url: str = DEFAULT_BASE_URL):
        self.base_url = base_url
        self.scenarios = self._load_scenarios()
        self.results: List[Dict] = []
    
    def _load_scenarios(self) -> Dict:
        """Load test scenarios from JSON file."""
        scenarios_path = Path(__file__).parent / "test_scenarios.json"
        with open(scenarios_path, "r") as f:
            return json.load(f)
    
    async def health_check(self) -> bool:
        """Check if the agent API is healthy."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}{HEALTH_ENDPOINT}", timeout=10)
                return response.status_code == 200
        except Exception as e:
            console.print(f"[red]Health check failed: {e}[/red]")
            return False
    
    async def run_scenario(self, scenario: Dict, verbose: bool = True) -> Dict:
        """Run a single scenario and return results."""
        scenario_id = scenario.get("id", "unknown")
        scenario_name = scenario.get("name", "Unknown Scenario")
        request_text = scenario.get("request", "")
        
        if verbose:
            console.print(Panel(
                f"[bold blue]{scenario_name}[/bold blue]\n\n"
                f"[dim]{scenario.get('description', '')}[/dim]\n\n"
                f"[yellow]Request:[/yellow] {request_text}",
                title=f"Scenario: {scenario_id}",
                border_style="blue"
            ))
        
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}{CHAT_ENDPOINT}",
                    json={"message": request_text},
                    timeout=120  # Allow longer timeout for complex scenarios
                )
                
                duration = time.time() - start_time
                
                if response.status_code == 200:
                    result_data = response.json()
                    
                    result = {
                        "scenario_id": scenario_id,
                        "scenario_name": scenario_name,
                        "success": result_data.get("success", True),
                        "duration_seconds": duration,
                        "response": result_data,
                        "expected_flow": scenario.get("expected_flow", []),
                        "actual_flow": result_data.get("execution_order", []),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    if verbose:
                        self._display_result(result)
                    
                    return result
                else:
                    error_result = {
                        "scenario_id": scenario_id,
                        "scenario_name": scenario_name,
                        "success": False,
                        "duration_seconds": duration,
                        "error": f"HTTP {response.status_code}: {response.text}",
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    if verbose:
                        console.print(f"[red]Error: {error_result['error']}[/red]")
                    
                    return error_result
                    
        except Exception as e:
            duration = time.time() - start_time
            error_result = {
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "success": False,
                "duration_seconds": duration,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            
            if verbose:
                console.print(f"[red]Exception: {e}[/red]")
            
            return error_result
    
    def _display_result(self, result: Dict) -> None:
        """Display a scenario result in a formatted way."""
        success = result.get("success", False)
        duration = result.get("duration_seconds", 0)
        
        status_color = "green" if success else "red"
        status_text = "✓ SUCCESS" if success else "✗ FAILED"
        
        console.print(f"\n[{status_color}]{status_text}[/{status_color}] in {duration:.2f}s")
        
        response = result.get("response", {})
        
        # Show execution flow
        actual_flow = result.get("actual_flow", [])
        expected_flow = result.get("expected_flow", [])
        
        if actual_flow:
            flow_match = actual_flow == expected_flow if expected_flow else True
            flow_color = "green" if flow_match else "yellow"
            console.print(f"[{flow_color}]Execution Flow:[/{flow_color}] {' → '.join(actual_flow)}")
        
        # Show final response summary
        final_response = response.get("final_response", "")
        if final_response and len(final_response) < 500:
            console.print(Panel(final_response, title="Agent Response", border_style="dim"))
        elif final_response:
            console.print(Panel(final_response[:500] + "...", title="Agent Response (truncated)", border_style="dim"))
        
        console.print("─" * 80)
    
    def list_scenarios(self) -> None:
        """Display all available scenarios."""
        table = Table(title="Available Demo Scenarios", show_lines=True)
        table.add_column("ID", style="cyan", width=20)
        table.add_column("Name", style="green", width=35)
        table.add_column("Flow", style="yellow", width=50)
        
        for scenario in self.scenarios.get("scenarios", []):
            flow = " → ".join(scenario.get("expected_flow", []))
            table.add_row(
                scenario.get("id", ""),
                scenario.get("name", ""),
                flow or "N/A"
            )
        
        console.print(table)
        
        # Show edge cases
        console.print("\n[bold]Edge Cases:[/bold]")
        for edge in self.scenarios.get("edge_cases", []):
            console.print(f"  • [cyan]{edge.get('id')}[/cyan]: {edge.get('name')}")
    
    async def run_demo(self, scenario_id: Optional[str] = None, all_scenarios: bool = False) -> None:
        """Run demo scenario(s)."""
        
        # Health check first
        with console.status("[bold green]Checking agent health...", spinner="dots"):
            healthy = await self.health_check()
        
        if not healthy:
            console.print("[red]Agent API is not available. Start the agent first with:[/red]")
            console.print("[yellow]  uvicorn app:app --reload[/yellow]")
            return
        
        console.print("[green]✓ Agent API is healthy[/green]\n")
        
        scenarios_to_run = []
        
        if all_scenarios:
            scenarios_to_run = self.scenarios.get("scenarios", [])
        elif scenario_id:
            # Find specific scenario
            for scenario in self.scenarios.get("scenarios", []):
                if scenario.get("id") == scenario_id:
                    scenarios_to_run = [scenario]
                    break
            
            # Check edge cases too
            if not scenarios_to_run:
                for scenario in self.scenarios.get("edge_cases", []):
                    if scenario.get("id") == scenario_id:
                        scenarios_to_run = [scenario]
                        break
            
            if not scenarios_to_run:
                console.print(f"[red]Scenario '{scenario_id}' not found[/red]")
                self.list_scenarios()
                return
        else:
            # Interactive selection
            self.list_scenarios()
            console.print("\n[bold]Enter scenario ID to run (or 'all' for all scenarios):[/bold]")
            choice = input("> ").strip()
            
            if choice.lower() == "all":
                scenarios_to_run = self.scenarios.get("scenarios", [])
            else:
                return await self.run_demo(scenario_id=choice)
        
        # Run scenarios
        console.print(f"\n[bold green]Running {len(scenarios_to_run)} scenario(s)...[/bold green]\n")
        
        for scenario in scenarios_to_run:
            result = await self.run_scenario(scenario)
            self.results.append(result)
            await asyncio.sleep(1)  # Brief pause between scenarios
        
        # Summary
        self._display_summary()
    
    def _display_summary(self) -> None:
        """Display summary of all run scenarios."""
        if not self.results:
            return
        
        console.print("\n" + "=" * 80)
        console.print("[bold]DEMO SUMMARY[/bold]")
        console.print("=" * 80)
        
        success_count = sum(1 for r in self.results if r.get("success"))
        total_count = len(self.results)
        total_duration = sum(r.get("duration_seconds", 0) for r in self.results)
        
        table = Table(show_header=True)
        table.add_column("Scenario", style="cyan")
        table.add_column("Status", style="bold")
        table.add_column("Duration", justify="right")
        
        for result in self.results:
            status = "[green]✓ PASS[/green]" if result.get("success") else "[red]✗ FAIL[/red]"
            duration = f"{result.get('duration_seconds', 0):.2f}s"
            table.add_row(result.get("scenario_name", ""), status, duration)
        
        console.print(table)
        
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        console.print(f"\n[bold]Results:[/bold] {success_count}/{total_count} passed ({success_rate:.1f}%)")
        console.print(f"[bold]Total Duration:[/bold] {total_duration:.2f}s")
        console.print(f"[bold]Average per Scenario:[/bold] {total_duration/total_count:.2f}s" if total_count > 0 else "")
    
    async def run_stress_test(self, scenario_id: str = "concurrent_applications") -> None:
        """Run stress test scenarios."""
        stress_scenarios = self.scenarios.get("stress_test_scenarios", [])
        
        stress_config = None
        for s in stress_scenarios:
            if s.get("id") == scenario_id:
                stress_config = s
                break
        
        if not stress_config:
            console.print(f"[red]Stress test '{scenario_id}' not found[/red]")
            return
        
        console.print(Panel(
            f"[bold red]STRESS TEST: {stress_config.get('name')}[/bold red]\n\n"
            f"{stress_config.get('description', '')}",
            border_style="red"
        ))
        
        # Get scenarios to use
        scenario_ids = stress_config.get("scenario_ids", ["standard_mortgage"])
        base_scenarios = [s for s in self.scenarios.get("scenarios", []) if s.get("id") in scenario_ids]
        
        concurrent_count = stress_config.get("concurrent_count", 5)
        
        console.print(f"\n[yellow]Running {concurrent_count} concurrent requests...[/yellow]\n")
        
        # Create tasks
        tasks = []
        for i in range(concurrent_count):
            scenario = random.choice(base_scenarios).copy()
            scenario["id"] = f"{scenario['id']}_{i+1}"
            scenario["name"] = f"{scenario['name']} (Instance {i+1})"
            tasks.append(self.run_scenario(scenario, verbose=False))
        
        # Run concurrently
        start_time = time.time()
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task(f"Processing {concurrent_count} requests...", total=None)
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_duration = time.time() - start_time
        
        # Process results
        success_count = 0
        for result in results:
            if isinstance(result, dict) and result.get("success"):
                success_count += 1
            self.results.append(result if isinstance(result, dict) else {"error": str(result)})
        
        console.print(f"\n[bold]Stress Test Results:[/bold]")
        console.print(f"  • Total Requests: {concurrent_count}")
        console.print(f"  • Successful: [green]{success_count}[/green]")
        console.print(f"  • Failed: [red]{concurrent_count - success_count}[/red]")
        console.print(f"  • Total Duration: {total_duration:.2f}s")
        console.print(f"  • Throughput: {concurrent_count / total_duration:.2f} requests/sec")


async def main():
    parser = argparse.ArgumentParser(description="Loan Processing Agent Demo Workload Runner")
    parser.add_argument("--url", default=DEFAULT_BASE_URL, help="Base URL of the agent API")
    parser.add_argument("--scenario", "-s", help="Specific scenario ID to run")
    parser.add_argument("--all", action="store_true", help="Run all scenarios")
    parser.add_argument("--list", "-l", action="store_true", help="List all available scenarios")
    parser.add_argument("--stress", action="store_true", help="Run stress test")
    parser.add_argument("--stress-type", default="concurrent_applications", help="Type of stress test")
    
    args = parser.parse_args()
    
    runner = DemoWorkloadRunner(base_url=args.url)
    
    console.print(Panel(
        "[bold cyan]Loan Processing Agent - Demo Workload Runner[/bold cyan]\n\n"
        "This tool runs pre-configured demo scenarios to showcase the multi-agent\n"
        "loan processing system's capabilities.",
        border_style="cyan"
    ))
    
    if args.list:
        runner.list_scenarios()
    elif args.stress:
        await runner.run_stress_test(args.stress_type)
    elif args.all:
        await runner.run_demo(all_scenarios=True)
    elif args.scenario:
        await runner.run_demo(scenario_id=args.scenario)
    else:
        await runner.run_demo()


if __name__ == "__main__":
    asyncio.run(main())
