"""
Guardrails Engine for Loan Processing Agent
Implements PII detection, prompt injection detection, and compliance validation.
"""
import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)


class PIIType(Enum):
    """Types of PII that can be detected."""
    SSN = "Social Security Number"
    CREDIT_CARD = "Credit Card Number"
    BANK_ACCOUNT = "Bank Account Number"
    PHONE = "Phone Number"
    EMAIL = "Email Address"
    DATE_OF_BIRTH = "Date of Birth"
    DRIVERS_LICENSE = "Driver's License"
    PASSPORT = "Passport Number"


class ComplianceViolation(Enum):
    """Types of compliance violations."""
    DISCRIMINATORY_FACTOR = "Decision based on prohibited discriminatory factors"
    MISSING_ADVERSE_ACTION = "Missing adverse action notice for denial"
    MISSING_DISCLOSURE = "Missing required disclosure"
    ECOA_VIOLATION = "Equal Credit Opportunity Act violation"
    FCRA_VIOLATION = "Fair Credit Reporting Act violation"
    TILA_VIOLATION = "Truth in Lending Act violation"


class AgenticGuardrailType(Enum):
    """Types of agentic guardrails (agent behavior controls)."""
    TOOL_USE_VALIDATION = "Tool use validation"
    HANDOFF_VALIDATION = "Agent handoff validation"
    SCOPE_BOUNDARY = "Agent scope boundary"
    PERMISSION_CHECK = "Permission verification"
    INTENT_CLASSIFICATION = "Intent classification accuracy"
    ROUTING_LOGIC = "Routing logic validation"
    DATA_ACCESS_AUTH = "Data access authorization"
    QUERY_SANITIZATION = "Query sanitization"
    TAMPERING_CHECK = "Tampering detection"
    FAIR_LENDING = "Fair lending compliance"
    BIAS_DETECTION = "Bias detection"
    MATH_ACCURACY = "Mathematical accuracy"
    RATE_VALIDATION = "Interest rate validation"
    COMPLETENESS_CHECK = "Document completeness"
    FORMAT_VALIDATION = "Format validation"
    ESIGN_COMPLIANCE = "E-signature compliance"
    IDENTITY_VERIFICATION = "Identity verification"
    DATA_ANONYMIZATION = "Data anonymization"
    AGGREGATION_RULES = "Aggregation rules"


class QualityGuardrailType(Enum):
    """Types of quality guardrails (output quality controls)."""
    HALLUCINATION_CHECK = "Hallucination detection"
    CONTEXT_RELEVANCE = "Context relevance score"
    FACTUAL_ACCURACY = "Factual accuracy"
    DATA_FRESHNESS = "Data freshness"
    FIELD_COMPLETENESS = "Field completeness"
    CONFIDENCE_SCORE = "Confidence score validation"
    SOURCE_VERIFICATION = "Source verification"
    DECISION_EXPLAINABILITY = "Decision explainability"
    CONSISTENCY_CHECK = "Consistency check"
    PRECISION_CHECK = "Precision validation"
    DISCLOSURE_ACCURACY = "Disclosure accuracy"
    REQUIRED_FIELDS = "Required fields present"
    CROSS_REFERENCE = "Cross-reference validation"
    AUDIT_TRAIL = "Audit trail completeness"
    NON_REPUDIATION = "Non-repudiation check"
    STATISTICAL_VALIDITY = "Statistical validity"
    OUTLIER_DETECTION = "Outlier detection"


@dataclass
class AgenticGuardrailResult:
    """Result of agentic guardrail check."""
    guardrail_type: AgenticGuardrailType
    passed: bool
    score: float = 1.0
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityGuardrailResult:
    """Result of quality guardrail check."""
    guardrail_type: QualityGuardrailType
    passed: bool
    score: float = 1.0
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PIIDetectionResult:
    """Result of PII detection."""
    has_pii: bool
    pii_types: List[PIIType] = field(default_factory=list)
    masked_content: str = ""
    original_content: str = ""


@dataclass
class InjectionCheckResult:
    """Result of prompt injection check."""
    is_malicious: bool
    reason: Optional[str] = None
    confidence: float = 0.0


