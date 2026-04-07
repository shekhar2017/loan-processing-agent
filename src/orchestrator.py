"""
Multi-Agent Orchestrator - Coordinates specialized agents based on triage decisions.
"""
import json
import logging
import uuid
import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
from datetime import datetime

from openai import AsyncAzureOpenAI
from opentelemetry import trace

from guardrails import GuardrailEngine
from agents.base_agent import AgentType, AgentTask, AgentResponse
from agents.triage_agent import TriageAgent
from agents.profile_retrieval_agent import ProfileRetrievalAgent
from agents.document_verification_agent import DocumentVerificationAgent
from agents.eligibility_agent import EligibilityAgent
from agents.loan_calculation_agent import LoanCalculationAgent
from agents.packet_assembly_agent import PacketAssemblyAgent
from agents.signing_agent import SigningAgent
from agents.analytics_agent import AnalyticsAgent
from metrics_store import metrics_store, MetricEvent, MetricType, PipelineStep

logger = logging.getLogger(__name__)


@dataclass
class OrchestrationResult:
    """Result of multi-agent orchestration."""
    success: bool
    request_summary: str
    tasks_executed: List[Dict]
    final_response: str
    agent_responses: Dict[str, AgentResponse]
    execution_order: List[str]
    total_duration_seconds: float
    guardrails_metadata: Dict[str, Any]
    run_id: str = ""  # Pipeline run ID for observability


