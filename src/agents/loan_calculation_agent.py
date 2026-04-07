"""
Loan Calculation Agent - Computes loan terms, payments, and amortization.
"""
import json
import logging
import math
from datetime import datetime, timedelta
from typing import Any, Dict, List

from .base_agent import BaseAgent, AgentType

logger = logging.getLogger(__name__)


LOAN_CALCULATION_PROMPT = """You are the Loan Calculation Agent. Your role is to:

1. Calculate loan terms and interest rates based on risk profile
2. Generate amortization schedules
3. Compute monthly payments (principal, interest, taxes, insurance)
4. Calculate total cost of loan over its lifetime
5. Compare different loan scenarios
6. Provide APR disclosures as required by TILA

Key Calculations You Perform:
- Monthly payment (PITI for mortgages)
- Amortization schedule
- Total interest paid
- Loan payoff scenarios (extra payments)
- Refinance break-even analysis

COMPLIANCE: Always include APR disclosure when presenting loan terms.
All calculations must be accurate to support Truth in Lending Act requirements.
"""


class LoanCalculationAgent(BaseAgent):
    """
    Agent for loan calculations and financial modeling.
    """
    
    @property
    def agent_name(self) -> str:
        return "loan-calculation-agent"
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.LOAN_CALCULATION
    
    @property
    def system_prompt(self) -> str:
        return LOAN_CALCULATION_PROMPT
    
    @property
    def tools(self) -> List[Dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "calculate_monthly_payment",
                    "description": "Calculate monthly loan payment",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "loan_amount": {"type": "number", "description": "Principal loan amount"},
                            "interest_rate": {"type": "number", "description": "Annual interest rate (as decimal, e.g., 0.065 for 6.5%)"},
                            "term_months": {"type": "integer", "description": "Loan term in months"},
                            "include_escrow": {"type": "boolean", "description": "Include taxes and insurance estimate"}
                        },
                        "required": ["loan_amount", "interest_rate", "term_months"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "generate_amortization_schedule",
                    "description": "Generate full amortization schedule",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "loan_amount": {"type": "number"},
                            "interest_rate": {"type": "number"},
                            "term_months": {"type": "integer"},
                            "start_date": {"type": "string", "description": "Loan start date (YYYY-MM-DD)"},
                            "extra_payment": {"type": "number", "description": "Optional extra monthly payment"}
                        },
                        "required": ["loan_amount", "interest_rate", "term_months"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate_apr",
                    "description": "Calculate Annual Percentage Rate including fees (TILA requirement)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "loan_amount": {"type": "number"},
                            "interest_rate": {"type": "number"},
                            "term_months": {"type": "integer"},
                            "origination_fee": {"type": "number"},
                            "points": {"type": "number", "description": "Discount points"},
                            "other_fees": {"type": "number"}
                        },
                        "required": ["loan_amount", "interest_rate", "term_months"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "determine_interest_rate",
                    "description": "Determine interest rate based on loan type and credit profile",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "loan_type": {"type": "string", "enum": ["conventional_30yr", "conventional_15yr", "fha_30yr", "va_30yr", "jumbo_30yr", "auto", "personal"]},
                            "credit_score": {"type": "integer"},
                            "ltv_ratio": {"type": "number"},
                            "dti_ratio": {"type": "number"}
                        },
                        "required": ["loan_type", "credit_score"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "compare_loan_scenarios",
                    "description": "Compare multiple loan scenarios side by side",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "scenarios": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "loan_amount": {"type": "number"},
                                        "interest_rate": {"type": "number"},
                                        "term_months": {"type": "integer"}
                                    }
                                }
                            }
                        },
                        "required": ["scenarios"]
                    }
                }
            }
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute loan calculation tools."""
        logger.info(f"[{self.agent_name}] Executing: {tool_name} with {arguments}")
        
        if tool_name == "calculate_monthly_payment":
            return await self._calculate_monthly_payment(arguments)
        elif tool_name == "generate_amortization_schedule":
            return await self._generate_amortization_schedule(arguments)
        elif tool_name == "calculate_apr":
            return await self._calculate_apr(arguments)
        elif tool_name == "determine_interest_rate":
            return await self._determine_interest_rate(arguments)
        elif tool_name == "compare_loan_scenarios":
            return await self._compare_loan_scenarios(arguments)
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    
    def _calculate_pmt(self, principal: float, rate: float, periods: int) -> float:
        """Calculate payment using standard amortization formula."""
        if rate == 0:
            return principal / periods
        monthly_rate = rate / 12
        return principal * (monthly_rate * (1 + monthly_rate)**periods) / ((1 + monthly_rate)**periods - 1)
    
    async def _calculate_monthly_payment(self, arguments: Dict) -> str:
        """Calculate monthly loan payment."""
        loan_amount = arguments.get("loan_amount", 0)
        interest_rate = arguments.get("interest_rate", 0)
        term_months = arguments.get("term_months", 360)
        include_escrow = arguments.get("include_escrow", False)
        
        principal_interest = self._calculate_pmt(loan_amount, interest_rate, term_months)
        
        result = {
            "loan_amount": loan_amount,
            "interest_rate": interest_rate,
            "interest_rate_percent": f"{interest_rate * 100:.3f}%",
            "term_months": term_months,
            "term_years": term_months // 12,
            "monthly_principal_interest": round(principal_interest, 2),
            "total_interest": round(principal_interest * term_months - loan_amount, 2),
            "total_cost": round(principal_interest * term_months, 2)
        }
        
        if include_escrow:
            # Estimate property taxes and insurance
            annual_taxes = loan_amount * 0.012  # ~1.2% of home value
            annual_insurance = loan_amount * 0.005  # ~0.5% of home value
            monthly_escrow = (annual_taxes + annual_insurance) / 12
            
            result["monthly_taxes"] = round(annual_taxes / 12, 2)
            result["monthly_insurance"] = round(annual_insurance / 12, 2)
            result["monthly_escrow"] = round(monthly_escrow, 2)
            result["total_monthly_payment"] = round(principal_interest + monthly_escrow, 2)
        else:
            result["total_monthly_payment"] = round(principal_interest, 2)
        
        return json.dumps(result)
    
    async def _generate_amortization_schedule(self, arguments: Dict) -> str:
        """Generate amortization schedule."""
        loan_amount = arguments.get("loan_amount", 0)
        interest_rate = arguments.get("interest_rate", 0)
        term_months = arguments.get("term_months", 360)
        start_date = arguments.get("start_date", datetime.now().strftime("%Y-%m-%d"))
        extra_payment = arguments.get("extra_payment", 0)
        
        monthly_rate = interest_rate / 12
        monthly_payment = self._calculate_pmt(loan_amount, interest_rate, term_months) + extra_payment
        
        balance = loan_amount
        schedule = []
        total_interest = 0
        actual_term = 0
        
        current_date = datetime.strptime(start_date, "%Y-%m-%d")
        
        for month in range(1, term_months + 1):
            if balance <= 0:
                break
            
            interest_payment = balance * monthly_rate
            principal_payment = min(monthly_payment - interest_payment, balance)
            balance = max(0, balance - principal_payment)
            total_interest += interest_payment
            actual_term = month
            
            # Only include every 12th month (annual summary) to keep response size reasonable
            if month % 12 == 0 or month == 1 or balance == 0:
                schedule.append({
                    "month": month,
                    "date": current_date.strftime("%Y-%m-%d"),
                    "payment": round(monthly_payment, 2),
                    "principal": round(principal_payment, 2),
                    "interest": round(interest_payment, 2),
                    "balance": round(balance, 2)
                })
            
            current_date += timedelta(days=30)
        
        return json.dumps({
            "loan_amount": loan_amount,
            "interest_rate": interest_rate,
            "monthly_payment": round(monthly_payment, 2),
            "extra_payment": extra_payment,
            "original_term_months": term_months,
            "actual_term_months": actual_term,
            "months_saved": term_months - actual_term if extra_payment else 0,
            "total_interest_paid": round(total_interest, 2),
            "interest_saved": round(self._calculate_pmt(loan_amount, interest_rate, term_months) * term_months - loan_amount - total_interest, 2) if extra_payment else 0,
            "schedule_summary": schedule[:5] + schedule[-3:] if len(schedule) > 8 else schedule,
            "note": "Showing first year, annual milestones, and final payments"
        })
    
    async def _calculate_apr(self, arguments: Dict) -> str:
        """Calculate APR including fees (TILA disclosure)."""
        loan_amount = arguments.get("loan_amount", 0)
        interest_rate = arguments.get("interest_rate", 0)
        term_months = arguments.get("term_months", 360)
        origination_fee = arguments.get("origination_fee", 0)
        points = arguments.get("points", 0)
        other_fees = arguments.get("other_fees", 0)
        
        # Total fees
        point_cost = loan_amount * (points / 100) if points else 0
        total_fees = origination_fee + point_cost + other_fees
        
        # Effective loan amount (what borrower actually receives)
        effective_amount = loan_amount - total_fees
        
        # Monthly payment based on face value
        monthly_payment = self._calculate_pmt(loan_amount, interest_rate, term_months)
        
        # APR calculation using Newton-Raphson approximation
        # APR is the rate that makes the present value of payments equal to effective amount
        apr = interest_rate  # Start with nominal rate
        
        for _ in range(100):
            monthly_apr = apr / 12
            pv = monthly_payment * ((1 - (1 + monthly_apr)**(-term_months)) / monthly_apr)
            pv_derivative = monthly_payment * (
                (term_months * (1 + monthly_apr)**(-term_months - 1)) / monthly_apr -
                ((1 - (1 + monthly_apr)**(-term_months)) / (monthly_apr**2))
            ) / 12
            
            diff = pv - effective_amount
            if abs(diff) < 0.01:
                break
            apr = apr - diff / pv_derivative
        
        return json.dumps({
            "loan_amount": loan_amount,
            "nominal_interest_rate": interest_rate,
            "nominal_rate_percent": f"{interest_rate * 100:.3f}%",
            "apr": round(apr, 5),
            "apr_percent": f"{apr * 100:.3f}%",
            "fees_detail": {
                "origination_fee": origination_fee,
                "points": points,
                "point_cost": round(point_cost, 2),
                "other_fees": other_fees,
                "total_fees": round(total_fees, 2)
            },
            "monthly_payment": round(monthly_payment, 2),
            "total_loan_cost": round(monthly_payment * term_months + total_fees, 2),
            "tila_compliant": True,
            "disclosure": f"Annual Percentage Rate (APR): {apr * 100:.3f}%. Your actual rate may vary."
        })
    
    async def _determine_interest_rate(self, arguments: Dict) -> str:
        """Determine interest rate based on profile."""
        loan_type = arguments.get("loan_type", "conventional_30yr")
        credit_score = arguments.get("credit_score", 700)
        ltv_ratio = arguments.get("ltv_ratio", 80)
        dti_ratio = arguments.get("dti_ratio", 35)
        
        # Base rates (mock current market rates)
        base_rates = {
            "conventional_30yr": 0.0685,
            "conventional_15yr": 0.0595,
            "fha_30yr": 0.0655,
            "va_30yr": 0.0625,
            "jumbo_30yr": 0.0725,
            "auto": 0.0695,
            "personal": 0.1150
        }
        
        base_rate = base_rates.get(loan_type, 0.07)
        
        # Credit score adjustments
        if credit_score >= 760:
            rate_adjustment = -0.005
        elif credit_score >= 720:
            rate_adjustment = -0.0025
        elif credit_score >= 680:
            rate_adjustment = 0
        elif credit_score >= 640:
            rate_adjustment = 0.01
        else:
            rate_adjustment = 0.025
        
        # LTV adjustment
        if ltv_ratio > 95:
            rate_adjustment += 0.005
        elif ltv_ratio > 90:
            rate_adjustment += 0.0025
        
        final_rate = base_rate + rate_adjustment
        
        return json.dumps({
            "loan_type": loan_type,
            "credit_score": credit_score,
            "ltv_ratio": ltv_ratio,
            "base_rate": base_rate,
            "base_rate_percent": f"{base_rate * 100:.3f}%",
            "adjustments": {
                "credit_adjustment": round(rate_adjustment - (0.005 if ltv_ratio > 95 else 0.0025 if ltv_ratio > 90 else 0), 4),
                "ltv_adjustment": 0.005 if ltv_ratio > 95 else 0.0025 if ltv_ratio > 90 else 0
            },
            "final_rate": round(final_rate, 5),
            "final_rate_percent": f"{final_rate * 100:.3f}%",
            "rate_lock_available": True,
            "rate_lock_period_days": 60
        })
    
    async def _compare_loan_scenarios(self, arguments: Dict) -> str:
        """Compare multiple loan scenarios."""
        scenarios = arguments.get("scenarios", [])
        
        comparisons = []
        for scenario in scenarios:
            monthly = self._calculate_pmt(
                scenario.get("loan_amount", 0),
                scenario.get("interest_rate", 0),
                scenario.get("term_months", 360)
            )
            total_cost = monthly * scenario.get("term_months", 360)
            total_interest = total_cost - scenario.get("loan_amount", 0)
            
            comparisons.append({
                "name": scenario.get("name", "Unnamed"),
                "loan_amount": scenario.get("loan_amount"),
                "interest_rate": f"{scenario.get('interest_rate', 0) * 100:.3f}%",
                "term_months": scenario.get("term_months"),
                "monthly_payment": round(monthly, 2),
                "total_interest": round(total_interest, 2),
                "total_cost": round(total_cost, 2)
            })
        
        # Sort by total cost
        comparisons.sort(key=lambda x: x["total_cost"])
        
        return json.dumps({
            "scenario_count": len(comparisons),
            "comparisons": comparisons,
            "recommendation": comparisons[0]["name"] if comparisons else None,
            "savings_vs_worst": round(comparisons[-1]["total_cost"] - comparisons[0]["total_cost"], 2) if len(comparisons) > 1 else 0
        })
