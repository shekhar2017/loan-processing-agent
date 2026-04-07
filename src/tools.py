"""
Mock Tools for Loan Processing Agent POC
In production, these would integrate with actual backend systems.
"""
import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any


async def verify_document(document_type: str, document_id: str) -> str:
    """
    Mock document verification tool.
    
    In production, this would:
    - Call Azure Document Intelligence for OCR
    - Validate against fraud detection services
    - Check document authenticity
    
    Args:
        document_type: Type of document (pay_stub, tax_return, bank_statement, id_document)
        document_id: Unique document identifier
        
    Returns:
        JSON string with verification results
    """
    # Simulate document verification
    verification_results = {
        "pay_stub": {
            "verified": True,
            "employer": "Contoso Technologies Inc.",
            "gross_income": 8500.00,
            "net_income": 6200.00,
            "pay_period": "bi-weekly",
            "employment_status": "Full-time",
            "verification_date": datetime.now().isoformat(),
            "confidence_score": 0.95
        },
        "tax_return": {
            "verified": True,
            "tax_year": 2025,
            "adjusted_gross_income": 195000.00,
            "filing_status": "Married Filing Jointly",
            "self_employment_income": 0.00,
            "verification_date": datetime.now().isoformat(),
            "confidence_score": 0.92
        },
        "bank_statement": {
            "verified": True,
            "account_type": "Checking",
            "average_balance": 25000.00,
            "monthly_deposits": 17500.00,
            "overdraft_count": 0,
            "statement_period": "Last 3 months",
            "verification_date": datetime.now().isoformat(),
            "confidence_score": 0.98
        },
        "id_document": {
            "verified": True,
            "document_type": "Driver's License",
            "expiration_valid": True,
            "name_match": True,
            "address_match": True,
            "verification_date": datetime.now().isoformat(),
            "confidence_score": 0.99
        }
    }
    
    result = verification_results.get(document_type, {
        "verified": False,
        "error": f"Unknown document type: {document_type}"
    })
    
    result["document_id"] = document_id
    result["document_type"] = document_type
    
    return json.dumps(result, indent=2)


async def check_eligibility(applicant_id: str, loan_type: str, loan_amount: float) -> str:
    """
    Mock eligibility assessment tool.
    
    In production, this would:
    - Query credit bureaus (Experian, Equifax, TransUnion)
    - Apply underwriting rules engine
    - Check against regulatory requirements
    
    Args:
        applicant_id: Applicant identifier
        loan_type: Type of loan (mortgage, personal, auto, business)
        loan_amount: Requested loan amount
        
    Returns:
        JSON string with eligibility assessment
    """
    # Mock applicant data - in production this comes from database/API
    mock_applicant = {
        "credit_score": 720,
        "annual_income": 195000,
        "monthly_debt_payments": 2500,
        "employment_length_months": 48,
        "existing_loans": 1,
        "bankruptcies": 0,
        "late_payments_12m": 0
    }
    
    # Calculate DTI (Debt-to-Income ratio)
    monthly_income = mock_applicant["annual_income"] / 12
    
    # Estimate monthly payment for new loan (simplified)
    estimated_rate = 0.065  # 6.5% base rate
    term_months = 360 if loan_type == "mortgage" else 60
    monthly_payment = (loan_amount * (estimated_rate/12)) / (1 - (1 + estimated_rate/12)**(-term_months))
    
    total_monthly_debt = mock_applicant["monthly_debt_payments"] + monthly_payment
    dti_ratio = (total_monthly_debt / monthly_income) * 100
    
    # Eligibility criteria
    criteria_results = {
        "credit_score_check": {
            "passed": mock_applicant["credit_score"] >= 620,
            "value": mock_applicant["credit_score"],
            "minimum_required": 620,
            "message": "Credit score meets minimum requirements" if mock_applicant["credit_score"] >= 620 else "Credit score below minimum"
        },
        "dti_check": {
            "passed": dti_ratio <= 43,
            "value": round(dti_ratio, 2),
            "maximum_allowed": 43,
            "message": f"DTI ratio is {round(dti_ratio, 2)}%" + (" - within acceptable range" if dti_ratio <= 43 else " - exceeds maximum")
        },
        "income_verification": {
            "passed": True,
            "annual_income": mock_applicant["annual_income"],
            "message": "Income verified through documentation"
        },
        "employment_stability": {
            "passed": mock_applicant["employment_length_months"] >= 24,
            "months_employed": mock_applicant["employment_length_months"],
            "minimum_required": 24,
            "message": "Stable employment history verified"
        },
        "payment_history": {
            "passed": mock_applicant["late_payments_12m"] == 0,
            "late_payments": mock_applicant["late_payments_12m"],
            "message": "Clean payment history in past 12 months"
        }
    }
    
    # Overall eligibility
    all_passed = all(check["passed"] for check in criteria_results.values())
    
    result = {
        "applicant_id": applicant_id,
        "loan_type": loan_type,
        "requested_amount": loan_amount,
        "eligible": all_passed,
        "eligibility_status": "APPROVED" if all_passed else "REQUIRES_REVIEW",
        "criteria_results": criteria_results,
        "estimated_monthly_payment": round(monthly_payment, 2),
        "assessment_date": datetime.now().isoformat(),
        "notes": [
            "Eligibility based on current credit profile and income documentation.",
            "Final approval subject to property appraisal and title verification." if loan_type == "mortgage" else "Final approval subject to additional verification.",
            "This is a preliminary assessment, not a commitment to lend."
        ]
    }
    
    # Add conditions if marginally eligible
    if all_passed and dti_ratio > 36:
        result["conditions"] = [
            "Higher DTI may require additional documentation",
            "Consider debt consolidation for better terms"
        ]
    
    return json.dumps(result, indent=2)


