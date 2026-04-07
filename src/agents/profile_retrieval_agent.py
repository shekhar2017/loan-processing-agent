"""
Profile Retrieval Agent - Retrieves applicant profiles, credit data, and history.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
import random

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


PROFILE_SYSTEM_PROMPT = """You are the Profile Retrieval Agent for loan processing. Your role is to:

1. Retrieve applicant profile information from the database
2. Fetch credit scores and credit history
3. Get employment verification data
4. Pull financial account information
5. Retrieve previous loan history

You have access to these tools:
- get_applicant_profile: Get basic applicant information
- get_credit_report: Fetch credit score and history
- get_employment_history: Retrieve employment verification
- get_financial_accounts: Get bank account and asset information
- get_loan_history: Retrieve previous loan applications

Always provide comprehensive profile data needed for loan decisions.
Ensure all sensitive data is handled according to privacy regulations.
"""


class ProfileRetrievalAgent(BaseAgent):
    """
    Agent for retrieving applicant profiles and related data.
    """
    
    @property
    def agent_name(self) -> str:
        return "profile-retrieval-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.PROFILE_RETRIEVAL
    
    @property
    def system_prompt(self) -> str:
        return PROFILE_SYSTEM_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_applicant_profile",
                    "description": "Retrieve basic applicant profile information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "The unique applicant identifier"
                            }
                        },
                        "required": ["applicant_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_credit_report",
                    "description": "Fetch credit score and full credit history",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "The unique applicant identifier"
                            },
                            "bureau": {
                                "type": "string",
                                "enum": ["equifax", "experian", "transunion", "all"],
                                "description": "Which credit bureau to query"
                            }
                        },
                        "required": ["applicant_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_employment_history",
                    "description": "Retrieve employment verification and history",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "The unique applicant identifier"
                            },
                            "years": {
                                "type": "integer",
                                "description": "Number of years of history to retrieve"
                            }
                        },
                        "required": ["applicant_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_financial_accounts",
                    "description": "Get bank accounts and asset information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "The unique applicant identifier"
                            }
                        },
                        "required": ["applicant_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_loan_history",
                    "description": "Retrieve previous loan applications and history",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "The unique applicant identifier"
                            }
                        },
                        "required": ["applicant_id"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute profile retrieval tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "get_applicant_profile":
            return await self._get_applicant_profile(arguments)
        elif tool_name == "get_credit_report":
            return await self._get_credit_report(arguments)
        elif tool_name == "get_employment_history":
            return await self._get_employment_history(arguments)
        elif tool_name == "get_financial_accounts":
            return await self._get_financial_accounts(arguments)
        elif tool_name == "get_loan_history":
            return await self._get_loan_history(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _get_applicant_profile(self, arguments: Dict) -> str:
        """Mock: Get applicant profile data."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        
        # Mock data - in production, this would query a database
        return json.dumps({
            "applicant_id": applicant_id,
            "status": "active",
            "profile": {
                "first_name": "John",
                "last_name": "Smith",
                "date_of_birth": "1985-06-15",
                "email": "j***@email.com",  # Pre-masked for privacy
                "phone": "***-***-4567",
                "address": {
                    "street": "123 Main St",
                    "city": "Austin",
                    "state": "TX",
                    "zip": "78701"
                },
                "citizenship": "US",
                "marital_status": "married"
            },
            "created_date": "2024-01-15",
            "last_updated": datetime.now().isoformat()
        })
    
    async def _get_credit_report(self, arguments: Dict) -> str:
        """Mock: Get credit report data."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        bureau = arguments.get("bureau", "all")
        
        base_score = random.randint(680, 780)
        
        return json.dumps({
            "applicant_id": applicant_id,
            "report_date": datetime.now().isoformat(),
            "credit_scores": {
                "equifax": base_score + random.randint(-10, 10),
                "experian": base_score + random.randint(-10, 10),
                "transunion": base_score + random.randint(-10, 10)
            } if bureau == "all" else {bureau: base_score},
            "credit_history": {
                "oldest_account_age_months": 120,
                "total_accounts": 8,
                "open_accounts": 5,
                "closed_accounts": 3,
                "delinquent_accounts": 0,
                "collections": 0
            },
            "credit_utilization": 0.28,
            "payment_history": {
                "on_time_percentage": 99.2,
                "late_30_days": 1,
                "late_60_days": 0,
                "late_90_days": 0
            },
            "inquiries_last_6_months": 2,
            "public_records": [],
            "risk_score": "low"
        })
    
    async def _get_employment_history(self, arguments: Dict) -> str:
        """Mock: Get employment history."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        years = arguments.get("years", 5)
        
        return json.dumps({
            "applicant_id": applicant_id,
            "current_employment": {
                "employer": "Tech Corp Inc.",
                "title": "Senior Software Engineer",
                "start_date": "2020-03-01",
                "employment_type": "full_time",
                "annual_salary": 185000,
                "verified": True,
                "verification_date": datetime.now().isoformat()
            },
            "previous_employment": [
                {
                    "employer": "StartupXYZ",
                    "title": "Software Engineer",
                    "start_date": "2017-06-01",
                    "end_date": "2020-02-28",
                    "employment_type": "full_time",
                    "reason_for_leaving": "career_advancement"
                }
            ],
            "total_employment_months": years * 12,
            "employment_gaps": [],
            "income_trend": "increasing"
        })
    
    async def _get_financial_accounts(self, arguments: Dict) -> str:
        """Mock: Get financial accounts data."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        
        return json.dumps({
            "applicant_id": applicant_id,
            "accounts": [
                {
                    "type": "checking",
                    "institution": "Chase Bank",
                    "balance": 45000,
                    "avg_monthly_balance_6mo": 42000,
                    "account_age_months": 96
                },
                {
                    "type": "savings",
                    "institution": "Chase Bank",
                    "balance": 125000,
                    "avg_monthly_balance_6mo": 120000,
                    "account_age_months": 96
                },
                {
                    "type": "investment",
                    "institution": "Fidelity",
                    "balance": 280000,
                    "account_type": "brokerage"
                },
                {
                    "type": "retirement",
                    "institution": "Fidelity",
                    "balance": 450000,
                    "account_type": "401k"
                }
            ],
            "total_liquid_assets": 170000,
            "total_investment_assets": 730000,
            "total_net_worth_estimate": 900000,
            "monthly_cash_flow": 8500
        })
    
    async def _get_loan_history(self, arguments: Dict) -> str:
        """Mock: Get loan history."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        
        return json.dumps({
            "applicant_id": applicant_id,
            "existing_loans": [
                {
                    "type": "auto_loan",
                    "lender": "Capital One",
                    "original_amount": 35000,
                    "current_balance": 12000,
                    "monthly_payment": 550,
                    "interest_rate": 4.9,
                    "status": "current",
                    "payment_history": "perfect"
                }
            ],
            "previous_loans": [
                {
                    "type": "student_loan",
                    "lender": "Federal",
                    "original_amount": 45000,
                    "final_balance": 0,
                    "status": "paid_off",
                    "paid_off_date": "2022-08-15"
                }
            ],
            "total_current_debt": 12000,
            "total_monthly_obligations": 550,
            "previous_applications": [
                {
                    "date": "2022-05-10",
                    "type": "auto_loan",
                    "amount": 35000,
                    "status": "approved",
                    "lender": "Capital One"
                }
            ]
        })
