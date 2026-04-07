"""
Telemetry and Observability for Loan Processing Agent
Configures OpenTelemetry with Azure Application Insights export.
"""
import os
import logging
from contextlib import contextmanager
from typing import Optional, Any

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.semconv.resource import ResourceAttributes

logger = logging.getLogger(__name__)

# GenAI semantic conventions for Foundry traces
class GenAIAttributes:
    """OpenTelemetry GenAI semantic convention attributes."""
    AGENT_NAME = "gen_ai.agent.name"
    AGENT_ID = "gen_ai.agent.id"
    CONVERSATION_ID = "gen_ai.conversation.id"
    OPERATION_NAME = "gen_ai.operation.name"
    REQUEST_MODEL = "gen_ai.request.model"
    RESPONSE_ID = "gen_ai.response.id"
    USAGE_INPUT_TOKENS = "gen_ai.usage.input_tokens"
    USAGE_OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
    SYSTEM = "gen_ai.system"


class LoanProcessingAttributes:
    """Custom attributes for loan processing observability."""
    APPLICANT_ID = "loan.applicant_id"
    LOAN_TYPE = "loan.type"
    LOAN_AMOUNT = "loan.amount"
    DECISION = "loan.decision"
    GUARDRAILS_PII_DETECTED = "guardrails.pii_detected"
    GUARDRAILS_PII_TYPES = "guardrails.pii_types"
    GUARDRAILS_INJECTION_BLOCKED = "guardrails.injection_blocked"
    GUARDRAILS_COMPLIANCE_PASSED = "guardrails.compliance_passed"
    GUARDRAILS_VIOLATIONS = "guardrails.compliance_violations"
    TOOL_NAME = "tool.name"
    TOOL_DURATION_MS = "tool.duration_ms"


def configure_telemetry(connection_string: Optional[str] = None) -> trace.Tracer:
    """
    Configure OpenTelemetry with Azure Monitor exporter.
    
    Args:
        connection_string: Application Insights connection string.
                          Falls back to APPLICATIONINSIGHTS_CONNECTION_STRING env var.
    
    Returns:
        Configured tracer instance
    """
    connection_string = connection_string or os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    
    # Create resource with service information
    resource = Resource.create({
        ResourceAttributes.SERVICE_NAME: "loan-processing-agent",
        ResourceAttributes.SERVICE_VERSION: "1.0.0",
        ResourceAttributes.SERVICE_NAMESPACE: "azure-ai-foundry",
        "environment": os.getenv("AZURE_ENV_NAME", "development"),
    })
    
    # Configure tracer provider
    provider = TracerProvider(resource=resource)
    
    if connection_string:
        try:
            from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
            
            exporter = AzureMonitorTraceExporter(connection_string=connection_string)
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info("Azure Monitor trace exporter configured successfully")
        except ImportError:
            logger.warning(
                "azure-monitor-opentelemetry-exporter not installed. "
                "Install with: pip install azure-monitor-opentelemetry-exporter"
            )
        except Exception as e:
            logger.error(f"Failed to configure Azure Monitor exporter: {e}")
    else:
        logger.warning("No Application Insights connection string provided. Traces will not be exported.")
    
    trace.set_tracer_provider(provider)
    
    return trace.get_tracer(__name__)


@contextmanager
def create_agent_span(tracer: trace.Tracer, agent_name: str, context: Any = None):
    """
    Create a traced span for agent execution with GenAI attributes.
    
    Args:
        tracer: OpenTelemetry tracer
        agent_name: Name of the agent
        context: Agent context with conversation info
        
    Yields:
        Active span for adding attributes and events
    """
    conversation_id = getattr(context, 'conversation_id', None) if context else None
    
    with tracer.start_as_current_span(
        f"agent.{agent_name}.process",
        attributes={
            GenAIAttributes.AGENT_NAME: agent_name,
            GenAIAttributes.OPERATION_NAME: "agent_invocation",
            GenAIAttributes.SYSTEM: "azure-ai-foundry",
        }
    ) as span:
        if conversation_id:
            span.set_attribute(GenAIAttributes.CONVERSATION_ID, conversation_id)
        
        try:
            yield span
        except Exception as e:
            span.set_attribute("agent.success", False)
            span.set_attribute("agent.error", str(e))
            span.record_exception(e)
            raise


