"""
Signing Agent - Manages digital signature workflows via DocuSign integration.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
import uuid

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


SIGNING_AGENT_PROMPT = """You are the Signing Agent. Your role is to:

1. Create and manage DocuSign envelopes for loan documents
2. Add signers and assign signature locations
3. Send documents for signature
4. Monitor signing progress
5. Retrieve completed signed documents

Signing Workflow:
1. Receive finalized loan packet
2. Create DocuSign envelope
3. Configure signing order (borrower, co-borrower, notary if required)
4. Send for signatures
5. Send reminders as needed
6. Retrieve and verify completed documents

Compliance:
- Ensure eSign consent is obtained
- Maintain audit trail
- Store signed documents securely
- Verify signer identity when required
"""


class SigningAgent(BaseAgent):
    """
    Agent for managing digital signature workflows.
    """
    
    @property
    def agent_name(self) -> str:
        return "signing-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.SIGNING
    
    @property
    def system_prompt(self) -> str:
        return SIGNING_AGENT_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "create_signing_envelope",
                    "description": "Create a DocuSign envelope for loan documents",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "packet_id": {"type": "string"},
                            "applicant_id": {"type": "string"},
                            "signers": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "email": {"type": "string"},
                                        "role": {"type": "string", "enum": ["borrower", "co_borrower", "notary", "title_agent"]}
                                    }
                                }
                            }
                        },
                        "required": ["packet_id", "applicant_id", "signers"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "send_for_signature",
                    "description": "Send envelope to signers",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "envelope_id": {"type": "string"},
                            "email_subject": {"type": "string"},
                            "email_message": {"type": "string"}
                        },
                        "required": ["envelope_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_signing_status",
                    "description": "Check the signing status of an envelope",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "envelope_id": {"type": "string"}
                        },
                        "required": ["envelope_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "send_reminder",
                    "description": "Send reminder to pending signers",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "envelope_id": {"type": "string"},
                            "signer_email": {"type": "string"}
                        },
                        "required": ["envelope_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "retrieve_signed_documents",
                    "description": "Retrieve completed signed documents",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "envelope_id": {"type": "string"},
                            "include_certificate": {"type": "boolean", "description": "Include signing certificate"}
                        },
                        "required": ["envelope_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "void_envelope",
                    "description": "Void an envelope that hasn't been completed",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "envelope_id": {"type": "string"},
                            "void_reason": {"type": "string"}
                        },
                        "required": ["envelope_id", "void_reason"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute signing tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "create_signing_envelope":
            return await self._create_envelope(arguments)
        elif tool_name == "send_for_signature":
            return await self._send_for_signature(arguments)
        elif tool_name == "check_signing_status":
            return await self._check_status(arguments)
        elif tool_name == "send_reminder":
            return await self._send_reminder(arguments)
        elif tool_name == "retrieve_signed_documents":
            return await self._retrieve_documents(arguments)
        elif tool_name == "void_envelope":
            return await self._void_envelope(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _create_envelope(self, arguments: Dict) -> str:
        """Create a DocuSign envelope."""
        packet_id = arguments.get("packet_id", "UNKNOWN")
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        signers = arguments.get("signers", [])
        
        envelope_id = f"ENV-{str(uuid.uuid4())[:8].upper()}"
        
        signer_details = []
        for i, signer in enumerate(signers):
            signer_details.append({
                "signer_id": f"SIGNER-{i+1}",
                "name": signer.get("name", "Unknown"),
                "email": signer.get("email", "").replace("@", "***@"),  # Mask for logs
                "role": signer.get("role", "borrower"),
                "signing_order": i + 1,
                "status": "pending",
                "tabs_assigned": True
            })
        
        return json.dumps({
            "envelope_id": envelope_id,
            "packet_id": packet_id,
            "applicant_id": applicant_id,
            "created_date": datetime.now().isoformat(),
            "status": "created",
            "signers": signer_details,
            "documents_count": 9,
            "signature_tabs_count": 11,
            "esign_consent_required": True,
            "expiration_date": (datetime.now() + timedelta(days=30)).isoformat()
        })
    
    async def _send_for_signature(self, arguments: Dict) -> str:
        """Send envelope for signature."""
        envelope_id = arguments.get("envelope_id", "UNKNOWN")
        email_subject = arguments.get("email_subject", "Please sign your loan documents")
        email_message = arguments.get("email_message", "")
        
        return json.dumps({
            "envelope_id": envelope_id,
            "sent_date": datetime.now().isoformat(),
            "status": "sent",
            "email_subject": email_subject,
            "notifications_sent": 2,
            "expected_completion": (datetime.now() + timedelta(days=3)).isoformat(),
            "signing_url_valid": True,
            "reminder_scheduled": (datetime.now() + timedelta(days=2)).isoformat()
        })
    
    async def _check_status(self, arguments: Dict) -> str:
        """Check envelope signing status."""
        envelope_id = arguments.get("envelope_id", "UNKNOWN")
        
        return json.dumps({
            "envelope_id": envelope_id,
            "status": "completed",
            "status_date": datetime.now().isoformat(),
            "signers_status": [
                {
                    "name": "John Smith",
                    "role": "borrower",
                    "status": "completed",
                    "signed_date": datetime.now().isoformat()
                },
                {
                    "name": "Jane Smith",
                    "role": "co_borrower",
                    "status": "completed",
                    "signed_date": datetime.now().isoformat()
                }
            ],
            "all_signed": True,
            "completion_date": datetime.now().isoformat(),
            "audit_trail_available": True
        })
    
    async def _send_reminder(self, arguments: Dict) -> str:
        """Send reminder to pending signers."""
        envelope_id = arguments.get("envelope_id", "UNKNOWN")
        signer_email = arguments.get("signer_email", "")
        
        return json.dumps({
            "envelope_id": envelope_id,
            "reminder_sent": True,
            "sent_date": datetime.now().isoformat(),
            "recipient": signer_email.replace("@", "***@") if signer_email else "all_pending",
            "reminder_type": "email",
            "next_reminder": (datetime.now() + timedelta(days=1)).isoformat()
        })
    
    async def _retrieve_documents(self, arguments: Dict) -> str:
        """Retrieve signed documents."""
        envelope_id = arguments.get("envelope_id", "UNKNOWN")
        include_certificate = arguments.get("include_certificate", True)
        
        return json.dumps({
            "envelope_id": envelope_id,
            "retrieval_date": datetime.now().isoformat(),
            "documents": [
                {
                    "document_id": "DOC-001",
                    "name": "Loan Agreement",
                    "pages": 15,
                    "signed": True,
                    "url": f"https://docusign.example.com/documents/{envelope_id}/loan_agreement.pdf"
                },
                {
                    "document_id": "DOC-002",
                    "name": "Closing Disclosure",
                    "pages": 5,
                    "signed": True,
                    "url": f"https://docusign.example.com/documents/{envelope_id}/closing_disclosure.pdf"
                }
            ],
            "certificate_of_completion": {
                "included": include_certificate,
                "url": f"https://docusign.example.com/documents/{envelope_id}/certificate.pdf" if include_certificate else None
            },
            "audit_trail": {
                "included": True,
                "url": f"https://docusign.example.com/documents/{envelope_id}/audit_trail.pdf"
            },
            "stored_location": f"blob://loan-documents/{envelope_id}/"
        })
    
    async def _void_envelope(self, arguments: Dict) -> str:
        """Void an envelope."""
        envelope_id = arguments.get("envelope_id", "UNKNOWN")
        void_reason = arguments.get("void_reason", "")
        
        return json.dumps({
            "envelope_id": envelope_id,
            "voided": True,
            "voided_date": datetime.now().isoformat(),
            "void_reason": void_reason,
            "signers_notified": True,
            "can_resend": True
        })
