"""
Packet Assembly Agent - Compiles loan documentation packages.
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, List

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


PACKET_ASSEMBLY_PROMPT = """You are the Packet Assembly Agent. Your role is to:

1. Compile complete loan documentation packages
2. Ensure all required disclosures are included
3. Generate document checklists
4. Order documents in correct sequence
5. Validate packet completeness before submission

Required Documents for Different Loan Types:
- Mortgage: Loan Estimate, Closing Disclosure, Note, Deed of Trust, Title Insurance, Appraisal
- Auto: Loan Agreement, Title Application, GAP Insurance (optional)
- Personal: Loan Agreement, Truth in Lending Disclosure, Payment Schedule

Compliance Requirements:
- TILA disclosures must be provided
- RESPA requirements for mortgage loans
- All documents must be dated correctly
- Signatures required on appropriate pages

Ensure packets are complete before sending for signatures.
"""


class PacketAssemblyAgent(BaseAgent):
    """
    Agent for assembling loan documentation packages.
    """
    
    @property
    def agent_name(self) -> str:
        return "packet-assembly-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.PACKET_ASSEMBLY
    
    @property
    def system_prompt(self) -> str:
        return PACKET_ASSEMBLY_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "create_loan_packet",
                    "description": "Create a new loan documentation packet",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {"type": "string"},
                            "loan_type": {"type": "string", "enum": ["mortgage", "auto", "personal", "business"]},
                            "loan_details": {
                                "type": "object",
                                "properties": {
                                    "loan_amount": {"type": "number"},
                                    "interest_rate": {"type": "number"},
                                    "term_months": {"type": "integer"}
                                }
                            }
                        },
                        "required": ["applicant_id", "loan_type", "loan_details"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "generate_disclosure_documents",
                    "description": "Generate required disclosure documents for a loan",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "packet_id": {"type": "string"},
                            "disclosure_types": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Types of disclosures to generate"
                            }
                        },
                        "required": ["packet_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "add_document_to_packet",
                    "description": "Add a verified document to the loan packet",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "packet_id": {"type": "string"},
                            "document_id": {"type": "string"},
                            "document_type": {"type": "string"}
                        },
                        "required": ["packet_id", "document_id", "document_type"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "validate_packet_completeness",
                    "description": "Validate that all required documents are present",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "packet_id": {"type": "string"}
                        },
                        "required": ["packet_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "finalize_packet",
                    "description": "Finalize packet and prepare for signing",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "packet_id": {"type": "string"}
                        },
                        "required": ["packet_id"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute packet assembly tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "create_loan_packet":
            return await self._create_loan_packet(arguments)
        elif tool_name == "generate_disclosure_documents":
            return await self._generate_disclosure_documents(arguments)
        elif tool_name == "add_document_to_packet":
            return await self._add_document_to_packet(arguments)
        elif tool_name == "validate_packet_completeness":
            return await self._validate_packet_completeness(arguments)
        elif tool_name == "finalize_packet":
            return await self._finalize_packet(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _create_loan_packet(self, arguments: Dict) -> str:
        """Create a new loan packet."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        loan_type = arguments.get("loan_type", "mortgage")
        loan_details = arguments.get("loan_details", {})
        
        packet_id = f"PKT-{applicant_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        required_documents = {
            "mortgage": [
                "loan_estimate",
                "closing_disclosure",
                "promissory_note",
                "deed_of_trust",
                "title_insurance_commitment",
                "property_appraisal",
                "homeowners_insurance",
                "flood_certification",
                "final_tila_disclosure"
            ],
            "auto": [
                "loan_agreement",
                "truth_in_lending_disclosure",
                "title_application",
                "vehicle_inspection",
                "insurance_verification"
            ],
            "personal": [
                "loan_agreement",
                "truth_in_lending_disclosure",
                "payment_schedule",
                "direct_debit_authorization"
            ],
            "business": [
                "loan_agreement",
                "personal_guarantee",
                "business_financial_statements",
                "ucc_filing",
                "corporate_resolution"
            ]
        }
        
        return json.dumps({
            "packet_id": packet_id,
            "applicant_id": applicant_id,
            "loan_type": loan_type,
            "loan_details": loan_details,
            "created_date": datetime.now().isoformat(),
            "status": "draft",
            "required_documents": required_documents.get(loan_type, []),
            "included_documents": [],
            "pending_documents": required_documents.get(loan_type, []),
            "completeness_percentage": 0
        })
    
    async def _generate_disclosure_documents(self, arguments: Dict) -> str:
        """Generate disclosure documents."""
        packet_id = arguments.get("packet_id", "UNKNOWN")
        disclosure_types = arguments.get("disclosure_types", [
            "loan_estimate",
            "truth_in_lending_disclosure",
            "closing_disclosure"
        ])
        
        generated = []
        for disclosure in disclosure_types:
            doc_id = f"DOC-{disclosure.upper()[:4]}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            generated.append({
                "document_id": doc_id,
                "document_type": disclosure,
                "generated_date": datetime.now().isoformat(),
                "status": "generated",
                "requires_signature": disclosure in ["loan_estimate", "closing_disclosure", "promissory_note"]
            })
        
        return json.dumps({
            "packet_id": packet_id,
            "disclosures_generated": len(generated),
            "documents": generated,
            "compliance_status": "TILA_compliant",
            "next_action": "Add documents to packet"
        })
    
    async def _add_document_to_packet(self, arguments: Dict) -> str:
        """Add document to packet."""
        packet_id = arguments.get("packet_id", "UNKNOWN")
        document_id = arguments.get("document_id", "UNKNOWN")
        document_type = arguments.get("document_type", "unknown")
        
        return json.dumps({
            "packet_id": packet_id,
            "document_id": document_id,
            "document_type": document_type,
            "added_date": datetime.now().isoformat(),
            "status": "added",
            "position_in_packet": "document_type_determines_order"
        })
    
    async def _validate_packet_completeness(self, arguments: Dict) -> str:
        """Validate packet completeness."""
        packet_id = arguments.get("packet_id", "UNKNOWN")
        
        # Mock validation
        return json.dumps({
            "packet_id": packet_id,
            "validation_date": datetime.now().isoformat(),
            "is_complete": True,
            "completeness_percentage": 100,
            "document_count": 9,
            "validation_results": {
                "all_required_documents_present": True,
                "all_disclosures_current": True,
                "dates_consistent": True,
                "amounts_match": True,
                "signatures_required": 5
            },
            "compliance_check": {
                "tila_compliant": True,
                "respa_compliant": True,
                "ecoa_compliant": True
            },
            "ready_for_signing": True
        })
    
    async def _finalize_packet(self, arguments: Dict) -> str:
        """Finalize packet for signing."""
        packet_id = arguments.get("packet_id", "UNKNOWN")
        
        return json.dumps({
            "packet_id": packet_id,
            "finalized_date": datetime.now().isoformat(),
            "status": "finalized",
            "total_pages": 87,
            "signature_locations": [
                {"document": "promissory_note", "page": 3, "count": 2},
                {"document": "deed_of_trust", "page": 15, "count": 4},
                {"document": "closing_disclosure", "page": 5, "count": 3},
                {"document": "loan_estimate", "page": 3, "count": 2}
            ],
            "estimated_signing_time_minutes": 45,
            "next_action": "Send to Signing Agent",
            "packet_url": f"https://storage.example.com/packets/{packet_id}.pdf"
        })
