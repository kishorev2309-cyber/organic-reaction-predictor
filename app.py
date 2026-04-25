import streamlit as st
import pandas as pd
import datetime
import os
import time

RESULTS_FILE = "reaction_queries.csv"

COMPOUNDS = {
    "Ethanol": {"formula": "CH₃CH₂OH", "type": "Primary Alcohol", "chiral_centers": 0, "stereoisomerism": False},
    "Propanol": {"formula": "CH₃CH₂CH₂OH", "type": "Primary Alcohol", "chiral_centers": 0, "stereoisomerism": False},
    "2-Butanol": {"formula": "CH₃CH(OH)CH₂CH₃", "type": "Secondary Alcohol", "chiral_centers": 1, "stereoisomerism": True},
    "2-Bromopropane": {"formula": "CH₃CH(Br)CH₃", "type": "Secondary Alkyl Halide", "chiral_centers": 0, "stereoisomerism": False},
    "2-Bromobutane": {"formula": "CH₃CH(Br)CH₂CH₃", "type": "Secondary Alkyl Halide", "chiral_centers": 1, "stereoisomerism": True},
    "Butanol": {"formula": "CH₃CH₂CH₂CH₂OH", "type": "Primary Alcohol", "chiral_centers": 0, "stereoisomerism": False},
    "Ethene": {"formula": "CH₂=CH₂", "type": "Alkene", "chiral_centers": 0, "stereoisomerism": False},
    "Benzene": {"formula": "C₆H₆", "type": "Aromatic", "chiral_centers": 0, "stereoisomerism": False}
}

