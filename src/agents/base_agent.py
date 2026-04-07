"""
Base Agent class with guardrails and observability integration.
All specialized agents inherit from this base.
"""
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from openai import AsyncAzureOpenAI
from opentelemetry import trace

from guardrails import GuardrailEngine, PIIDetectionResult, InjectionCheckResult
from telemetry import create_agent_span

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Types of agents in the loan processing system."""
    TRIAGE = "triage"
    PROFILE_RETRIEVAL = "profile_retrieval"
    DOCUMENT_VERIFICATION = "document_verification"
    ELIGIBILITY = "eligibility"
    LOAN_CALCULATION = "loan_calculation"
    PACKET_ASSEMBLY = "packet_assembly"
    SIGNING = "signing"
    ANALYTICS = "analytics"


@dataclass
class AgentTask:
    """A task identified by the triage agent."""
    task_id: str
    agent_type: AgentType
    description: str
    parameters: Dict[str, Any]
    dependencies: List[str] = None
    priority: int = 1
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


@dataclass
class AgentResponse:
    """Standard response format for all agents."""
    agent_name: str
    agent_type: AgentType
    success: bool
    result: Dict[str, Any]
    metadata: Dict[str, Any]
    error: Optional[str] = None


class BaseAgent(ABC):
    """
    Abstract base class for all loan processing agents.
    Provides common guardrails, telemetry, and tool execution.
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
        
    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Human-readable agent name."""
        pass
    
    @property
    @abstractmethod
    def agent_type(self) -> AgentType:
        """Type classification for routing."""
        pass
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt specific to this agent."""
        pass
    
    @property
    @abstractmethod
    def tools(self) -> List[Dict]:
        """Tool definitions for this agent."""
        pass
    
    @abstractmethod
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute a tool specific to this agent."""
        pass
    
    async def process(self, user_message: str, context: Optional[Dict] = None) -> AgentResponse:
        """
        Process a request through the agent with full guardrails.
        
        Args:
            user_message: The user's input message
            context: Additional context from previous agent executions
            
        Returns:
            AgentResponse with the result
        """
        context = context or {}
        metadata = {
            "pii_detected": False,
            "injection_blocked": False,
            "compliance_passed": True,
        }
        
        with create_agent_span(self.tracer, self.agent_name, None) as span:
            span.set_attribute("agent.type", self.agent_type.value)
            
            # PRE-PROCESSING: PII Detection
            pii_result = self.guardrails.detect_pii(user_message)
            if pii_result.has_pii:
                metadata["pii_detected"] = True
                metadata["pii_types"] = [t.value for t in pii_result.pii_types]
                span.set_attribute("guardrails.pii_detected", True)
                user_message = pii_result.masked_content
                logger.warning(f"[{self.agent_name}] PII detected and masked")
            
            # PRE-PROCESSING: Injection Detection
            injection_check = self.guardrails.check_prompt_injection(user_message)
            if injection_check.is_malicious:
                metadata["injection_blocked"] = True
                metadata["injection_reason"] = injection_check.reason
                span.set_attribute("guardrails.injection_blocked", True)
                logger.warning(f"[{self.agent_name}] Injection blocked: {injection_check.reason}")
                
                return AgentResponse(
                    agent_name=self.agent_name,
                    agent_type=self.agent_type,
                    success=False,
                    result={},
                    metadata=metadata,
                    error="Request blocked by security guardrails"
                )
            
            # AGENT PROCESSING
            try:
                result = await self._execute_agent_logic(user_message, context, span)
                
                # POST-PROCESSING: Compliance Validation
                if result.get("content"):
                    compliance = self.guardrails.validate_compliance(result["content"])
                    if not compliance.passed:
                        metadata["compliance_passed"] = False
                        metadata["compliance_violations"] = [v.value for v in compliance.violations]
                        span.set_attribute("guardrails.compliance_passed", False)
                
                # POST-PROCESSING: PII in output
                if result.get("content"):
                    output_pii = self.guardrails.detect_pii(result["content"])
                    if output_pii.has_pii:
                        metadata["output_pii_masked"] = True
                        result["content"] = output_pii.masked_content
                
                span.set_attribute("agent.success", True)
                
                return AgentResponse(
                    agent_name=self.agent_name,
                    agent_type=self.agent_type,
                    success=True,
                    result=result,
                    metadata=metadata
                )
                
            except Exception as e:
                span.set_attribute("agent.error", str(e))
                span.record_exception(e)
                logger.error(f"[{self.agent_name}] Error: {e}")
                
                return AgentResponse(
                    agent_name=self.agent_name,
                    agent_type=self.agent_type,
                    success=False,
                    result={},
                    metadata=metadata,
                    error=str(e)
                )
    
    async def _execute_agent_logic(
        self, 
        user_message: str, 
        context: Dict,
        span: trace.Span
    ) -> Dict[str, Any]:
        """
        Core agent logic with tool calling loop.
        """
        # Build messages
        messages = [
            {"role": "system", "content": self.system_prompt},
        ]
        
        # Add context from previous agents
        if context.get("previous_results"):
            context_str = f"\n\nContext from previous processing:\n{json.dumps(context['previous_results'], indent=2)}"
            messages[0]["content"] += context_str
        
        messages.append({"role": "user", "content": user_message})
        
        # Call OpenAI
        tools = self.tools if self.tools else None
        response = await self.openai_client.chat.completions.create(
            model=self.model_deployment,
            messages=messages,
            tools=tools,
            tool_choice="auto" if tools else None
        )
        
        # Handle tool calls
        max_iterations = 10
        iteration = 0
        
        while response.choices[0].finish_reason == "tool_calls" and iteration < max_iterations:
            iteration += 1
            assistant_message = response.choices[0].message
            messages.append(assistant_message.model_dump())
            
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                span.add_event(f"tool_call.{tool_name}", {"arguments": str(arguments)})
                logger.info(f"[{self.agent_name}] Executing: {tool_name}")
                
                output = await self.execute_tool(tool_name, arguments)
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": output
                })
            
            response = await self.openai_client.chat.completions.create(
                model=self.model_deployment,
                messages=messages,
                tools=tools,
                tool_choice="auto" if tools else None
            )
        
        return {
            "content": response.choices[0].message.content,
            "messages": messages,
            "iterations": iteration
        }
