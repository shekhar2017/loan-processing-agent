"""
Metrics Store - In-memory metrics collection and aggregation for observability.
"""
import asyncio
import time
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Callable
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class MetricType(str, Enum):
    REQUEST = "request"
    AGENT_EXECUTION = "agent_execution"
    GUARDRAIL_CHECK = "guardrail_check"
    TOOL_CALL = "tool_call"
    ERROR = "error"


@dataclass
class MetricEvent:
    """Single metric event."""
    id: str
    event_type: MetricType
    timestamp: datetime
    duration_ms: float
    agent_type: Optional[str] = None
    agent_name: Optional[str] = None
    success: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "duration_ms": self.duration_ms,
            "agent_type": self.agent_type,
            "agent_name": self.agent_name,
            "success": self.success,
            "metadata": self.metadata
        }


@dataclass
class PipelineStep:
    """A single step in the processing pipeline."""
    step_id: str
    agent_type: str
    agent_name: str
    status: str  # "pending", "running", "completed", "failed"
    description: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_ms: float = 0
    result_summary: str = ""
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Token tracking
    tokens: Dict[str, int] = field(default_factory=lambda: {"input": 0, "output": 0, "total": 0})
    # Agentic guardrails (agent behavior controls)
    agentic_guardrails: Dict[str, Any] = field(default_factory=dict)
    # Quality guardrails (output quality controls)
    quality_guardrails: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "step_id": self.step_id,
            "agent_type": self.agent_type,
            "agent_name": self.agent_name,
            "status": self.status,
            "description": self.description,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "result_summary": self.result_summary,
            "error": self.error,
            "metadata": self.metadata,
            "tokens": self.tokens,
            "agentic_guardrails": self.agentic_guardrails,
            "quality_guardrails": self.quality_guardrails,
        }


@dataclass
class PipelineRun:
    """A complete pipeline execution."""
    run_id: str
    request_message: str
    start_time: datetime
    status: str = "running"  # "running", "completed", "failed"
    steps: List[PipelineStep] = field(default_factory=list)
    guardrails: Dict[str, Any] = field(default_factory=dict)
    end_time: Optional[datetime] = None
    final_response: str = ""
    total_duration_ms: float = 0
    # Token tracking
    total_tokens: Dict[str, int] = field(default_factory=lambda: {"input": 0, "output": 0, "total": 0})
    
    def calculate_total_tokens(self):
        """Sum up tokens from all steps."""
        self.total_tokens = {"input": 0, "output": 0, "total": 0}
        for step in self.steps:
            self.total_tokens["input"] += step.tokens.get("input", 0)
            self.total_tokens["output"] += step.tokens.get("output", 0)
            self.total_tokens["total"] += step.tokens.get("total", 0)
    
    def to_dict(self) -> Dict:
        self.calculate_total_tokens()
        return {
            "run_id": self.run_id,
            "request_message": self.request_message[:100] + "..." if len(self.request_message) > 100 else self.request_message,
            "start_time": self.start_time.isoformat(),
            "status": self.status,
            "steps": [step.to_dict() for step in self.steps],
            "guardrails": self.guardrails,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "final_response": self.final_response[:200] + "..." if len(self.final_response) > 200 else self.final_response,
            "total_duration_ms": self.total_duration_ms,
            "total_tokens": self.total_tokens,
        }


