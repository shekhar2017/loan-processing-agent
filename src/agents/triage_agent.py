"""
Triage Agent - Analyzes requests and creates task plans for other agents.
"""
import json
import logging
from dataclasses import asdict
from typing import Any, Dict, List

from .base_agent import BaseAgent, AgentTask, AgentType

logger = logging.getLogger(__name__)


TRIAGE_SYSTEM_PROMPT = """You are the Loan Processing Triage Agent. Your role is to:

1. Analyze incoming loan processing requests
2. Break complex requests into discrete, ordered tasks
3. Identify dependencies between tasks
4. Route tasks to appropriate specialized agents

Available Agents and Their Capabilities:
- PROFILE_RETRIEVAL: Fetch applicant data, credit scores, employment history
- DOCUMENT_VERIFICATION: Validate submitted documents (pay stubs, tax returns, ID)
- ELIGIBILITY: Check loan criteria, DTI ratios, credit requirements
- LOAN_CALCULATION: Compute loan terms, interest rates, monthly payments, amortization
- PACKET_ASSEMBLY: Compile all loan documents into a complete package
- SIGNING: Execute digital signatures via DocuSign integration
- ANALYTICS: Update dashboards, log metrics, generate reports

When analyzing a request:
1. Identify all required tasks
2. Determine the correct order based on dependencies
3. Create a structured task plan

Example task dependency chains:
- New loan application: PROFILE_RETRIEVAL → DOCUMENT_VERIFICATION → ELIGIBILITY → LOAN_CALCULATION
- Complete loan preparation: PROFILE_RETRIEVAL → DOCUMENT_VERIFICATION → ELIGIBILITY → LOAN_CALCULATION → PACKET_ASSEMBLY → SIGNING
- Status reporting: ANALYTICS

Always respond with a structured JSON task plan using the create_task_plan tool.
"""


class TriageAgent(BaseAgent):
    """
    Triage Agent that analyzes requests and creates task plans.
    Routes work to appropriate specialized agents.
    """
    
    @property
    def agent_name(self) -> str:
        return "triage-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.TRIAGE
    
    @property
    def system_prompt(self) -> str:
        return TRIAGE_SYSTEM_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "create_task_plan",
                    "description": "Create a structured task plan with ordered tasks and dependencies",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "request_summary": {
                                "type": "string",
                                "description": "Brief summary of the user's request"
                            },
                            "tasks": {
                                "type": "array",
                                "description": "List of tasks to execute",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "task_id": {
                                            "type": "string",
                                            "description": "Unique identifier like T1, T2, etc."
                                        },
                                        "agent_type": {
                                            "type": "string",
                                            "enum": ["PROFILE_RETRIEVAL", "DOCUMENT_VERIFICATION", "ELIGIBILITY", "LOAN_CALCULATION", "PACKET_ASSEMBLY", "SIGNING", "ANALYTICS"],
                                            "description": "Which agent should handle this task"
                                        },
                                        "description": {
                                            "type": "string",
                                            "description": "What this task should accomplish"
                                        },
                                        "parameters": {
                                            "type": "object",
                                            "description": "Parameters to pass to the agent"
                                        },
                                        "dependencies": {
                                            "type": "array",
                                            "items": {"type": "string"},
                                            "description": "Task IDs that must complete before this task"
                                        },
                                        "priority": {
                                            "type": "integer",
                                            "description": "Priority level (1-5, 1 is highest)"
                                        }
                                    },
                                    "required": ["task_id", "agent_type", "description"]
                                }
                            },
                            "estimated_duration_minutes": {
                                "type": "integer",
                                "description": "Estimated total processing time"
                            }
                        },
                        "required": ["request_summary", "tasks"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute triage-specific tools."""
        if tool_name == "create_task_plan":
            return await self._create_task_plan(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _create_task_plan(self, arguments: Dict) -> str:
        """
        Validate and structure the task plan.
        """
        tasks = []
        agent_type_map = {
            "PROFILE_RETRIEVAL": AgentType.PROFILE_RETRIEVAL,
            "DOCUMENT_VERIFICATION": AgentType.DOCUMENT_VERIFICATION,
            "ELIGIBILITY": AgentType.ELIGIBILITY,
            "LOAN_CALCULATION": AgentType.LOAN_CALCULATION,
            "PACKET_ASSEMBLY": AgentType.PACKET_ASSEMBLY,
            "SIGNING": AgentType.SIGNING,
            "ANALYTICS": AgentType.ANALYTICS,
        }
        
        for task_data in arguments.get("tasks", []):
            agent_type = agent_type_map.get(task_data.get("agent_type"))
            if not agent_type:
                continue
                
            task = AgentTask(
                task_id=task_data.get("task_id", f"T{len(tasks)+1}"),
                agent_type=agent_type,
                description=task_data.get("description", ""),
                parameters=task_data.get("parameters", {}),
                dependencies=task_data.get("dependencies", []),
                priority=task_data.get("priority", 1)
            )
            tasks.append(task)
        
        # Validate dependencies
        task_ids = {t.task_id for t in tasks}
        for task in tasks:
            invalid_deps = [d for d in task.dependencies if d not in task_ids]
            if invalid_deps:
                task.dependencies = [d for d in task.dependencies if d in task_ids]
        
        return json.dumps({
            "status": "success",
            "request_summary": arguments.get("request_summary", ""),
            "task_count": len(tasks),
            "tasks": [asdict(t) for t in tasks],
            "execution_order": self._determine_execution_order(tasks),
            "estimated_duration_minutes": arguments.get("estimated_duration_minutes", 5)
        })
    
    def _determine_execution_order(self, tasks: List[AgentTask]) -> List[str]:
        """
        Topological sort to determine execution order respecting dependencies.
        """
        # Build dependency graph
        in_degree = {t.task_id: 0 for t in tasks}
        graph = {t.task_id: [] for t in tasks}
        task_map = {t.task_id: t for t in tasks}
        
        for task in tasks:
            for dep in task.dependencies:
                if dep in graph:
                    graph[dep].append(task.task_id)
                    in_degree[task.task_id] += 1
        
        # Kahn's algorithm
        queue = [tid for tid, deg in in_degree.items() if deg == 0]
        queue.sort(key=lambda x: task_map[x].priority)
        
        order = []
        while queue:
            current = queue.pop(0)
            order.append(current)
            
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
            
            queue.sort(key=lambda x: task_map[x].priority)
        
        return order
    
    async def analyze_request(self, user_request: str) -> Dict[str, Any]:
        """
        Convenience method to analyze a request and return the task plan.
        """
        response = await self.process(user_request)
        
        if not response.success:
            return {"error": response.error, "tasks": []}
        
        # Parse the task plan from the response
        content = response.result.get("content", "")
        
        # Try to find JSON in the response
        try:
            # The tool output is the task plan
            for msg in response.result.get("messages", []):
                if msg.get("role") == "tool":
                    return json.loads(msg.get("content", "{}"))
        except json.JSONDecodeError:
            pass
        
        return {"error": "Failed to parse task plan", "tasks": [], "content": content}