class MultiAgentOrchestrator:
    """
    Orchestrates multiple specialized agents to process loan requests.
    Uses the Triage Agent to route work and coordinates execution.
    """
    
    def __init__(
        self,
        openai_client: AsyncAzureOpenAI,
        model_deployment: str,
        guardrails_engine: GuardrailEngine,
        tracer: trace.Tracer,
    ):
        self.openai_client = openai_client
        self.model_deployment = model_deployment
        self.guardrails = guardrails_engine
        self.tracer = tracer
        
        # Initialize all agents
        agent_kwargs = {
            "openai_client": openai_client,
            "model_deployment": model_deployment,
            "guardrails_engine": guardrails_engine,
            "tracer": tracer,
        }
        
        self.triage_agent = TriageAgent(**agent_kwargs)
        self.agents = {
            AgentType.PROFILE_RETRIEVAL: ProfileRetrievalAgent(**agent_kwargs),
            AgentType.DOCUMENT_VERIFICATION: DocumentVerificationAgent(**agent_kwargs),
            AgentType.ELIGIBILITY: EligibilityAgent(**agent_kwargs),
            AgentType.LOAN_CALCULATION: LoanCalculationAgent(**agent_kwargs),
            AgentType.PACKET_ASSEMBLY: PacketAssemblyAgent(**agent_kwargs),
            AgentType.SIGNING: SigningAgent(**agent_kwargs),
            AgentType.ANALYTICS: AnalyticsAgent(**agent_kwargs),
        }
        
        logger.info("Multi-Agent Orchestrator initialized with 8 specialized agents")
    
    async def process_request(self, user_message: str, mode: str = "orchestrated") -> OrchestrationResult:
        """
        Process a loan request using multi-agent orchestration.
        
        Args:
            user_message: The user's request
            mode: 'orchestrated' for full triage+routing, 'direct' for single-agent
            
        Returns:
            OrchestrationResult with all agent outputs
        """
        start_time = time.time()
        run_id = f"run-{uuid.uuid4().hex[:12]}"
        
        # Start pipeline tracking
        pipeline_run = metrics_store.start_pipeline(run_id, user_message)
        
        guardrails_metadata = {
            "pii_detected": False,
            "injection_blocked": False,
            "compliance_passed": True,
        }
        
        # Pre-processing guardrails - PII Detection
        pii_result = self.guardrails.detect_pii(user_message)
        metrics_store.record_guardrail_check("pii_detection", passed=not pii_result.has_pii)
        
        if pii_result.has_pii:
            guardrails_metadata["pii_detected"] = True
            guardrails_metadata["pii_types"] = [t.value for t in pii_result.pii_types]
            user_message = pii_result.masked_content
            logger.warning(f"PII detected and masked: {pii_result.pii_types}")
        
        # Pre-processing guardrails - Injection Detection
        injection_check = self.guardrails.check_prompt_injection(user_message)
        metrics_store.record_guardrail_check(
            "injection_detection", 
            passed=not injection_check.is_malicious,
            blocked=injection_check.is_malicious
        )
        
        # Update guardrails in pipeline
        metrics_store.update_guardrails(run_id, guardrails_metadata)
        
        if injection_check.is_malicious:
            guardrails_metadata["injection_blocked"] = True
            guardrails_metadata["injection_reason"] = injection_check.reason
            metrics_store.update_guardrails(run_id, guardrails_metadata)
            
            # Record blocked request
            metrics_store.record_event(MetricEvent(
                id=f"evt-{uuid.uuid4().hex[:8]}",
                event_type=MetricType.REQUEST,
                timestamp=datetime.utcnow(),
                duration_ms=(time.time() - start_time) * 1000,
                success=False,
                metadata={"blocked_reason": "injection_detected"}
            ))
            
            metrics_store.complete_pipeline(
                run_id, 
                success=False, 
                final_response="Request blocked by security guardrails"
            )
            
            return OrchestrationResult(
                success=False,
                request_summary="Request blocked by security guardrails",
                tasks_executed=[],
                final_response="I'm sorry, but I cannot process that request. Please provide a valid loan-related inquiry.",
                agent_responses={},
                execution_order=[],
                total_duration_seconds=time.time() - start_time,
                guardrails_metadata=guardrails_metadata,
                run_id=run_id
            )
        
        # Step 1: Triage the request
        logger.info("Step 1: Triaging request...")
        triage_step = PipelineStep(
            step_id="triage",
            agent_type="triage",
            agent_name="Triage Agent",
            status="running",
            description="Analyzing request and routing to agents"
        )
        metrics_store.add_pipeline_step(run_id, triage_step)
        
        triage_start = time.time()
        task_plan = await self.triage_agent.analyze_request(user_message)
        triage_duration = (time.time() - triage_start) * 1000
        
        metrics_store.record_event(MetricEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            event_type=MetricType.AGENT_EXECUTION,
            timestamp=datetime.utcnow(),
            duration_ms=triage_duration,
            agent_type="triage",
            agent_name="Triage Agent",
            success="error" not in task_plan,
            metadata={"tasks_identified": len(task_plan.get("tasks", []))}
        ))
        
        if "error" in task_plan and not task_plan.get("tasks"):
            logger.error(f"Triage failed: {task_plan.get('error')}")
            metrics_store.update_step_status(
                run_id, "triage", "failed",
                result_summary=f"Error: {task_plan.get('error')}",
                duration_ms=triage_duration
            )
            metrics_store.complete_pipeline(run_id, False, "Triage failed")
            
            return OrchestrationResult(
                success=False,
                request_summary="Failed to analyze request",
                tasks_executed=[],
                final_response=task_plan.get("content", "I was unable to process your request."),
                agent_responses={"triage": self.triage_agent},
                execution_order=["triage"],
                total_duration_seconds=time.time() - start_time,
                guardrails_metadata=guardrails_metadata,
                run_id=run_id
            )
        
        request_summary = task_plan.get("request_summary", "Loan processing request")
        tasks = task_plan.get("tasks", [])
        execution_order = task_plan.get("execution_order", [])
        
        metrics_store.update_step_status(
            run_id, "triage", "completed",
            result_summary=f"Identified {len(tasks)} tasks",
            duration_ms=triage_duration
        )
        
        logger.info(f"Triage identified {len(tasks)} tasks: {execution_order}")
        
        # Add pending steps for all planned tasks
        for task_data in tasks:
            task_id = task_data.get("task_id")
            agent_type_str = task_data.get("agent_type", "")
            step = PipelineStep(
                step_id=task_id,
                agent_type=agent_type_str.lower(),
                agent_name=self._get_agent_display_name(agent_type_str),
                status="pending",
                description=task_data.get("description", "")
            )
            metrics_store.add_pipeline_step(run_id, step)
        
        # Step 2: Execute tasks in order
        agent_responses = {}
        tasks_executed = []
        context = {"previous_results": {}}
        
        for task_id in execution_order:
            # Find the task
            task_data = next((t for t in tasks if t.get("task_id") == task_id), None)
            if not task_data:
                continue
            
            agent_type_str = task_data.get("agent_type", "")
            try:
                agent_type = AgentType(agent_type_str.lower())
            except ValueError:
                logger.warning(f"Unknown agent type: {agent_type_str}")
                continue
            
            agent = self.agents.get(agent_type)
            if not agent:
                logger.warning(f"No agent available for type: {agent_type}")
                continue
            
            # Mark step as running
            metrics_store.update_step_status(run_id, task_id, "running")
            
            # Execute the task
            logger.info(f"Executing task {task_id} with {agent.agent_name}...")
            task_start = time.time()
            
            task_description = task_data.get("description", "")
            task_params = task_data.get("parameters", {})
            
            # Build task-specific prompt
            task_prompt = f"{task_description}"
            if task_params:
                task_prompt += f"\n\nParameters: {json.dumps(task_params)}"
            task_prompt += f"\n\nOriginal request: {user_message}"
            
            response = await agent.process(task_prompt, context)
            task_duration = (time.time() - task_start) * 1000
            
            agent_responses[task_id] = response
            
            # Record agent execution metric
            metrics_store.record_event(MetricEvent(
                id=f"evt-{uuid.uuid4().hex[:8]}",
                event_type=MetricType.AGENT_EXECUTION,
                timestamp=datetime.utcnow(),
                duration_ms=task_duration,
                agent_type=agent_type.value,
                agent_name=agent.agent_name,
                success=response.success,
                metadata={"task_id": task_id, "description": task_description[:100]}
            ))
            
            # Update step status
            result_summary = "Completed successfully" if response.success else (response.error or "Failed")
            metrics_store.update_step_status(
                run_id, task_id, 
                "completed" if response.success else "failed",
                result_summary=result_summary,
                duration_ms=task_duration
            )
            
            tasks_executed.append({
                "task_id": task_id,
                "agent_type": agent_type.value,
                "agent_name": agent.agent_name,
                "success": response.success,
                "description": task_description,
                "duration_ms": task_duration
            })
            
            # Update context for next agent
            if response.success and response.result:
                context["previous_results"][task_id] = {
                    "agent": agent.agent_name,
                    "content": response.result.get("content", "")[:500]  # Limit context size
                }
        
        # Step 3: Compile final response
        final_response = await self._compile_final_response(
            user_message, 
            request_summary, 
            tasks_executed)
        
        # Post-processing guardrails - Compliance Validation
        compliance_result = self.guardrails.validate_compliance(final_response)
        metrics_store.record_guardrail_check(
            "compliance_validation",
            passed=compliance_result.passed
        )
        
        if not compliance_result.passed:
            guardrails_metadata["compliance_passed"] = False
            guardrails_metadata["compliance_violations"] = [v.value for v in compliance_result.violations]
            final_response += "\n\n⚠️ *Compliance Review Required*"
        
        output_pii = self.guardrails.detect_pii(final_response)
        metrics_store.record_guardrail_check("output_pii_detection", passed=not output_pii.has_pii)
        
        if output_pii.has_pii:
            guardrails_metadata["output_pii_masked"] = True
            final_response = output_pii.masked_content
        
        # Update final guardrails status
        metrics_store.update_guardrails(run_id, guardrails_metadata)
        
        # Calculate success
        overall_success = all(t["success"] for t in tasks_executed) if tasks_executed else True
        total_duration = time.time() - start_time
        
        # Record request completion
        metrics_store.record_event(MetricEvent(
            id=f"evt-{uuid.uuid4().hex[:8]}",
            event_type=MetricType.REQUEST,
            timestamp=datetime.utcnow(),
            duration_ms=total_duration * 1000,
            success=overall_success,
            metadata={
                "run_id": run_id,
                "tasks_count": len(tasks_executed),
                "agents_used": list(set(t["agent_type"] for t in tasks_executed))
            }
        ))
        
        # Complete pipeline tracking
        metrics_store.complete_pipeline(run_id, overall_success, final_response)
        
        return OrchestrationResult(
            success=overall_success,
            request_summary=request_summary,
            tasks_executed=tasks_executed,
            final_response=final_response,
            agent_responses=agent_responses,
            execution_order=execution_order,
            total_duration_seconds=total_duration,
            guardrails_metadata=guardrails_metadata,
            run_id=run_id
        )
    
    def _get_agent_display_name(self, agent_type: str) -> str:
        """Get display name for an agent type."""
        names = {
            "profile_retrieval": "Profile Retrieval Agent",
            "document_verification": "Document Verification Agent",
            "eligibility": "Eligibility Agent",
            "loan_calculation": "Loan Calculation Agent",
            "packet_assembly": "Packet Assembly Agent",
            "signing": "Signing Agent",
            "analytics": "Analytics Agent",
            "triage": "Triage Agent"
        }
        return names.get(agent_type.lower(), f"{agent_type.title()} Agent")
    
    async def _compile_final_response(
        self, 
        original_request: str, 
        request_summary: str,
        tasks_executed: List[Dict],
        agent_responses: Dict = None
    ) -> str:
        """
        Compile agent outputs into a coherent final response.
        """
        if not tasks_executed:
            return "I've analyzed your request but couldn't identify specific tasks to execute. Please provide more details about what you need help with."
        
        # Use LLM to synthesize a coherent response
        executed_summary = "\n".join([
            f"- {t['agent_name']}: {t['description']} ({'completed' if t['success'] else 'failed'})"
            for t in tasks_executed
        ])
        
        synthesis_prompt = f"""You are a loan processing assistant. Synthesize the results of multiple specialized agents into a clear, helpful response for the customer.

Original Request: {original_request}

Request Summary: {request_summary}

Tasks Completed:
{executed_summary}

Provide a concise, professional summary of what was accomplished and any next steps. Do not mention the internal agent names or technical details."""

        response = await self.openai_client.chat.completions.create(
            model=self.model_deployment,
            messages=[
                {"role": "system", "content": "You are a helpful loan processing assistant."},
                {"role": "user", "content": synthesis_prompt}
            ],
            max_tokens=500
        )
        
        return response.choices[0].message.content or "Your request has been processed."
    
    async def process_direct(self, agent_type: AgentType, user_message: str) -> AgentResponse:
        """
        Process a request directly with a specific agent (bypass triage).
        Useful for testing individual agents.
        """
        agent = self.agents.get(agent_type)
        if not agent:
            return AgentResponse(
                agent_name="unknown",
                agent_type=agent_type,
                success=False,
                result={},
                metadata={},
                error=f"Agent type {agent_type} not found"
            )
        
        return await agent.process(user_message)
    
    def get_available_agents(self) -> List[Dict[str, str]]:
        """Get list of available agents and their capabilities."""
        return [
            {"type": "triage", "name": self.triage_agent.agent_name, "description": "Routes requests to appropriate agents"},
        ] + [
            {"type": agent_type.value, "name": agent.agent_name, "description": agent.system_prompt[:100] + "..."}
            for agent_type, agent in self.agents.items()
        ]
