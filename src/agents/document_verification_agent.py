"""
Document Verification Agent - Validates and extracts data from loan documents.
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, List
import random

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


DOCUMENT_VERIFICATION_PROMPT = """You are the Document Verification Agent for loan processing. Your role is to:

1. Verify authenticity and validity of submitted documents
2. Extract key data from documents using OCR/Document Intelligence
3. Cross-reference extracted data with applicant profile
4. Flag discrepancies or potential fraud indicators
5. Ensure all required documents are present

Document Types You Handle:
- Pay stubs (income verification)
- W2 forms (annual income)
- Tax returns (1040, business returns)
- Bank statements (asset verification)
- Photo ID (identity verification)
- Property documents (title, appraisal)

For each document, verify:
- Document authenticity (watermarks, formatting)
- Data consistency across documents
- Dates are current/relevant
- Amounts match stated values

Flag any discrepancies immediately for manual review.
"""


class DocumentVerificationAgent(BaseAgent):
    """
    Agent for verifying loan documents and extracting data.
    """
    
    @property
    def agent_name(self) -> str:
        return "document-verification-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.DOCUMENT_VERIFICATION
    
    @property
    def system_prompt(self) -> str:
        return DOCUMENT_VERIFICATION_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "verify_document",
                    "description": "Verify a document's authenticity and extract key data",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "document_id": {
                                "type": "string",
                                "description": "Unique document identifier"
                            },
                            "document_type": {
                                "type": "string",
                                "enum": ["pay_stub", "w2", "tax_return", "bank_statement", "photo_id", "property_appraisal", "title_document"],
                                "description": "Type of document to verify"
                            }
                        },
                        "required": ["document_id", "document_type"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "extract_document_data",
                    "description": "Extract structured data from a document using OCR",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "document_id": {
                                "type": "string",
                                "description": "Unique document identifier"
                            }
                        },
                        "required": ["document_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "cross_reference_data",
                    "description": "Cross-reference document data with applicant profile",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "Applicant identifier"
                            },
                            "document_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of document IDs to cross-reference"
                            }
                        },
                        "required": ["applicant_id", "document_ids"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_document_completeness",
                    "description": "Check if all required documents are present for a loan application",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "Applicant identifier"
                            },
                            "loan_type": {
                                "type": "string",
                                "enum": ["mortgage", "auto", "personal", "business"],
                                "description": "Type of loan being applied for"
                            }
                        },
                        "required": ["applicant_id", "loan_type"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute document verification tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "verify_document":
            return await self._verify_document(arguments)
        elif tool_name == "extract_document_data":
            return await self._extract_document_data(arguments)
        elif tool_name == "cross_reference_data":
            return await self._cross_reference_data(arguments)
        elif tool_name == "check_document_completeness":
            return await self._check_document_completeness(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _verify_document(self, arguments: Dict) -> str:
        """Mock: Verify document authenticity."""
        document_id = arguments.get("document_id", "UNKNOWN")
        document_type = arguments.get("document_type", "unknown")
        
        verification_results = {
            "pay_stub": {
                "authenticity_score": 0.95,
                "format_valid": True,
                "watermark_present": True,
                "dates_valid": True,
                "employer_verified": True
            },
            "w2": {
                "authenticity_score": 0.98,
                "ein_valid": True,
                "amounts_consistent": True,
                "tax_year": 2025
            },
            "tax_return": {
                "authenticity_score": 0.97,
                "irs_transcript_match": True,
                "agi_verified": True,
                "filing_status": "married_filing_jointly"
            },
            "bank_statement": {
                "authenticity_score": 0.94,
                "institution_verified": True,
                "balance_trend": "stable",
                "suspicious_transactions": False
            },
            "photo_id": {
                "authenticity_score": 0.99,
                "id_type": "drivers_license",
                "expiration_valid": True,
                "photo_match": True,
                "barcode_valid": True
            }
        }
        
        result = verification_results.get(document_type, {
            "authenticity_score": 0.85,
            "needs_manual_review": True
        })
        
        return json.dumps({
            "document_id": document_id,
            "document_type": document_type,
            "verification_status": "verified" if result.get("authenticity_score", 0) > 0.9 else "needs_review",
            "verification_date": datetime.now().isoformat(),
            "results": result,
            "flags": [],
            "confidence": result.get("authenticity_score", 0.85)
        })
    
    async def _extract_document_data(self, arguments: Dict) -> str:
        """Mock: Extract data from document using Document Intelligence."""
        document_id = arguments.get("document_id", "UNKNOWN")
        
        # Simulate OCR extraction
        return json.dumps({
            "document_id": document_id,
            "extraction_date": datetime.now().isoformat(),
            "extracted_fields": {
                "employer_name": "Tech Corp Inc.",
                "employee_name": "John Smith",
                "pay_period": "2026-03-01 to 2026-03-15",
                "gross_pay": 7708.33,
                "net_pay": 5425.00,
                "ytd_gross": 46250.00,
                "federal_tax_withheld": 1156.25,
                "state_tax_withheld": 462.50,
                "social_security": 478.00,
                "medicare": 111.77,
                "401k_contribution": 770.83,
                "health_insurance": 303.98
            },
            "confidence_scores": {
                "employer_name": 0.99,
                "employee_name": 0.98,
                "gross_pay": 0.97,
                "net_pay": 0.97
            },
            "extraction_method": "azure_document_intelligence"
        })
    
    async def _cross_reference_data(self, arguments: Dict) -> str:
        """Mock: Cross-reference document data with profile."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        document_ids = arguments.get("document_ids", [])
        
        return json.dumps({
            "applicant_id": applicant_id,
            "documents_checked": len(document_ids),
            "cross_reference_results": {
                "name_match": True,
                "address_match": True,
                "income_consistent": True,
                "employment_verified": True,
                "discrepancies": []
            },
            "overall_status": "passed",
            "verification_date": datetime.now().isoformat()
        })
    
    async def _check_document_completeness(self, arguments: Dict) -> str:
        """Mock: Check if all required documents are present."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        loan_type = arguments.get("loan_type", "mortgage")
        
        required_docs = {
            "mortgage": ["photo_id", "pay_stub", "w2", "tax_return", "bank_statement", "property_appraisal"],
            "auto": ["photo_id", "pay_stub", "bank_statement"],
            "personal": ["photo_id", "pay_stub", "bank_statement"],
            "business": ["photo_id", "tax_return", "bank_statement", "business_license", "financial_statements"]
        }
        
        required = required_docs.get(loan_type, ["photo_id", "pay_stub"])
        
        # Mock: assume most documents are present
        submitted = required[:-1]  # Missing one document
        missing = [d for d in required if d not in submitted]
        
        return json.dumps({
            "applicant_id": applicant_id,
            "loan_type": loan_type,
            "required_documents": required,
            "submitted_documents": submitted,
            "missing_documents": missing,
            "completeness_percentage": len(submitted) / len(required) * 100,
            "status": "complete" if not missing else "incomplete",
            "next_action": f"Request missing document: {missing[0]}" if missing else "Proceed to verification"
        })