class MetricsStore:
    """
    In-memory metrics store with real-time event streaming.
    Provides aggregated metrics and pipeline observability.
    """
    
    def __init__(self, max_events: int = 10000, max_runs: int = 500):
        self.events: List[MetricEvent] = []
        self.pipeline_runs: Dict[str, PipelineRun] = {}
        self.max_events = max_events
        self.max_runs = max_runs
        
        # Aggregated counters
        self.counters = defaultdict(int)
        self.agent_stats = defaultdict(lambda: {"calls": 0, "success": 0, "failed": 0, "total_duration_ms": 0})
        self.guardrail_stats = defaultdict(lambda: {"checked": 0, "blocked": 0, "passed": 0})
        
        # SSE subscribers
        self._subscribers: Dict[str, asyncio.Queue] = {}
        
        # Recent requests for quick display
        self._recent_requests: List[Dict] = []

        logger.info("MetricsStore initialized")
    
    # =========================================================================
    # EVENT RECORDING
    # =========================================================================
    
    def record_event(self, event: MetricEvent):
        """Record a metric event."""
        self.events.append(event)
        
        # Trim if over limit
        if len(self.events) > self.max_events:
            self.events = self.events[-self.max_events:]
        
        # Update counters
        self.counters[f"total_{event.event_type.value}"] += 1
        if event.success:
            self.counters[f"success_{event.event_type.value}"] += 1
        else:
            self.counters[f"failed_{event.event_type.value}"] += 1
        
        # Update agent stats
        if event.agent_type:
            stats = self.agent_stats[event.agent_type]
            stats["calls"] += 1
            if event.success:
                stats["success"] += 1
            else:
                stats["failed"] += 1
            stats["total_duration_ms"] += event.duration_ms
    
    def record_guardrail_check(self, guardrail_type: str, passed: bool, blocked: bool = False):
        """Record a guardrail check."""
        stats = self.guardrail_stats[guardrail_type]
        stats["checked"] += 1
        if blocked:
            stats["blocked"] += 1
        elif passed:
            stats["passed"] += 1
    
    # =========================================================================
    # PIPELINE TRACKING
    # =========================================================================
    
    def start_pipeline(self, run_id: str, request_message: str) -> PipelineRun:
        """Start tracking a new pipeline run."""
        run = PipelineRun(
            run_id=run_id,
            request_message=request_message,
            start_time=datetime.utcnow()
        )
        self.pipeline_runs[run_id] = run
        
        # Trim old runs
        if len(self.pipeline_runs) > self.max_runs:
            oldest_keys = sorted(self.pipeline_runs.keys())[:-self.max_runs]
            for key in oldest_keys:
                del self.pipeline_runs[key]
        
        # Notify subscribers
        asyncio.create_task(self._notify_subscribers({
            "type": "pipeline_started",
            "run_id": run_id,
            "data": run.to_dict()
        }))
        
        return run
    
    def add_pipeline_step(self, run_id: str, step: PipelineStep):
        """Add a step to a pipeline run."""
        if run_id in self.pipeline_runs:
            self.pipeline_runs[run_id].steps.append(step)
            
            # Notify subscribers
            asyncio.create_task(self._notify_subscribers({
                "type": "step_added",
                "run_id": run_id,
                "data": step.to_dict()
            }))
    
    def update_step_status(self, run_id: str, step_id: str, status: str, 
                          result_summary: str = "", duration_ms: float = 0,
                          error: str = None, tokens: Dict[str, int] = None,
                          agentic_guardrails: Dict[str, Any] = None,
                          quality_guardrails: Dict[str, Any] = None):
        """Update the status of a pipeline step."""
        if run_id not in self.pipeline_runs:
            return
        
        run = self.pipeline_runs[run_id]
        for step in run.steps:
            if step.step_id == step_id:
                step.status = status
                if status == "running":
                    step.start_time = datetime.utcnow()
                elif status in ("completed", "failed"):
                    step.end_time = datetime.utcnow()
                    step.duration_ms = duration_ms
                    step.result_summary = result_summary
                    if error:
                        step.error = error
                    if tokens:
                        step.tokens = tokens
                    if agentic_guardrails:
                        step.agentic_guardrails = agentic_guardrails
                    if quality_guardrails:
                        step.quality_guardrails = quality_guardrails
                
                # Notify subscribers
                asyncio.create_task(self._notify_subscribers({
                    "type": "step_updated",
                    "run_id": run_id,
                    "step_id": step_id,
                    "data": step.to_dict()
                }))
                break
    
    def update_guardrails(self, run_id: str, guardrails: Dict[str, Any]):
        """Update guardrails status for a pipeline run."""
        if run_id in self.pipeline_runs:
            self.pipeline_runs[run_id].guardrails = guardrails
            
            asyncio.create_task(self._notify_subscribers({
                "type": "guardrails_updated",
                "run_id": run_id,
                "data": guardrails
            }))
    
    def complete_pipeline(self, run_id: str, success: bool, final_response: str):
        """Mark a pipeline run as complete."""
        if run_id not in self.pipeline_runs:
            return
        
        run = self.pipeline_runs[run_id]
        run.status = "completed" if success else "failed"
        run.end_time = datetime.utcnow()
        run.final_response = final_response
        run.total_duration_ms = (run.end_time - run.start_time).total_seconds() * 1000
        
        # Add to recent requests
        self._recent_requests.insert(0, {
            "run_id": run_id,
            "request": run.request_message[:50] + "..." if len(run.request_message) > 50 else run.request_message,
            "success": success,
            "duration_ms": run.total_duration_ms,
            "agents_used": len(run.steps),
            "timestamp": run.end_time.isoformat()
        })
        self._recent_requests = self._recent_requests[:20]  # Keep last 20
        
        asyncio.create_task(self._notify_subscribers({
            "type": "pipeline_completed",
            "run_id": run_id,
            "data": run.to_dict()
        }))
    
    def get_pipeline_run(self, run_id: str) -> Optional[PipelineRun]:
        """Get a pipeline run by ID."""
        return self.pipeline_runs.get(run_id)
    
    # =========================================================================
    # SSE SUBSCRIPTIONS
    # =========================================================================
    
    async def subscribe(self, subscriber_id: str) -> asyncio.Queue:
        """Subscribe to real-time events."""
        queue = asyncio.Queue()
        self._subscribers[subscriber_id] = queue
        logger.info(f"Subscriber {subscriber_id} added. Total: {len(self._subscribers)}")
        return queue
    
    def unsubscribe(self, subscriber_id: str):
        """Unsubscribe from real-time events."""
        if subscriber_id in self._subscribers:
            del self._subscribers[subscriber_id]
            logger.info(f"Subscriber {subscriber_id} removed. Total: {len(self._subscribers)}")
    
    async def _notify_subscribers(self, event: Dict):
        """Notify all subscribers of an event."""
        for subscriber_id, queue in list(self._subscribers.items()):
            try:
                await queue.put(event)
            except Exception as e:
                logger.error(f"Error notifying subscriber {subscriber_id}: {e}")
    
    # =========================================================================
    # AGGREGATED METRICS
    # =========================================================================
    
    def get_summary_metrics(self) -> Dict[str, Any]:
        """Get summary metrics for the dashboard."""
        now = datetime.utcnow()
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)
        
        # Count events in time windows
        events_last_hour = [e for e in self.events if e.timestamp > hour_ago]
        events_last_day = [e for e in self.events if e.timestamp > day_ago]
        
        # Calculate success rates
        total_requests = self.counters.get("total_request", 0)
        success_requests = self.counters.get("success_request", 0)
        success_rate = (success_requests / total_requests * 100) if total_requests > 0 else 100
        
        # Calculate average latency
        agent_events = [e for e in events_last_hour if e.event_type == MetricType.AGENT_EXECUTION]
        avg_latency = sum(e.duration_ms for e in agent_events) / len(agent_events) if agent_events else 0
        
        return {
            "overview": {
                "total_requests": total_requests,
                "success_rate": round(success_rate, 1),
                "requests_last_hour": len([e for e in events_last_hour if e.event_type == MetricType.REQUEST]),
                "requests_last_day": len([e for e in events_last_day if e.event_type == MetricType.REQUEST]),
                "avg_latency_ms": round(avg_latency, 2),
                "active_subscribers": len(self._subscribers)
            },
            "agent_stats": dict(self.agent_stats),
            "guardrail_stats": dict(self.guardrail_stats),
            "counters": dict(self.counters),
            "recent_requests": self._recent_requests[:10]
        }
    
    def get_agent_metrics(self) -> Dict[str, Any]:
        """Get detailed agent metrics."""
        result = {}
        for agent_type, stats in self.agent_stats.items():
            calls = stats["calls"]
            result[agent_type] = {
                "total_calls": calls,
                "success_count": stats["success"],
                "failure_count": stats["failed"],
                "success_rate": round((stats["success"] / calls * 100) if calls > 0 else 100, 1),
                "avg_duration_ms": round((stats["total_duration_ms"] / calls) if calls > 0 else 0, 2),
                "total_duration_ms": stats["total_duration_ms"]
            }
        return result
    
    def get_guardrail_metrics(self) -> Dict[str, Any]:
        """Get detailed guardrail metrics."""
        result = {}
        for guardrail_type, stats in self.guardrail_stats.items():
            checked = stats["checked"]
            result[guardrail_type] = {
                "total_checked": checked,
                "blocked_count": stats["blocked"],
                "passed_count": stats["passed"],
                "block_rate": round((stats["blocked"] / checked * 100) if checked > 0 else 0, 1)
            }
        return result
    
    def get_time_series(self, metric_type: str = "request", hours: int = 24) -> List[Dict]:
        """Get time series data for charts."""
        now = datetime.utcnow()
        cutoff = now - timedelta(hours=hours)
        
        # Group by hour
        hourly_data = defaultdict(lambda: {"count": 0, "success": 0, "failed": 0, "total_duration": 0})
        
        for event in self.events:
            if event.timestamp < cutoff:
                continue
            if metric_type != "all" and event.event_type.value != metric_type:
                continue
            
            hour_key = event.timestamp.replace(minute=0, second=0, microsecond=0).isoformat()
            hourly_data[hour_key]["count"] += 1
            if event.success:
                hourly_data[hour_key]["success"] += 1
            else:
                hourly_data[hour_key]["failed"] += 1
            hourly_data[hour_key]["total_duration"] += event.duration_ms
        
        # Convert to sorted list
        result = []
        for hour, data in sorted(hourly_data.items()):
            result.append({
                "timestamp": hour,
                "count": data["count"],
                "success": data["success"],
                "failed": data["failed"],
                "avg_duration": round(data["total_duration"] / data["count"], 2) if data["count"] > 0 else 0
            })
        
        return result
    
    def get_recent_pipeline_runs(self, limit: int = 20) -> List[Dict]:
        """Get recent pipeline runs."""
        runs = sorted(
            self.pipeline_runs.values(),
            key=lambda r: r.start_time,
            reverse=True
        )[:limit]
        
        return [run.to_dict() for run in runs]


# Global singleton
metrics_store = MetricsStore()