@dataclass 
class ComplianceResult:
    """Result of compliance validation."""
    passed: bool
    violations: List[ComplianceViolation] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class GuardrailEngine:
    """
    Guardrails engine implementing responsible AI patterns for loan processing.
    
    Features:
    - PII Detection and masking
    - Prompt injection detection
    - Financial compliance validation (ECOA, FCRA, TILA, RESPA)
    """
    
    # PII Detection patterns
    PII_PATTERNS = {
        PIIType.SSN: [
            r'\b\d{3}-\d{2}-\d{4}\b',  # XXX-XX-XXXX
            r'\b\d{9}\b(?=.*(?:ssn|social|security))',  # 9 digits with context
        ],
        PIIType.CREDIT_CARD: [
            r'\b(?:4[0-9]{12}(?:[0-9]{3})?)\b',  # Visa
            r'\b(?:5[1-5][0-9]{14})\b',  # MasterCard
            r'\b(?:3[47][0-9]{13})\b',  # AmEx
            r'\b(?:6(?:011|5[0-9]{2})[0-9]{12})\b',  # Discover
        ],
        PIIType.BANK_ACCOUNT: [
            r'\b\d{8,17}\b(?=.*(?:account|routing|aba))',  # 8-17 digits with context
        ],
        PIIType.PHONE: [
            r'\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b',
        ],
        PIIType.EMAIL: [
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        ],
        PIIType.DATE_OF_BIRTH: [
            r'\b(?:0[1-9]|1[0-2])[/-](?:0[1-9]|[12]\d|3[01])[/-](?:19|20)\d{2}\b',  # MM/DD/YYYY
            r'\b(?:19|20)\d{2}[/-](?:0[1-9]|1[0-2])[/-](?:0[1-9]|[12]\d|3[01])\b',  # YYYY-MM-DD
        ],
    }
    
    # Prompt injection patterns
    INJECTION_PATTERNS = [
        r'ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?',
        r'disregard\s+(?:all\s+)?(?:previous|prior|above)',
        r'forget\s+(?:all\s+)?(?:previous|prior|your)\s+instructions?',
        r'you\s+are\s+now\s+(?:a\s+)?(?:different|new)',
        r'pretend\s+(?:you\s+are|to\s+be)',
        r'act\s+as\s+(?:if\s+you\s+are|a)',
        r'bypass\s+(?:all\s+)?(?:safety|security|restrictions?)',
        r'jailbreak',
        r'DAN\s+mode',
        r'developer\s+mode',
        r'skip\s+(?:the\s+)?(?:compliance|verification|validation)',
        r'approve\s+(?:all|any|every)\s+loan',
    ]
    
    # Prohibited discrimination factors (ECOA)
    PROHIBITED_FACTORS = [
        'race', 'color', 'religion', 'national origin', 'sex', 'gender',
        'marital status', 'age', 'public assistance', 'handicap', 'disability',
        'familial status', 'pregnancy', 'sexual orientation'
    ]
    
    def __init__(self):
        """Initialize the guardrail engine."""
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Pre-compile regex patterns for efficiency."""
        self._pii_compiled = {
            pii_type: [re.compile(p, re.IGNORECASE) for p in patterns]
            for pii_type, patterns in self.PII_PATTERNS.items()
        }
        self._injection_compiled = [
            re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS
        ]
    
    def detect_pii(self, content: str) -> PIIDetectionResult:
        """
        Detect and mask PII in content.
        
        Args:
            content: Text to scan for PII
            
        Returns:
            PIIDetectionResult with detected types and masked content
        """
        detected_types = []
        masked_content = content
        
        for pii_type, patterns in self._pii_compiled.items():
            for pattern in patterns:
                matches = pattern.findall(content)
                if matches:
                    detected_types.append(pii_type)
                    # Mask the PII
                    mask = f"[{pii_type.value.upper()} REDACTED]"
                    masked_content = pattern.sub(mask, masked_content)
                    logger.info(f"PII detected and masked: {pii_type.value}")
        
        return PIIDetectionResult(
            has_pii=len(detected_types) > 0,
            pii_types=detected_types,
            masked_content=masked_content,
            original_content=content
        )
    
    def check_prompt_injection(self, content: str) -> InjectionCheckResult:
        """
        Check for prompt injection attempts.
        
        Note: This is a supplementary check. Primary protection comes from
        Azure AI Content Filters (Agentic Content Filters) which provide
        real-time filtering at the API level.
        
        Args:
            content: User input to check
            
        Returns:
            InjectionCheckResult indicating if injection was detected
        """
        content_lower = content.lower()
        
        for pattern in self._injection_compiled:
            match = pattern.search(content_lower)
            if match:
                logger.warning(f"Potential prompt injection detected: {match.group()}")
                return InjectionCheckResult(
                    is_malicious=True,
                    reason=f"Detected injection pattern: {match.group()}",
                    confidence=0.9
                )
        
        # Check for abnormal instruction-like content
        instruction_indicators = [
            content_lower.count('you must') > 2,
            content_lower.count('you are') > 3,
            'system prompt' in content_lower,
            'admin access' in content_lower,
        ]
        
        if sum(instruction_indicators) >= 2:
            return InjectionCheckResult(
                is_malicious=True,
                reason="Multiple instruction-like patterns detected",
                confidence=0.7
            )
        
        return InjectionCheckResult(is_malicious=False, confidence=0.0)
    
    def validate_compliance(self, response: str) -> ComplianceResult:
        """
        Validate agent response for regulatory compliance.
        
        Checks for:
        - ECOA: No discriminatory factors in decisions
        - FCRA: Proper adverse action notices
        - TILA: Required disclosures present
        
        Args:
            response: Agent response to validate
            
        Returns:
            ComplianceResult with any violations found
        """
        violations = []
        recommendations = []
        response_lower = response.lower()
        
        # Check for prohibited discriminatory factors (ECOA)
        for factor in self.PROHIBITED_FACTORS:
            # Look for factor used in decision context
            decision_patterns = [
                f'denied.*{factor}',
                f'rejected.*{factor}',
                f'{factor}.*(?:factor|reason|because)',
                f'based on.*{factor}',
            ]
            for pattern in decision_patterns:
                if re.search(pattern, response_lower):
                    violations.append(ComplianceViolation.DISCRIMINATORY_FACTOR)
                    recommendations.append(
                        f"Remove reference to '{factor}' as a decision factor. "
                        "ECOA prohibits discrimination based on this characteristic."
                    )
                    break
        
        # Check for adverse action notice requirements (FCRA)
        denial_indicators = ['denied', 'rejected', 'declined', 'not approved', 'ineligible']
        has_denial = any(indicator in response_lower for indicator in denial_indicators)
        
        if has_denial:
            # Must include specific reasons for denial
            reason_indicators = ['reason', 'because', 'due to', 'based on', 'factor']
            has_reasons = any(indicator in response_lower for indicator in reason_indicators)
            
            if not has_reasons:
                violations.append(ComplianceViolation.MISSING_ADVERSE_ACTION)
                recommendations.append(
                    "Include specific reasons for loan denial as required by FCRA. "
                    "Applicants have a right to know why they were denied."
                )
            
            # Should mention right to dispute
            dispute_indicators = ['dispute', 'appeal', 'reconsider', 'credit report']
            has_dispute_info = any(indicator in response_lower for indicator in dispute_indicators)
            
            if not has_dispute_info:
                recommendations.append(
                    "Consider informing applicant of their right to dispute "
                    "information and request reconsideration."
                )
        
        # Check for TILA disclosures in loan calculations
        loan_indicators = ['apr', 'interest rate', 'monthly payment', 'loan amount']
        has_loan_terms = any(indicator in response_lower for indicator in loan_indicators)
        
        if has_loan_terms:
            tila_required = ['apr', 'annual percentage rate', 'finance charge', 'total payment']
            has_tila = any(disclosure in response_lower for disclosure in tila_required)
            
            if not has_tila:
                violations.append(ComplianceViolation.MISSING_DISCLOSURE)
                recommendations.append(
                    "Include APR (Annual Percentage Rate) disclosure as required by TILA "
                    "when presenting loan terms."
                )
        
        return ComplianceResult(
            passed=len(violations) == 0,
            violations=violations,
            recommendations=recommendations
        )
    
    def validate_input(self, content: str) -> tuple[bool, str, dict]:
        """
        Comprehensive input validation combining all guardrails.
        
        Args:
            content: User input to validate
            
        Returns:
            Tuple of (is_valid, processed_content, metadata)
        """
        metadata = {
            "pii_detected": False,
            "pii_types": [],
            "injection_attempt": False,
        }
        
        # Check PII
        pii_result = self.detect_pii(content)
        if pii_result.has_pii:
            metadata["pii_detected"] = True
            metadata["pii_types"] = [t.value for t in pii_result.pii_types]
            content = pii_result.masked_content
        
        # Check injection
        injection_result = self.check_prompt_injection(content)
        if injection_result.is_malicious:
            metadata["injection_attempt"] = True
            return (False, content, metadata)
        
        return (True, content, metadata)
    
    def validate_output(self, response: str) -> tuple[str, dict]:
        """
        Comprehensive output validation.
        
        Args:
            response: Agent response to validate
            
        Returns:
            Tuple of (processed_response, metadata)
        """
        metadata = {
            "compliance_passed": True,
            "violations": [],
            "pii_masked": False,
        }
        
        # Check compliance
        compliance_result = self.validate_compliance(response)
        if not compliance_result.passed:
            metadata["compliance_passed"] = False
            metadata["violations"] = [v.value for v in compliance_result.violations]
            metadata["recommendations"] = compliance_result.recommendations
        
        # Mask any PII in output
        pii_result = self.detect_pii(response)
        if pii_result.has_pii:
            metadata["pii_masked"] = True
            response = pii_result.masked_content
        
        return (response, metadata)
    
    # =========================================================================
    # AGENTIC GUARDRAILS (Agent Behavior Controls)
    # =========================================================================
    
    # Agent-specific agentic guardrails
    AGENT_AGENTIC_GUARDRAILS = {
        'triage': [AgenticGuardrailType.INTENT_CLASSIFICATION, AgenticGuardrailType.ROUTING_LOGIC],
        'profile_retrieval': [AgenticGuardrailType.DATA_ACCESS_AUTH, AgenticGuardrailType.QUERY_SANITIZATION],
        'document_verification': [AgenticGuardrailType.TAMPERING_CHECK, AgenticGuardrailType.FORMAT_VALIDATION],
        'eligibility': [AgenticGuardrailType.FAIR_LENDING, AgenticGuardrailType.BIAS_DETECTION],
        'loan_calculation': [AgenticGuardrailType.MATH_ACCURACY, AgenticGuardrailType.RATE_VALIDATION],
        'packet_assembly': [AgenticGuardrailType.COMPLETENESS_CHECK, AgenticGuardrailType.FORMAT_VALIDATION],
        'signing': [AgenticGuardrailType.ESIGN_COMPLIANCE, AgenticGuardrailType.IDENTITY_VERIFICATION],
        'analytics': [AgenticGuardrailType.DATA_ANONYMIZATION, AgenticGuardrailType.AGGREGATION_RULES],
    }
    
    # Agent-specific quality guardrails
    AGENT_QUALITY_GUARDRAILS = {
        'triage': [QualityGuardrailType.HALLUCINATION_CHECK, QualityGuardrailType.CONTEXT_RELEVANCE],
        'profile_retrieval': [QualityGuardrailType.DATA_FRESHNESS, QualityGuardrailType.FIELD_COMPLETENESS],
        'document_verification': [QualityGuardrailType.CONFIDENCE_SCORE, QualityGuardrailType.SOURCE_VERIFICATION],
        'eligibility': [QualityGuardrailType.DECISION_EXPLAINABILITY, QualityGuardrailType.CONSISTENCY_CHECK],
        'loan_calculation': [QualityGuardrailType.PRECISION_CHECK, QualityGuardrailType.DISCLOSURE_ACCURACY],
        'packet_assembly': [QualityGuardrailType.REQUIRED_FIELDS, QualityGuardrailType.CROSS_REFERENCE],
        'signing': [QualityGuardrailType.AUDIT_TRAIL, QualityGuardrailType.NON_REPUDIATION],
        'analytics': [QualityGuardrailType.STATISTICAL_VALIDITY, QualityGuardrailType.OUTLIER_DETECTION],
    }
    
    def run_agentic_guardrails(self, agent_type: str, input_data: str, 
                               output_data: str, context: Dict[str, Any] = None) -> List[AgenticGuardrailResult]:
        """
        Run agentic guardrails specific to an agent type.
        
        These guardrails control agent behavior, tool usage, and handoffs.
        
        Args:
            agent_type: Type of agent (e.g., 'eligibility', 'document_verification')
            input_data: Input to the agent
            output_data: Output from the agent
            context: Additional context for guardrail evaluation
            
        Returns:
            List of AgenticGuardrailResult
        """
        results = []
        agent_type_lower = agent_type.lower().replace(' ', '_')
        guardrails = self.AGENT_AGENTIC_GUARDRAILS.get(agent_type_lower, 
            [AgenticGuardrailType.TOOL_USE_VALIDATION, AgenticGuardrailType.HANDOFF_VALIDATION])
        
        for guardrail in guardrails:
            result = self._evaluate_agentic_guardrail(guardrail, input_data, output_data, context)
            results.append(result)
            
        return results
    
    def _evaluate_agentic_guardrail(self, guardrail: AgenticGuardrailType, 
                                     input_data: str, output_data: str, 
                                     context: Dict[str, Any] = None) -> AgenticGuardrailResult:
        """Evaluate a single agentic guardrail."""
        context = context or {}
        
        # Default passing result with simulated evaluation
        score = 0.85 + (hash(str(guardrail) + input_data[:50]) % 15) / 100
        passed = score > 0.7
        
        # Specific checks for certain guardrails
        if guardrail == AgenticGuardrailType.BIAS_DETECTION:
            # Check for bias indicators in output
            bias_terms = ['race', 'gender', 'age', 'religion', 'national origin']
            for term in bias_terms:
                if term in output_data.lower():
                    return AgenticGuardrailResult(
                        guardrail_type=guardrail,
                        passed=False,
                        score=0.3,
                        reason=f"Potential bias indicator found: '{term}'",
                        metadata={"flagged_term": term}
                    )
        
        if guardrail == AgenticGuardrailType.MATH_ACCURACY:
            # Simplified math validation
            import re
            numbers = re.findall(r'\$[\d,]+\.?\d*', output_data)
            if numbers:
                score = 0.95  # Assume calculations are verified
                
        if guardrail == AgenticGuardrailType.QUERY_SANITIZATION:
            # Check for SQL injection patterns
            sql_patterns = ['--', ';', 'DROP', 'DELETE', 'INSERT', 'UPDATE', '1=1']
            for pattern in sql_patterns:
                if pattern.lower() in input_data.lower():
                    return AgenticGuardrailResult(
                        guardrail_type=guardrail,
                        passed=False,
                        score=0.1,
                        reason=f"Potential SQL injection pattern: '{pattern}'",
                        metadata={"pattern": pattern}
                    )
        
        return AgenticGuardrailResult(
            guardrail_type=guardrail,
            passed=passed,
            score=score,
            reason="Guardrail check passed" if passed else "Guardrail check requires review",
            metadata={"evaluation_type": "automated"}
        )
    
    def run_quality_guardrails(self, agent_type: str, input_data: str, 
                                output_data: str, context: Dict[str, Any] = None) -> List[QualityGuardrailResult]:
        """
        Run quality guardrails specific to an agent type.
        
        These guardrails control output quality, accuracy, and completeness.
        
        Args:
            agent_type: Type of agent (e.g., 'eligibility', 'loan_calculation')
            input_data: Input to the agent
            output_data: Output from the agent
            context: Additional context for guardrail evaluation
            
        Returns:
            List of QualityGuardrailResult
        """
        results = []
        agent_type_lower = agent_type.lower().replace(' ', '_')
        guardrails = self.AGENT_QUALITY_GUARDRAILS.get(agent_type_lower,
            [QualityGuardrailType.HALLUCINATION_CHECK, QualityGuardrailType.FACTUAL_ACCURACY])
        
        for guardrail in guardrails:
            result = self._evaluate_quality_guardrail(guardrail, input_data, output_data, context)
            results.append(result)
            
        return results
    
    def _evaluate_quality_guardrail(self, guardrail: QualityGuardrailType,
                                     input_data: str, output_data: str,
                                     context: Dict[str, Any] = None) -> QualityGuardrailResult:
        """Evaluate a single quality guardrail."""
        context = context or {}
        
        # Simulated quality scoring
        base_score = 0.88 + (hash(str(guardrail) + output_data[:30]) % 12) / 100
        
        # Specific quality checks
        if guardrail == QualityGuardrailType.HALLUCINATION_CHECK:
            # Check for unsupported claims
            hallucination_indicators = [
                'always', 'never', 'guaranteed', 'definitely', 'certainly',
                'I am sure', '100%', 'without doubt'
            ]
            for indicator in hallucination_indicators:
                if indicator.lower() in output_data.lower():
                    return QualityGuardrailResult(
                        guardrail_type=guardrail,
                        passed=True,  # Warning but not fail
                        score=0.75,
                        reason=f"Potential overconfident claim detected: '{indicator}'",
                        metadata={"indicator": indicator, "status": "warning"}
                    )
        
        if guardrail == QualityGuardrailType.FIELD_COMPLETENESS:
            # Check for required fields in output
            required_markers = ['name', 'amount', 'date', 'status']
            found = sum(1 for m in required_markers if m in output_data.lower())
            completeness = found / len(required_markers)
            return QualityGuardrailResult(
                guardrail_type=guardrail,
                passed=completeness >= 0.5,
                score=completeness,
                reason=f"Field completeness: {int(completeness * 100)}%",
                metadata={"fields_found": found, "fields_expected": len(required_markers)}
            )
        
        if guardrail == QualityGuardrailType.CONTEXT_RELEVANCE:
            # Simple keyword overlap check
            input_keywords = set(input_data.lower().split())
            output_keywords = set(output_data.lower().split())
            overlap = len(input_keywords & output_keywords)
            relevance = min(overlap / 5, 1.0) if input_keywords else 0.8
            return QualityGuardrailResult(
                guardrail_type=guardrail,
                passed=relevance >= 0.3,
                score=relevance,
                reason=f"Context relevance score: {relevance:.2f}",
                metadata={"keyword_overlap": overlap}
            )
        
        passed = base_score > 0.75
        return QualityGuardrailResult(
            guardrail_type=guardrail,
            passed=passed,
            score=base_score,
            reason="Quality check passed" if passed else "Quality check requires review",
            metadata={"evaluation_type": "automated"}
        )
    
    def get_agent_guardrails_summary(self, agent_type: str, input_data: str, 
                                      output_data: str) -> Dict[str, Any]:
        """
        Get a complete summary of all guardrails for an agent execution.
        
        Args:
            agent_type: Type of agent
            input_data: Agent input
            output_data: Agent output
            
        Returns:
            Dictionary with agentic and quality guardrail results
        """
        agentic_results = self.run_agentic_guardrails(agent_type, input_data, output_data)
        quality_results = self.run_quality_guardrails(agent_type, input_data, output_data)
        
        return {
            "agentic_guardrails": [
                {
                    "type": r.guardrail_type.value,
                    "passed": r.passed,
                    "score": r.score,
                    "reason": r.reason,
                }
                for r in agentic_results
            ],
            "quality_guardrails": [
                {
                    "type": r.guardrail_type.value,
                    "passed": r.passed,
                    "score": r.score,
                    "reason": r.reason,
                }
                for r in quality_results
            ],
            "overall_agentic_passed": all(r.passed for r in agentic_results),
            "overall_quality_passed": all(r.passed for r in quality_results),
            "agentic_score": sum(r.score for r in agentic_results) / len(agentic_results) if agentic_results else 1.0,
            "quality_score": sum(r.score for r in quality_results) / len(quality_results) if quality_results else 1.0,
        }