async def calculate_loan_terms(principal: float, term_months: int, credit_score: int) -> str:
    """
    Mock loan calculation tool.
    
    In production, this would:
    - Apply current market rates
    - Factor in risk-based pricing
    - Include all fees and costs for APR calculation
    
    Args:
        principal: Loan principal amount
        term_months: Loan term in months
        credit_score: Applicant credit score
        
    Returns:
        JSON string with loan terms (TILA-compliant disclosures)
    """
    # Risk-based interest rate determination
    if credit_score >= 760:
        base_rate = 5.75
        rate_tier = "Excellent"
    elif credit_score >= 700:
        base_rate = 6.25
        rate_tier = "Good"
    elif credit_score >= 660:
        base_rate = 7.00
        rate_tier = "Fair"
    elif credit_score >= 620:
        base_rate = 7.75
        rate_tier = "Below Average"
    else:
        base_rate = 9.50
        rate_tier = "Poor"
    
    interest_rate = base_rate / 100
    
    # Monthly payment calculation (standard amortization formula)
    monthly_rate = interest_rate / 12
    monthly_payment = principal * (monthly_rate * (1 + monthly_rate)**term_months) / ((1 + monthly_rate)**term_months - 1)
    
    # Total payment and interest
    total_payment = monthly_payment * term_months
    total_interest = total_payment - principal
    
    # APR calculation (simplified - includes estimated fees)
    origination_fee = principal * 0.01  # 1% origination fee
    apr = ((total_interest + origination_fee) / principal) / (term_months / 12) * 100
    
    # Generate amortization preview (first 3 and last 3 payments)
    amortization_preview = []
    remaining_balance = principal
    
    for month in range(1, min(4, term_months + 1)):
        interest_payment = remaining_balance * monthly_rate
        principal_payment = monthly_payment - interest_payment
        remaining_balance -= principal_payment
        amortization_preview.append({
            "payment_number": month,
            "payment_amount": round(monthly_payment, 2),
            "principal": round(principal_payment, 2),
            "interest": round(interest_payment, 2),
            "remaining_balance": round(remaining_balance, 2)
        })
    
    # TILA-compliant result structure
    result = {
        "loan_summary": {
            "principal_amount": principal,
            "term_months": term_months,
            "term_years": term_months / 12,
            "credit_score_used": credit_score,
            "rate_tier": rate_tier
        },
        "tila_disclosures": {
            "annual_percentage_rate_apr": round(apr, 3),
            "finance_charge": round(total_interest + origination_fee, 2),
            "amount_financed": principal,
            "total_of_payments": round(total_payment, 2),
            "note": "This APR and payment disclosure is provided in compliance with the Truth in Lending Act (TILA)."
        },
        "payment_details": {
            "monthly_payment": round(monthly_payment, 2),
            "interest_rate": round(interest_rate * 100, 3),
            "payment_frequency": "Monthly",
            "first_payment_due": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        },
        "fees": {
            "origination_fee": round(origination_fee, 2),
            "origination_fee_percent": 1.0,
            "note": "Additional fees may apply. See complete fee schedule."
        },
        "amortization_preview": amortization_preview,
        "calculation_date": datetime.now().isoformat(),
        "disclaimer": "This is an estimate based on information provided. Actual terms may vary based on final underwriting. Not a commitment to lend."
    }
    
    return json.dumps(result, indent=2)


async def get_applicant_profile(applicant_id: str) -> str:
    """
    Mock applicant profile retrieval tool.
    
    In production, this would:
    - Query CRM/database for applicant info
    - Pull loan history from servicing system
    - Aggregate data from multiple sources
    
    Args:
        applicant_id: Applicant identifier
        
    Returns:
        JSON string with applicant profile (PII is masked)
    """
    # Mock profile - NOTE: In production, PII would be handled securely
    # The guardrails module will mask any PII that leaks through
    
    profile = {
        "applicant_id": applicant_id,
        "profile_summary": {
            "name": "John D.",  # Last name abbreviated for privacy
            "application_date": (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d"),
            "application_status": "In Progress",
            "assigned_processor": "Agent-LoanProcessor-001"
        },
        "financial_summary": {
            "estimated_credit_score_range": "700-750",
            "annual_income_range": "$150,000-$200,000",
            "employment_type": "W-2 Employee",
            "industry": "Technology"
        },
        "loan_request": {
            "loan_type": "Conventional Mortgage",
            "requested_amount": 450000,
            "property_type": "Single Family Residence",
            "property_use": "Primary Residence",
            "down_payment_percent": 20
        },
        "document_status": {
            "pay_stubs": {"status": "Verified", "count": 2},
            "tax_returns": {"status": "Verified", "count": 2},
            "bank_statements": {"status": "Pending Review", "count": 3},
            "id_verification": {"status": "Verified", "count": 1},
            "property_documents": {"status": "Not Submitted", "count": 0}
        },
        "loan_history": {
            "previous_loans_with_lender": 0,
            "current_loans": [
                {
                    "type": "Auto Loan",
                    "remaining_balance_range": "$10,000-$15,000",
                    "payment_status": "Current"
                }
            ]
        },
        "notes": [
            "Initial documentation looks strong",
            "Pending bank statement verification",
            "No adverse findings in preliminary review"
        ],
        "next_steps": [
            "Complete bank statement verification",
            "Order property appraisal",
            "Submit to underwriting for final review"
        ],
        "retrieval_date": datetime.now().isoformat()
    }
    
    return json.dumps(profile, indent=2)
