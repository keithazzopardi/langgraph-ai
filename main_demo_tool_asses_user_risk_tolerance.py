from langchain_core.tools import tool
from typing import List, Dict

@tool
def assess_user_risk_tolerance(age: int, income: int) -> dict:
    """Returns structured risk profile data"""
    if age < 35 and income > 80000:
        profile = "aggressive"
        stock_allocation = 80
    elif age < 55:
        profile = "moderate" 
        stock_allocation = 60
    else:
        profile = "conservative"
        stock_allocation = 40
    
    return {
        "risk_profile": profile,
        "recommended_stock_allocation": stock_allocation,
        "recommended_bond_allocation": 100 - stock_allocation,
        "rationale": f"Based on age {age} and income level"
    }