@contextmanager  
def create_tool_span(tracer: trace.Tracer, tool_name: str):
    """
    Create a traced span for tool execution.
    
    Args:
        tracer: OpenTelemetry tracer
        tool_name: Name of the tool being executed
        
    Yields:
        Active span for the tool execution
    """
    import time
    
    with tracer.start_as_current_span(
        f"tool.{tool_name}",
        attributes={
            LoanProcessingAttributes.TOOL_NAME: tool_name,
        }
    ) as span:
        start_time = time.time()
        try:
            yield span
        finally:
            duration_ms = (time.time() - start_time) * 1000
            span.set_attribute(LoanProcessingAttributes.TOOL_DURATION_MS, duration_ms)


def log_guardrail_event(span: Any, event_type: str, details: dict):
    """
    Log a guardrail event to the current span.
    
    Args:
        span: Current OpenTelemetry span
        event_type: Type of guardrail event (pii_detection, injection_check, compliance_check)
        details: Event details to log
    """
    span.add_event(
        f"guardrail.{event_type}",
        attributes={k: str(v) for k, v in details.items()}
    )


def create_custom_metrics():
    """
    Create custom metrics for loan processing monitoring.
    This can be extended to use OpenTelemetry Metrics API.
    """
    # Placeholder for custom metrics implementation
    # In production, use opentelemetry.metrics API
    return {
        "loans_processed": 0,
        "loans_approved": 0,
        "loans_denied": 0,
        "guardrail_triggers": 0,
        "pii_detections": 0,
        "compliance_violations": 0,
    }


# KQL Queries for Application Insights Analysis
KQL_QUERIES = {
    "agent_performance": """
// Agent performance summary (last 24 hours)
customEvents
| where timestamp > ago(24h)
| where customDimensions["gen_ai.agent.name"] == "loan-processing-agent"
| summarize 
    TotalInvocations = count(),
    AvgDurationMs = avg(todouble(customDimensions["agent.duration_ms"])),
    SuccessRate = countif(customDimensions["agent.success"] == "true") * 100.0 / count()
| project TotalInvocations, AvgDurationMs, SuccessRate
""",
    
    "guardrail_triggers": """
// Guardrail trigger analysis (last 7 days)
customEvents
| where timestamp > ago(7d)
| where customDimensions["guardrails.pii_detected"] == "true"
    or customDimensions["guardrails.injection_blocked"] == "true"
    or customDimensions["guardrails.compliance_passed"] == "false"
| summarize 
    PIIDetections = countif(customDimensions["guardrails.pii_detected"] == "true"),
    InjectionBlocks = countif(customDimensions["guardrails.injection_blocked"] == "true"),
    ComplianceFailures = countif(customDimensions["guardrails.compliance_passed"] == "false")
    by bin(timestamp, 1h)
| render timechart
""",
    
    "tool_performance": """
// Tool execution performance
customEvents
| where timestamp > ago(24h)
| where customDimensions["tool.name"] != ""
| summarize 
    Calls = count(),
    AvgDurationMs = avg(todouble(customDimensions["tool.duration_ms"])),
    P95DurationMs = percentile(todouble(customDimensions["tool.duration_ms"]), 95)
    by ToolName = tostring(customDimensions["tool.name"])
| order by Calls desc
""",
    
    "failed_requests": """
// Failed agent executions with details
customEvents
| where timestamp > ago(24h)
| where customDimensions["agent.success"] == "false"
| project 
    timestamp,
    ConversationId = customDimensions["gen_ai.conversation.id"],
    Error = customDimensions["agent.error"],
    GuardrailViolations = customDimensions["guardrails.compliance_violations"]
| order by timestamp desc
| take 50
"""
}
