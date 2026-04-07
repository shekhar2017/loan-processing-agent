"""
Eligibility Agent - Assesses loan eligibility based on criteria and guidelines.
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, List

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


ELIGIBILITY_SYSTEM_PROMPT = """You are the Loan Eligibility Assessment Agent. Your role is to:

1. Evaluate applicants against lending criteria
2. Calculate debt-to-income (DTI) ratios
3. Assess credit risk based on credit reports
4. Check loan-to-value (LTV) ratios for secured loans
5. Determine eligibility for different loan products
6. Provide clear reasons for approval or denial

Eligibility Criteria You Evaluate:
- Credit Score Requirements (minimum varies by loan type)
- Debt-to-Income Ratio (typically max 43% for qualified mortgages)
- Employment Stability (minimum 24 months same industry)
- Down Payment / Equity Requirements
- Property Requirements (for mortgages)

Compliance Requirements:
- ECOA: No discrimination based on protected characteristics
- FCRA: Accurate credit information usage
- Provide adverse action notices when denying applications

Always provide clear, quantitative reasoning for decisions.
"""


class EligibilityAgent(BaseAgent):
    """
    Agent for assessing loan eligibility.
    """
    
    @property
    def agent_name(self) -> str:
        return "eligibility-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.ELIGIBILITY
    
    @property
    def system_prompt(self) -> str:
        return ELIGIBILITY_SYSTEM_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "calculate_dti_ratio",
                    "description": "Calculate debt-to-income ratio",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "monthly_income": {
                                "type": "number",
                                "description": "Monthly gross income"
                            },
                            "monthly_debts": {
                                "type": "number",
                                "description": "Total monthly debt payments"
                            },
                            "proposed_payment": {
                                "type": "number",
                                "description": "Proposed new loan payment"
                            }
                        },
                        "required": ["monthly_income", "monthly_debts"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "assess_credit_risk",
                    "description": "Assess credit risk based on credit profile",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "credit_score": {
                                "type": "integer",
                                "description": "Applicant's credit score"
                            },
                            "credit_history_months": {
                                "type": "integer",
                                "description": "Months of credit history"
                            },
                            "delinquencies": {
                                "type": "integer",
                                "description": "Number of delinquencies in past 24 months"
                            }
                        },
                        "required": ["credit_score"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate_ltv_ratio",
                    "description": "Calculate loan-to-value ratio for secured loans",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "loan_amount": {
                                "type": "number",
                                "description": "Requested loan amount"
                            },
                            "property_value": {
                                "type": "number",
                                "description": "Appraised property value"
                            }
                        },
                        "required": ["loan_amount", "property_value"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_eligibility",
                    "description": "Comprehensive eligibility check for a loan application",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "Applicant identifier"
                            },
                            "loan_type": {
                                "type": "string",
                                "enum": ["conventional_mortgage", "fha_mortgage", "va_mortgage", "jumbo_mortgage", "auto", "personal"],
                                "description": "Type of loan"
                            },
                            "loan_amount": {
                                "type": "number",
                                "description": "Requested loan amount"
                            },
                            "credit_score": {
                                "type": "integer",
                                "description": "Applicant's credit score"
                            },
                            "annual_income": {
                                "type": "number",
                                "description": "Annual gross income"
                            },
                            "monthly_debts": {
                                "type": "number",
                                "description": "Current monthly debt obligations"
                            },
                            "down_payment": {
                                "type": "number",
                                "description": "Down payment amount (for secured loans)"
                            }
                        },
                        "required": ["applicant_id", "loan_type", "loan_amount", "credit_score", "annual_income"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "generate_adverse_action_notice",
                    "description": "Generate adverse action notice for denied applications",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "applicant_id": {
                                "type": "string",
                                "description": "Applicant identifier"
                            },
                            "denial_reasons": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Reasons for denial"
                            }
                        },
                        "required": ["applicant_id", "denial_reasons"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute eligibility assessment tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "calculate_dti_ratio":
            return await self._calculate_dti_ratio(arguments)
        elif tool_name == "assess_credit_risk":
            return await self._assess_credit_risk(arguments)
        elif tool_name == "calculate_ltv_ratio":
            return await self._calculate_ltv_ratio(arguments)
        elif tool_name == "check_eligibility":
            return await self._check_eligibility(arguments)
        elif tool_name == "generate_adverse_action_notice":
            return await self._generate_adverse_action_notice(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    async def _calculate_dti_ratio(self, arguments: Dict) -> str:
        """Calculate debt-to-income ratio."""
        monthly_income = arguments.get("monthly_income", 0)
        monthly_debts = arguments.get("monthly_debts", 0)
        proposed_payment = arguments.get("proposed_payment", 0)
        
        if monthly_income == 0:
            return json.dumps({"error": "Monthly income cannot be zero"})
        
        current_dti = (monthly_debts / monthly_income) * 100
        proposed_dti = ((monthly_debts + proposed_payment) / monthly_income) * 100
        
        return json.dumps({
            "monthly_income": monthly_income,
            "current_monthly_debts": monthly_debts,
            "proposed_payment": proposed_payment,
            "current_dti_ratio": round(current_dti, 2),
            "proposed_dti_ratio": round(proposed_dti, 2),
            "max_qualified_mortgage_dti": 43.0,
            "max_conventional_dti": 50.0,
            "dti_status": "acceptable" if proposed_dti <= 43 else "high" if proposed_dti <= 50 else "exceeds_limits"
        })
    
    async def _assess_credit_risk(self, arguments: Dict) -> str:
        """Assess credit risk level."""
        credit_score = arguments.get("credit_score", 0)
        credit_history_months = arguments.get("credit_history_months", 0)
        delinquencies = arguments.get("delinquencies", 0)
        
        # Risk categorization
        if credit_score >= 740:
            risk_category = "excellent"
            risk_score = 1
        elif credit_score >= 700:
            risk_category = "good"
            risk_score = 2
        elif credit_score >= 660:
            risk_category = "fair"
            risk_score = 3
        elif credit_score >= 620:
            risk_category = "poor"
            risk_score = 4
        else:
            risk_category = "very_poor"
            risk_score = 5
        
        # Adjust for delinquencies
        if delinquencies > 0:
            risk_score = min(5, risk_score + 1)
        
        # Credit history adjustment
        if credit_history_months < 24:
            thin_file = True
            risk_score = min(5, risk_score + 1)
        else:
            thin_file = False
        
        return json.dumps({
            "credit_score": credit_score,
            "credit_history_months": credit_history_months,
            "delinquencies": delinquencies,
            "risk_category": risk_category,
            "risk_score": risk_score,
            "thin_file": thin_file,
            "recommended_products": self._get_recommended_products(credit_score, risk_score)
        })
    
    def _get_recommended_products(self, credit_score: int, risk_score: int) -> List[str]:
        """Get recommended loan products based on risk profile."""
        products = []
        if credit_score >= 620:
            products.append("conventional_mortgage")
        if credit_score >= 580:
            products.append("fha_mortgage")
        if credit_score >= 640:
            products.append("va_mortgage")
        if credit_score >= 700:
            products.append("jumbo_mortgage")
        if credit_score >= 600:
            products.extend(["auto_loan", "personal_loan"])
        return products
    
    async def _calculate_ltv_ratio(self, arguments: Dict) -> str:
        """Calculate loan-to-value ratio."""
        loan_amount = arguments.get("loan_amount", 0)
        property_value = arguments.get("property_value", 0)
        
        if property_value == 0:
            return json.dumps({"error": "Property value cannot be zero"})
        
        ltv = (loan_amount / property_value) * 100
        down_payment = property_value - loan_amount
        down_payment_percent = (down_payment / property_value) * 100
        
        pmi_required = ltv > 80
        
        return json.dumps({
            "loan_amount": loan_amount,
            "property_value": property_value,
            "ltv_ratio": round(ltv, 2),
            "down_payment": down_payment,
            "down_payment_percent": round(down_payment_percent, 2),
            "pmi_required": pmi_required,
            "ltv_status": "excellent" if ltv <= 80 else "acceptable" if ltv <= 95 else "high",
            "max_conventional_ltv": 97,
            "max_fha_ltv": 96.5
        })
    
    async def _check_eligibility(self, arguments: Dict) -> str:
        """Comprehensive eligibility check."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        loan_type = arguments.get("loan_type", "conventional_mortgage")
        loan_amount = arguments.get("loan_amount", 0)
        credit_score = arguments.get("credit_score", 0)
        annual_income = arguments.get("annual_income", 0)
        monthly_debts = arguments.get("monthly_debts", 0)
        down_payment = arguments.get("down_payment", 0)
        
        # Loan type requirements
        requirements = {
            "conventional_mortgage": {"min_credit": 620, "max_dti": 50, "min_down_pct": 3},
            "fha_mortgage": {"min_credit": 580, "max_dti": 57, "min_down_pct": 3.5},
            "va_mortgage": {"min_credit": 620, "max_dti": 60, "min_down_pct": 0},
            "jumbo_mortgage": {"min_credit": 700, "max_dti": 43, "min_down_pct": 10},
            "auto": {"min_credit": 550, "max_dti": 50, "min_down_pct": 0},
            "personal": {"min_credit": 580, "max_dti": 45, "min_down_pct": 0}
        }
        
        req = requirements.get(loan_type, requirements["conventional_mortgage"])
        
        # Calculate metrics
        monthly_income = annual_income / 12
        estimated_payment = loan_amount * 0.006  # Rough estimate
        proposed_dti = ((monthly_debts + estimated_payment) / monthly_income) * 100 if monthly_income > 0 else 100
        
        property_value = loan_amount + down_payment if down_payment else loan_amount * 1.25
        ltv = (loan_amount / property_value) * 100 if property_value > 0 else 100
        down_pct = (down_payment / property_value) * 100 if property_value > 0 else 0
        
        # Eligibility checks
        issues = []
        if credit_score < req["min_credit"]:
            issues.append(f"Credit score {credit_score} below minimum {req['min_credit']}")
        if proposed_dti > req["max_dti"]:
            issues.append(f"DTI ratio {proposed_dti:.1f}% exceeds maximum {req['max_dti']}%")
        if down_pct < req["min_down_pct"]:
            issues.append(f"Down payment {down_pct:.1f}% below minimum {req['min_down_pct']}%")
        
        eligible = len(issues) == 0
        
        return json.dumps({
            "applicant_id": applicant_id,
            "loan_type": loan_type,
            "loan_amount": loan_amount,
            "eligible": eligible,
            "eligibility_status": "approved" if eligible else "denied",
            "assessment_date": datetime.now().isoformat(),
            "metrics": {
                "credit_score": credit_score,
                "dti_ratio": round(proposed_dti, 2),
                "ltv_ratio": round(ltv, 2),
                "down_payment_percent": round(down_pct, 2)
            },
            "requirements": req,
            "issues": issues,
            "conditions": [] if not eligible else [
                "Subject to property appraisal",
                "Subject to title verification",
                "Subject to employment verification"
            ],
            "next_steps": ["Request missing documentation", "Provide adverse action notice"] if not eligible else [
                "Proceed to loan calculation",
                "Order property appraisal"
            ]
        })
    
    async def _generate_adverse_action_notice(self, arguments: Dict) -> str:
        """Generate adverse action notice per FCRA requirements."""
        applicant_id = arguments.get("applicant_id", "UNKNOWN")
        denial_reasons = arguments.get("denial_reasons", [])
        
        return json.dumps({
            "notice_type": "adverse_action",
            "applicant_id": applicant_id,
            "notice_date": datetime.now().isoformat(),
            "denial_reasons": denial_reasons[:4],  # FCRA requires up to 4 reasons
            "credit_bureau_used": {
                "name": "Experian",
                "address": "P.O. Box 4500, Allen, TX 75013",
                "phone": "1-888-397-3742"
            },
            "applicant_rights": [
                "You have the right to obtain a free copy of your credit report within 60 days",
                "You have the right to dispute the accuracy of information in your credit report",
                "The credit bureau did not make this decision and cannot explain why it was made"
            ],
            "fcra_compliant": True
        })
