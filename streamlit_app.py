# streamlit_app.py
import os
import json
from typing import Dict, Any
import streamlit as st

# Optional OpenAI integration
try:
    import openai
except ImportError:
    openai = None

# ------------------- Appliances dataset -------------------
APPLIANCES = {
    "Washing Machine": {
        "avgWatts": 500, "waterUsage": 50, "tips": [
            "Use cold water cycles - saves up to 90% of energy",
            "Run full loads only to maximize efficiency",
            "Clean lint filter regularly for optimal performance",
            "Use eco/quick wash modes for lightly soiled items"
        ],
        "ecoScore": 6, "bestTime": "Off-peak hours (10 PM - 6 AM)", "co2PerHour": 0.35
    },
    "Refrigerator": {
        "avgWatts": 150, "waterUsage": 0, "tips": [
            "Set temperature between 3-5°C for optimal efficiency",
            "Keep fridge 70-80% full for better temperature retention",
            "Clean coils every 6 months to improve efficiency by 25%",
            "Check door seals regularly to prevent cold air leaks"
        ],
        "ecoScore": 8, "bestTime": "Continuous operation required", "co2PerHour": 0.11
    },
    "Air Conditioner": {
        "avgWatts": 1500, "waterUsage": 0, "tips": [
            "Set temperature to 24°C - each degree lower increases energy use by 6%",
            "Use ceiling fans to circulate air and feel 4°C cooler",
            "Clean or replace filters monthly for 15% efficiency gain",
            "Close curtains during peak sun hours to reduce cooling load"
        ],
        "ecoScore": 4, "bestTime": "Off-peak hours when possible", "co2PerHour": 1.05
    },
    "Dishwasher": {
        "avgWatts": 1800, "waterUsage": 15, "tips": [
            "Run only with full loads to maximize water efficiency",
            "Use eco mode - saves up to 20% energy and 30% water",
            "Skip pre-rinsing - modern dishwashers clean effectively",
            "Air dry dishes instead of using heated drying"
        ],
        "ecoScore": 7, "bestTime": "Off-peak hours (10 PM - 6 AM)", "co2PerHour": 1.26
    },
    "Electric Oven": {
        "avgWatts": 2400, "waterUsage": 0, "tips": [
            "Use convection mode to reduce cooking time by 25%",
            "Cook multiple items together to maximize heat usage",
            "Keep door closed - each opening loses 25°C",
            "Turn off 5-10 minutes early and use residual heat"
        ],
        "ecoScore": 5, "bestTime": "Off-peak hours (10 PM - 6 AM)", "co2PerHour": 1.68
    },
    "Microwave": {
        "avgWatts": 1200, "waterUsage": 0, "tips": [
            "Use for small portions - 80% more efficient than ovens",
            "Cover food to reduce cooking time by 20%",
            "Use appropriate power settings for different foods",
            "Keep interior clean for optimal heat distribution"
        ],
        "ecoScore": 9, "bestTime": "Any time - very efficient", "co2PerHour": 0.84
    },
    "Water Heater": {
        "avgWatts": 4000, "waterUsage": 0, "tips": [
            "Set temperature to 50-60°C to prevent scaling and save energy",
            "Insulate tank and pipes to reduce heat loss by 45%",
            "Take shorter showers - save 12 liters per minute",
            "Install low-flow showerheads to reduce water heating needs"
        ],
        "ecoScore": 5, "bestTime": "Heat during off-peak hours", "co2PerHour": 2.8
    },
    "Television": {
        "avgWatts": 100, "waterUsage": 0, "tips": [
            "Enable power-saving mode to reduce consumption by 30%",
            "Adjust brightness - lower settings save significant energy",
            "Turn off completely instead of standby mode",
            "Unplug when not in use for extended periods"
        ],
        "ecoScore": 8, "bestTime": "Any time - low consumption", "co2PerHour": 0.07
    }
}

# ------------------- Helper functions -------------------
COST_PER_KWH = 6.0  # ₹6 per kWh

def hours_per_day(hours_input: float, frequency: str) -> float:
    if frequency == "daily": return hours_input
    if frequency == "weekly": return hours_input / 7
    if frequency == "monthly": return hours_input / 30
    return hours_input