# ---------------- SAVE ----------------
def save_query(record):
    file_exists = os.path.isfile(RESULTS_FILE)
    with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
        import csv
        writer = csv.DictWriter(f, fieldnames=record.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(record)

# ---------------- ELIMINATION ----------------
def predict_elimination(name, data, base_strength, temp):
    t = data["type"]
    f = data["formula"]

    if "Aromatic" in t or "Alkene" in t:
        return "No Reaction", "None", "No reaction"

    if "Alcohol" in t:
        if "Strong" in base_strength:
            return "Invalid Conditions", "Requires Acid", "Use conc. H₂SO₄ + Heat"
        mech = "Acid-catalyzed dehydration"

    elif "Alkyl Halide" in t:
        if "Secondary" in t:
            mech = "E2" if "Strong" in base_strength else "E1"
        else:
            mech = "E2"

        if temp == "Cold":
            mech += " (Minor, substitution favored)"

    products = {
        "Ethanol": ("Ethene", f"{f} → CH₂=CH₂ + H₂O"),
        "Propanol": ("Propene", f"{f} → CH₃CH=CH₂ + H₂O"),
        "Butanol": ("1-Butene", f"{f} → CH₂=CHCH₂CH₃ + H₂O"),
        "2-Butanol": ("2-Butene (Major)", f"{f} → CH₃CH=CHCH₃ + H₂O"),
        "2-Bromopropane": ("Propene", f"{f} + Base → CH₃CH=CH₂ + HBr"),
        "2-Bromobutane": ("2-Butene (Major)", f"{f} + Base → CH₃CH=CHCH₃ + HBr"),
    }

    return (*products.get(name, ("Alkene", f"{f} → Alkene")), mech)

# ---------------- OXIDATION ----------------
def predict_oxidation(name, data, reagent):
    t = data["type"]
    f = data["formula"]

    if "Aromatic" in t:
        return "No Reaction", "None", "No reaction"

    if "Alkene" in t:
        if reagent == "Strong":
            return "Cleavage Products", "Oxidative Cleavage", f"{f} → cleavage (KMnO₄ hot)"
        else:
            return "Vicinal Diol", "Baeyer Oxidation", f"{f} → HO–CH₂–CH₂–OH"

    if "Alcohol" not in t:
        return "No Reaction", "None", "No reaction"

    if "Primary" in t:
        if reagent == "Weak":
            return "Aldehyde", "Mild Oxidation", f"{f} → R–CHO"
        else:
            return "Carboxylic Acid", "Strong Oxidation", f"{f} → R–COOH"

    if "Secondary" in t:
        return "Ketone", "Oxidation", f"{f} → R–CO–R"

# ---------------- SUBSTITUTION ----------------
def predict_substitution(name, data, nuc):
    t = data["type"]

    if "Alkyl Halide" not in t and "Alcohol" not in t:
        return "No Reaction", "None", "No reaction"

    if "Alcohol" in t:
        if "Primary" in t:
            mech = "SN2 (after protonation)"
        elif "Secondary" in t:
            mech = "SN1/SN2 (after protonation)"
        else:
            mech = "SN1 (after protonation)"
    else:
        if "Primary" in t:
            mech = "SN2"
        elif "Secondary" in t:
            mech = "SN2 (E2 competition)" if nuc == "Strong" else "SN1 (E1 competition)"
        else:
            mech = "SN1"

    if name == "Ethanol":
        return "Bromoethane", mech, "CH₃CH₂OH + HBr → CH₃CH₂Br + H₂O"

    if name == "2-Bromopropane":
        return "2-Propanol", mech, "CH₃CH(Br)CH₃ + OH⁻ → CH₃CH(OH)CH₃ + Br⁻"

    if name == "2-Bromobutane":
        return "2-Butanol", mech, "CH₃CH(Br)CH₂CH₃ + OH⁻ → CH₃CH(OH)CH₂CH₃ + Br⁻"

    if name == "2-Butanol":
        return "2-Bromobutane", mech, "CH₃CH(OH)CH₂CH₃ + HBr → CH₃CH(Br)CH₂CH₃ + H₂O"

    return "Substituted Product", mech, "General substitution"

# ---------------- UI ----------------
st.set_page_config(page_title="Reaction Predictor", page_icon="🧬")

page = st.sidebar.radio("Menu", ["🧪 Reaction Predictor", "🧬 Stereochemistry", "💾 Saved Queries"])

# ---------------- PAGE 1 ----------------
if page == "🧪 Reaction Predictor":
    st.title("🧬 Organic Reaction Predictor")

    compound = st.selectbox("Compound", list(COMPOUNDS.keys()))
    reaction = st.selectbox("Reaction", ["Elimination", "Oxidation", "Substitution"])

    if reaction == "Elimination":
        base = st.selectbox("Base", ["Strong", "Weak"])
        temp = st.radio("Temperature", ["Heat", "Cold"])
    elif reaction == "Oxidation":
        reagent = st.selectbox("Oxidant", ["Weak", "Strong"])
    else:
        nuc = st.selectbox("Nucleophile", ["Strong", "Weak"])

    if st.button("Predict"):
        time.sleep(0.3)
        data = COMPOUNDS[compound]

        if reaction == "Elimination":
            product, mech, eqn = predict_elimination(compound, data, base, temp)
        elif reaction == "Oxidation":
            product, mech, eqn = predict_oxidation(compound, data, reagent)
        else:
            product, mech, eqn = predict_substitution(compound, data, nuc)

        st.success("Prediction Complete")
        st.write("### Product:", product)
        st.write("### Mechanism:", mech)
        st.code(eqn)

        save_query({
            "time": str(datetime.datetime.now()),
            "compound": compound,
            "reaction": reaction,
            "product": product,
            "mechanism": mech
        })

# ---------------- PAGE 2 ----------------
elif page == "🧬 Stereochemistry":
    st.title("Stereochemistry Analyzer")

    compound = st.selectbox("Select Compound", list(COMPOUNDS.keys()))
    data = COMPOUNDS[compound]

    st.write("Formula:", data["formula"])
    st.write("Chiral Centers:", data["chiral_centers"])

    if data["stereoisomerism"]:
        st.success("Chiral Molecule")
    else:
        st.error("Achiral Molecule")

# ---------------- PAGE 3 ----------------
elif page == "💾 Saved Queries":
    st.title("Saved Queries")

    if os.path.exists(RESULTS_FILE):
        df = pd.read_csv(RESULTS_FILE)
        st.dataframe(df)

        if st.button("Clear Log"):
            os.remove(RESULTS_FILE)
            st.rerun()
    else:
        st.info("No saved data yet.")