import streamlit as st
import pandas as pd

# --- TAX FUNCTION ---
def calculate_family_final_tax_2025(
    prof_income=0,
    cpp_benefits=0,
    advanced_cwb=0,
    is_renter=False,
    is_family_unit=False
):
    total_income = prof_income + cpp_benefits

    pensionable = max(0, min(71300, prof_income) - 3500)
    cpp_payable = pensionable * 0.119

    cpp_deduction = cpp_payable * 0.584
    taxable_income = max(0, total_income - cpp_deduction)

    # Federal tax
    fed_tax_raw = min(taxable_income, 57375) * 0.145
    if taxable_income > 57375:
        fed_tax_raw += (taxable_income - 57375) * 0.205

    base_cpp_part = pensionable * 0.099
    fed_credits = (16129 + base_cpp_part) * 0.145
    net_fed_tax = max(0, fed_tax_raw - fed_credits)

    # BC tax
    bc_tax_raw = min(taxable_income, 49279) * 0.0506
    bc_credits = (12932 + base_cpp_part) * 0.0506
    net_bc_tax = max(0, bc_tax_raw - bc_credits)

    # Renter credit
    renter_credit = 0
    if is_renter:
        if taxable_income <= 64764:
            renter_credit = 400
        elif taxable_income < 84764:
            renter_credit = max(0, 400 - ((taxable_income - 64764) * 0.02))

    # CWB
    cwb_threshold = 30639 if is_family_unit else 26855
    cwb_max = 2813 if is_family_unit else 1633

    cwb_entitlement = 0
    if prof_income >= 3000:
        reduction = max(0, taxable_income - cwb_threshold) * 0.15
        cwb_entitlement = max(0, cwb_max - reduction)

    final_balance = (
        net_fed_tax
        + net_bc_tax
        + cpp_payable
        - cwb_entitlement
        - renter_credit
        + advanced_cwb
    )

    return {
        "taxable_income": round(taxable_income, 2),
        "cpp": round(cpp_payable, 2),
        "tax": round(net_fed_tax + net_bc_tax, 2),
        "cwb": round(cwb_entitlement, 2),
        "renter_credit": renter_credit,
        "final_balance": round(final_balance, 2),
    }


# --- MAX REFUND FUNCTION ---
def find_max_refund(cpp_benefits, advanced_cwb, is_renter, is_family_unit):
    best_income = 0
    best_refund = -999999
    results = []

    for income in range(0, 50001, 500):
        res = calculate_family_final_tax_2025(
            income,
            cpp_benefits,
            advanced_cwb,
            is_renter,
            is_family_unit
        )

        balance = res["final_balance"]
        refund = -balance if balance < 0 else 0

        results.append((income, refund))

        if refund > best_refund:
            best_refund = refund
            best_income = income

    return best_income, best_refund, results


# --- UI CONFIG ---
st.set_page_config(page_title="Tax Optimizer 2025", layout="centered")

st.title("💰 2025 Tax Optimizer (BC)")
st.caption("Live refund optimization for self-employed Canadians")

# --- SIDEBAR INPUTS ---
st.sidebar.header("⚙️ Your Situation")

cpp_benefits = st.sidebar.number_input("CPP benefits", min_value=0.0)
advanced_cwb = st.sidebar.number_input("Advanced CWB received", min_value=0.0)

is_renter = st.sidebar.checkbox("Renter (BC credit)")
is_family_unit = st.sidebar.checkbox("Family unit")

st.sidebar.divider()

# 🎚️ MAIN FEATURE: LIVE SLIDER
st.header("🎚️ Adjust Your Income")

prof_income = st.slider(
    "Self-employment income",
    min_value=0,
    max_value=50000,
    step=500,
    value=15000
)

# --- LIVE CALCULATION ---
result = calculate_family_final_tax_2025(
    prof_income,
    cpp_benefits,
    advanced_cwb,
    is_renter,
    is_family_unit
)

# --- MAIN RESULT ---
st.header("📊 Your Result")

if result["final_balance"] < 0:
    st.success(f"🎉 Refund: ${abs(result['final_balance'])}")
else:
    st.error(f"⚠️ You owe: ${result['final_balance']}")

# --- BREAKDOWN ---
st.subheader("Breakdown")

col1, col2 = st.columns(2)

col1.metric("Taxable Income", f"${result['taxable_income']}")
col1.metric("Income Tax", f"${result['tax']}")

col2.metric("CPP", f"${result['cpp']}")
col2.metric("CWB", f"${result['cwb']}")

# --- CREDIT SUMMARY ---
st.subheader("💵 Estimated Credits")

st.write(f"• Canada Workers Benefit: ${result['cwb']}")
st.write(f"• BC Renter Credit: ${result['renter_credit']}")

total_credits = result["cwb"] + result["renter_credit"]
st.success(f"Total Credits: ${total_credits}")

# --- MAX REFUND SECTION ---
st.header("🚀 Max Refund Optimization")

best_income, best_refund, data = find_max_refund(
    cpp_benefits,
    advanced_cwb,
    is_renter,
    is_family_unit
)

st.success(f"💰 Max refund possible: ${round(best_refund, 2)}")
st.info(f"📍 Best income level: ${best_income}")

# --- CHART ---
df = pd.DataFrame(data, columns=["Income", "Refund"])
st.line_chart(df.set_index("Income"))

# --- SMART INSIGHT ---
if prof_income > best_income:
    st.warning("⚠️ You are above the optimal income — your refund is decreasing.")
elif prof_income < best_income:
    st.info("💡 You could increase income and still improve your refund.")

st.caption("Estimate only. Not official CRA calculation.")