def calculate_impact(appliance_key: str, hours: float, frequency: str) -> Dict[str, Any]:
    a = APPLIANCES[appliance_key]
    hpd = hours_per_day(hours, frequency)
    daily_kwh = (a["avgWatts"] * hpd) / 1000
    monthly_kwh = daily_kwh * 30
    yearly_kwh = daily_kwh * 365
    monthly_cost = monthly_kwh * COST_PER_KWH
    yearly_cost = yearly_kwh * COST_PER_KWH
    co2_monthly = a["co2PerHour"] * hpd * 30
    co2_yearly = co2_monthly * 12
    water_monthly = a["waterUsage"] * hpd * 30
    potential_savings_kwh = yearly_kwh * 0.25
    savings_cost = potential_savings_kwh * COST_PER_KWH
    co2_reduction = co2_yearly * 0.25
    return {
        "dailyKwh": round(daily_kwh, 2), "monthlyKwh": round(monthly_kwh, 2), "yearlyKwh": round(yearly_kwh, 0),
        "monthlyCost": round(monthly_cost, 0), "yearlyCost": round(yearly_cost, 0),
        "co2Monthly": round(co2_monthly, 1), "co2Yearly": round(co2_yearly, 1), "waterMonthly": round(water_monthly, 0),
        "potentialSavings": round(potential_savings_kwh, 0), "savingsCost": round(savings_cost, 0),
        "co2Reduction": round(co2_reduction, 1), "tips": a["tips"], "ecoScore": a["ecoScore"],
        "bestTime": a["bestTime"], "hpd": round(hpd, 2)
    }

# Fallback for AI tips
def fallback_text(appliance_key: str, metrics: Dict[str, Any]) -> str:
    a = APPLIANCES[appliance_key]
    tips = a["tips"][:4]
    est_savings = metrics["yearlyKwh"] * 0.25 * COST_PER_KWH
    explain = f"Saving {round(metrics['monthlyKwh']*0.25,1)} kWh/mo ~ ₹{round(est_savings/12,0)}/mo by reducing runtime."
    out = "FALLBACK (no AI available)\n\nTips:\n"
    for i, t in enumerate(tips, 1):
        out += f"{i}. {t}\n"
    out += f"\nEstimated reduction: ~25%, ~₹{round(est_savings,0)} / year\n"
    out += f"Quick explain: {explain}\nConfidence: 70/100\n"
    return out

def call_llm(appliance_key: str, hours: float, frequency: str, metrics: Dict[str, Any]) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if openai and api_key:
        prompt = f"Appliance: {appliance_key}, metrics: {metrics}"
        try:
            resp = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": "You are a helpful energy assistant."},
                          {"role": "user", "content": prompt}],
                max_tokens=350, temperature=0.2
            )
            return resp["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"(AI call failed: {e})\n\n" + fallback_text(appliance_key, metrics)
    else:
        return fallback_text(appliance_key, metrics)

# ------------------- Streamlit UI -------------------
st.set_page_config(page_title="Generative Eco Appliance Advisor", layout="centered")
st.title("🌿 Generative Eco-Friendly Appliance Advisor")

# Default selections
default_appliance = list(APPLIANCES.keys())[0]

with st.form("input_form"):
    appliance = st.selectbox("Select appliance", list(APPLIANCES.keys()), index=0)
    hours = st.number_input("Usage duration (hours)", min_value=0.0, step=0.5, value=1.0)
    frequency = st.selectbox("Frequency", ["daily", "weekly", "monthly"], index=0)
    submitted = st.form_submit_button("Analyze Impact")

if submitted:
    metrics = calculate_impact(appliance, hours, frequency)
    st.metric(label="Eco Score", value=f"{metrics['ecoScore']}/10")

    st.markdown("### Energy & Cost")
    c1, c2, c3 = st.columns(3)
    c1.metric("Monthly energy", f"{metrics['monthlyKwh']} kWh")
    c2.metric("Monthly cost", f"₹{metrics['monthlyCost']}")
    c3.metric("Yearly cost", f"₹{metrics['yearlyCost']}")

    st.markdown("### Emissions & Water")
    e1, e2 = st.columns(2)
    e1.metric("CO₂ / month", f"{metrics['co2Monthly']} kg")
    e2.metric("Water / month", f"{metrics['waterMonthly']} L")

    st.markdown("### Potential annual savings (est.)")
    s1, s2, s3 = st.columns(3)
    s1.metric("Energy saved", f"{metrics['potentialSavings']} kWh")
    s2.metric("Cost saved", f"₹{metrics['savingsCost']}")
    s3.metric("CO₂ reduced", f"{metrics['co2Reduction']} kg")

    st.markdown("### Best time to use")
    st.info(f"{metrics['bestTime']}")

    with st.spinner("Generating AI-powered tips..."):
        ai_text = call_llm(appliance, hours, frequency, metrics)
        st.markdown("## AI-Powered Recommendations")
        st.write(ai_text)

    st.markdown("### Quick actionable list")
    for idx, tip in enumerate(metrics["tips"], 1):
        st.write(f"{idx}. {tip}")

    if st.button("Download full report (JSON)"):
        st.download_button(
            "Download JSON",
            data=json.dumps({"appliance": appliance, "metrics": metrics, "ai": ai_text}, indent=2),
            file_name=f"{appliance}_eco_report.json"
        )
