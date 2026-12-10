import pandas as pd
import streamlit as st
import math
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(layout="wide")
st.subheader("Finance")

column1, column2, column3 = st.columns([2,6,3])

with column1:
    grunderwerb = st.number_input('Grunderwerbssteuer [%]', value=6.5)
    notar = st.number_input('Notarkosten [%]', value=1.5)
    grundbuch = st.number_input('Grundbucheintrag [%]', value=0.5)
    provision = st.number_input('Maklerprovision [%]', value=3.57)
    price = st.number_input('Real Estate Price', value=500000)
    eigen = st.number_input('Eigenkapital [%]', value=10.0)

    zinsen = st.number_input('Zinssatz [%/year]', value=3.90)
    tilgung = st.number_input('Tilgungssatz [%/year]', value=2.0)
    years = st.number_input('Years', value=10, key=int)

    st.subheader("Tax")
    gebaude_wert_anteil = st.number_input('Gebäudewertanteil [%]', value=85)

    st.subheader("Rent Income Parameters")
    price_per_m2 = st.number_input('Price [€/m2]', value=14.0)
    area = st.number_input('Area [m2]', value=150.0)
    rent_income_ = st.number_input('Monthly Rent Income', value=price_per_m2*area)

# Total cost including additional fees
total_cost = price * (1 + (grunderwerb + notar + grundbuch + provision) / 100)
loan_amount = total_cost * (1 - eigen / 100)
#loan_amount = 152000
annual_interest = loan_amount * zinsen / 100
annuitat =  loan_amount * (zinsen + tilgung) / 100 / 12

# Amortization schedule over 10 years
remaining_debt = loan_amount
amortization_schedule = []

for month in range(1, (years)*12 ):

    if remaining_debt >= annuitat:
        interest_payment = remaining_debt * zinsen / 100 /12
        principal_payment = annuitat - interest_payment
        total_payment = interest_payment + principal_payment
        remaining_debt -= principal_payment
    else:
        interest_payment = remaining_debt * zinsen / 100 / 12
        principal_payment = remaining_debt - interest_payment
        total_payment = interest_payment + principal_payment
        remaining_debt = 0

        
    amortization_schedule.append({
        "Month": month,
        "Interest": round(interest_payment, 2),
        "Payback": round(principal_payment, 2),
        "Total Payment": round(total_payment, 2),
        "Remaining Debt": round(remaining_debt, 2),
        "Monthly" : round(total_payment, 2)
    })

df_amortization = pd.DataFrame(amortization_schedule)

# Amortization years
try:
    amortization_in_total = math.log(annuitat / (annuitat - loan_amount * zinsen / 100 / 12)) / math.log(1 + zinsen / 100 / 12)
except ZeroDivisionError:
    amortization_in_total = float('inf')  # or any other value that makes sense in your context

with column2:

    column11, column22, column33 = st.columns(3)
    column44, column55, column66 = st.columns(3)
    column77, column88, column99 = st.columns(3)

    column111, column222, column333 = st.columns(3)
    column444, column555, column666 = st.columns(3)

    with column11:
        tile = column11.container(height="content", border=True)
        tile.metric(label="Eigenkapital", value=f"💰{total_cost*eigen/100:,.0f} €")
    with column22:
        tile = column22.container(height="content", border=True)
        tile.metric(label="Money Borrowed", value=f"💸{price*(1 + (grunderwerb+notar+grundbuch+provision)/100)*(1 - eigen/100):,.0f} €")
        #tile.metric(label="Money Borrowed", value=f"💸{152000:,.0f} €")
    with column33:
        tile = column33.container(height="content", border=True)
        tile.metric(label="Remaining Debt", value=f"📉{df_amortization.loc[month-1, 'Remaining Debt'].round():,.0f} €")
    with column44:
        tile = column44.container(height="content", border=True)
        tile.metric(label="Total Interest Payment", value=f"💵{df_amortization['Interest'].sum().round():,.0f} €")
    with column55:
        tile = column55.container(height="content", border=True)
        tile.metric(label="Total Payback", value=f"🔄{df_amortization['Payback'].sum().round():,.0f} €")
    with column66:
        tile = column66.container(height="content", border=True)
        tile.metric(label="Monthly Payment", value=f"🗓️{(df_amortization.loc[1,'Total Payment']).round():,.0f} €")
    with column77:
        tile = column77.container(height="content", border=True)
        tile.metric(label="Deductible interest payment p.a.", value=f"🧾{(df_amortization['Interest'].iloc[:12].sum()):,.0f} €")
    with column88:
        tile = column88.container(height="content", border=True)
        tile.metric(label="Building Amortization p.a.", value=f"🏛️{(gebaude_wert_anteil*price/ 100 * 0.025):,.0f} €")
    with column99:
        tile = column99.container(height="content", border=True)
        tile.metric(label="Renovation costs (in first three years at most 15%)", value=f"🛠️{(gebaude_wert_anteil*price/ 100 * 0.15):,.0f} €")
    with column111:
        tile = column111.container(height="content", border=True)
        tile.metric(label="Cashflow", value=f"💶{(area * price_per_m2 - df_amortization.loc[1,'Total Payment']):,.0f} €")
    with column222:
        tile = column222.container(height="content", border=True)
        #tile.metric(label="Eigenkapital Yield", value=f"📈{(df_amortization.loc[1,'Total Payment'] / (price * eigen / 100) *100):,.1f} %")
        tile.metric(label="Return of Investment", value=f"📈{(total_cost / rent_income_ / 12):,.1f} years")
    with column333:
        tile = column333.container(height="content", border=True)
        tile.metric(label="Amortization Period", value=f"📅{amortization_in_total / 12:,.1f} years")
    with column444:
        tile = column444.container(height="content", border=True)
        tile.metric(label="Total Cost", value=f"📉{total_cost:,.0f} €")
    with column555:
        tile = column555.container(height="content", border=True)
        tile.metric(label="Nebenkosten perc", value=f"📈{((grunderwerb + notar + grundbuch + provision))} %")
    with column666:
        tile = column666.container(height="content", border=True)
        tile.metric(label="Makler Cost", value=f"📈{price*provision/100:,.0f} €")

    st.dataframe(df_amortization , column_config={
    "Interest" : st.column_config.NumberColumn('Interest',format="%.0f €"),
    "Payback" : st.column_config.NumberColumn('Payback',format="%.0f €"),
    "Total Payment" : st.column_config.NumberColumn('Total Payment',format="%.0f €"),
    "Remaining Debt" : st.column_config.NumberColumn('Remaining Debt',format="%.0f €"),
    "Monthly" : st.column_config.NumberColumn('Monhtly',format="%.0f €")
    },
    hide_index=True,width="stretch", height=500)

fig3 = go.Figure()
fig3.add_trace(go.Bar(
    x=df_amortization['Month'],
    y=df_amortization['Interest'],
    name='Interest'#,
    #marker_color='indianred'
))

# Add Payback bars
fig3.add_trace(go.Bar(
    x=df_amortization['Month'],
    y=df_amortization['Payback'],
    name='Debt Payment'#,
    #marker_color='lightsalmon'
))

# Update layout for better appearance
fig3.update_layout(
    xaxis_title='Month',yaxis_title='Amount (€)',barmode='stack',
    legend=dict(orientation = "h",
    yanchor="bottom", y=-0.3,
    xanchor="left", x=0.01)
)

with column3:
    column3.plotly_chart(fig3, width="stretch")

'''
#-------
st.caption("German property valuation – simplified Sachwertverfahren")

NHK_HAUS = 865
NHK_GARAGE = 365
BAUPREISINDEX = 1.896
GESAMTLEBEN = 80

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Property parameters")
    c1, c2, c3 = st.columns(3)
    
    with c1:
        bodenwert_m2 = st.number_input("Bodenwert (€/m²)", min_value=0.0, value=660.0, step=10.0)
        grundstueck = st.number_input("Grundstücksfläche (m²)", min_value=0.0, value=488.0, step=10.0)
    
    with c2:
        herstellungsjahr = st.number_input(
            "Herstellungsjahr", min_value=1800,
            max_value=pd.Timestamp.now().year,
            value=1981, step=1
        )
        wohnflaeche = st.number_input("Wohnfläche Haus (m²)", min_value=0.0, value=136.0, step=5.0)
    
    with c3:
        garage_flaeche = st.number_input("Garage (m²)", min_value=0.0, value=22.0, step=5.0)
        ask_price = st.number_input(
            "Angebotspreis / Kaufpreis (€)",
            min_value=0.0,
            value=400000.0,
            step=5000.0,
            format="%.0f"
        )

with col2:
    st.subheader("2. Valuation assumptions")
    c1, c2, c3 = st.columns(3)
    with c1:
        nhk_haus = st.number_input("NHK Haus (€/m² BGF)", value=865.0, step=10.0)
    
    with c2:
        nhk_garage = st.number_input("NHK Garage (€/m²)", value=365.0, step=10.0)
    
    with c3:
        baupreisindex = st.number_input("Baupreisindex", value=1.896, step=0.001, format="%.3f")

# -----------------------------
# Calculations
# -----------------------------
age = pd.Timestamp.now().year - int(herstellungsjahr)
alterswertminderung = min(age / GESAMTLEBEN, 1.0)

bodenwert = bodenwert_m2 * grundstueck

hk_haus = nhk_haus * wohnflaeche
aktuelle_hk_haus = hk_haus * baupreisindex
sachwert_haus = aktuelle_hk_haus * (1 - alterswertminderung)

hk_garage = nhk_garage * garage_flaeche
aktuelle_hk_garage = hk_garage * baupreisindex
sachwert_garage = aktuelle_hk_garage * (1 - alterswertminderung)

soll_sachwert = bodenwert + sachwert_haus + sachwert_garage

preis_pro_m2 = soll_sachwert / wohnflaeche if wohnflaeche > 0 else 0

differenz = ask_price - soll_sachwert
differenz_pct = (differenz / soll_sachwert * 100) if soll_sachwert > 0 else 0
# Results
# -----------------------------
st.subheader("3. Valuation results")

c1, c2, c3, c4, c5, c6, c7 = st.columns(7)

c1.metric("Grundstückswert", f"€{bodenwert:,.0f}")
c2.metric("Gebäudesachwert", f"€{sachwert_haus + sachwert_garage:,.0f}")
c3.metric("Soll-Sachwert", f"€{soll_sachwert:,.0f}")
c4.metric("Soll Preis pro m^2", f"{preis_pro_m2:,.0f} €/m2")
c5.metric("Ask Preis", f"€{ask_price:,.0f}")
c6.metric("Ask Preis pro m^2", f"{(ask_price/wohnflaeche):,.0f} €/m2")
c7.metric(
    "Difference",
    f"€{differenz:,.0f}",
    delta=f"{differenz_pct:+.1f}%",
    delta_color="inverse"
)

st.markdown("### Detailed breakdown")

st.dataframe(
    [
        {"Position": "Bodenwert", "Berechnung": f"{bodenwert_m2:,.0f} × {grundstueck:,.0f}", "Wert (€)": round(bodenwert)},
        {"Position": "Haus – Herstellungskosten", "Berechnung": f"{nhk_haus:,.0f} × {wohnflaeche:,.0f} × {baupreisindex:.3f}", "Wert (€)": round(aktuelle_hk_haus)},
        {"Position": "Haus – nach Alterswertminderung", "Berechnung": f"{alterswertminderung:.2%} depreciation", "Wert (€)": round(sachwert_haus)},
        {"Position": "Garage – Herstellungskosten", "Berechnung": f"{nhk_garage:,.0f} × {garage_flaeche:,.0f} × {baupreisindex:.3f}", "Wert (€)": round(aktuelle_hk_garage)},
        {"Position": "Garage – nach Alterswertminderung", "Berechnung": f"{alterswertminderung:.2%} depreciation", "Wert (€)": round(sachwert_garage)},
    ],
    use_container_width=True,
    hide_index=True
)

st.caption(
    f"Gebäudealter: {age} Jahre | "
    f"Alterswertminderung: {alterswertminderung:.2%} | "
    f"Restnutzungsdauer: {max(0, GESAMTLEBEN-age)} Jahre"
)

st.divider()
'''
#-------

import streamlit as st
import pandas as pd

# =========================================================
# CONFIGURATION
# =========================================================

st.caption("German property valuation – ImmoWertV simplified dashboard")

GESAMTLEBEN = 80

# =========================================================
# 1. SHARED PROPERTY PARAMETERS
# =========================================================

st.header("Property information")

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Property parameters")

    c1, c2, c3 = st.columns(3)

    with c1:
        bodenwert_m2 = st.number_input(
            "Bodenwert (€/m²)", min_value=0.0,
            value=660.0, step=10.0
        )
        grundstueck = st.number_input(
            "Grundstücksfläche (m²)", min_value=0.0,
            value=488.0, step=10.0
        )

    with c2:
        herstellungsjahr = st.number_input(
            "Herstellungsjahr", min_value=1800,
            max_value=pd.Timestamp.now().year,
            value=1981, step=1
        )
        wohnflaeche = st.number_input(
            "Wohnfläche Haus (m²)", min_value=0.0,
            value=136.0, step=5.0
        )

    with c3:
        garage_flaeche = st.number_input(
            "Garage (m²)", min_value=0.0,
            value=22.0, step=5.0
        )
        ask_price = st.number_input(
            "Angebotspreis / Kaufpreis (€)",
            min_value=0.0, value=400000.0,
            step=5000.0, format="%.0f"
        )

with col2:
    st.subheader("2. Building assumptions")

    c1, c2, c3 = st.columns(3)

    with c1:
        nhk_haus = st.number_input(
            "NHK Haus (€/m²)", value=865.0, step=10.0
        )

    with c2:
        nhk_garage = st.number_input(
            "NHK Garage (€/m²)", value=365.0, step=10.0
        )

    with c3:
        baupreisindex = st.number_input(
            "Baupreisindex", value=1.896,
            step=0.001, format="%.3f"
        )

# =========================================================
# 2. SHARED CALCULATIONS
# =========================================================

age = pd.Timestamp.now().year - int(herstellungsjahr)

alterswertminderung = min(age / GESAMTLEBEN, 1.0)

restnutzungsdauer_default = max(1, GESAMTLEBEN - age)

bodenwert = bodenwert_m2 * grundstueck

# =========================================================
# 3. VALUATION TABS
# =========================================================

tab1, tab2, tab3 = st.tabs([
    "Sachwertverfahren",
    "Ertragswertverfahren",
    "Vergleichswertverfahren"
])

# =========================================================
# TAB 1 – SACHWERTVERFAHREN
# =========================================================

with tab1:

    st.caption("German property valuation – simplified Sachwertverfahren")

    st.subheader("Valuation assumptions")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Gebäudealter", f"{age} Jahre")

    with c2:
        st.metric("Alterswertminderung", f"{alterswertminderung:.2%}")

    with c3:
        st.metric("Restnutzungsdauer", f"{max(0, GESAMTLEBEN-age)} Jahre")

    # Building calculations

    hk_haus = nhk_haus * wohnflaeche
    aktuelle_hk_haus = hk_haus * baupreisindex
    sachwert_haus = aktuelle_hk_haus * (1 - alterswertminderung)

    hk_garage = nhk_garage * garage_flaeche
    aktuelle_hk_garage = hk_garage * baupreisindex
    sachwert_garage = aktuelle_hk_garage * (1 - alterswertminderung)

    soll_sachwert = bodenwert + sachwert_haus + sachwert_garage

    preis_pro_m2 = (
        soll_sachwert / wohnflaeche if wohnflaeche > 0 else 0
    )

    differenz = ask_price - soll_sachwert
    differenz_pct = (
        differenz / soll_sachwert * 100 if soll_sachwert > 0 else 0
    )

    # Results

    st.subheader("Valuation results")

    c1, c2, c3, c4, c5, c6, c7 = st.columns(7)

    c1.metric("Grundstückswert", f"€{bodenwert:,.0f}")
    c2.metric("Gebäudesachwert", f"€{sachwert_haus+sachwert_garage:,.0f}")
    c3.metric("Soll-Sachwert", f"€{soll_sachwert:,.0f}")
    c4.metric("Soll €/m²", f"{preis_pro_m2:,.0f}")
    c5.metric("Ask Preis", f"€{ask_price:,.0f}")
    c6.metric(
        "Ask €/m²",
        f"€{ask_price/wohnflaeche:,.0f}" if wohnflaeche > 0 else "N/A"
    )
    c7.metric(
        "Difference",
        f"€{differenz:,.0f}",
        delta=f"{differenz_pct:+.1f}%",
        delta_color="inverse"
    )

    st.markdown("### Detailed breakdown")

    st.dataframe(
        [
            {
                "Position": "Bodenwert",
                "Berechnung": f"{bodenwert_m2:,.0f} × {grundstueck:,.0f}",
                "Wert (€)": round(bodenwert)
            },
            {
                "Position": "Haus – Herstellungskosten",
                "Berechnung": f"{nhk_haus:,.0f} × {wohnflaeche:,.0f} × {baupreisindex:.3f}",
                "Wert (€)": round(aktuelle_hk_haus)
            },
            {
                "Position": "Haus – nach Alterswertminderung",
                "Berechnung": f"{alterswertminderung:.2%} depreciation",
                "Wert (€)": round(sachwert_haus)
            },
            {
                "Position": "Garage – Herstellungskosten",
                "Berechnung": f"{nhk_garage:,.0f} × {garage_flaeche:,.0f} × {baupreisindex:.3f}",
                "Wert (€)": round(aktuelle_hk_garage)
            },
            {
                "Position": "Garage – nach Alterswertminderung",
                "Berechnung": f"{alterswertminderung:.2%} depreciation",
                "Wert (€)": round(sachwert_garage)
            },
            {
                "Position": "Gesamt-Sachwert",
                "Berechnung": "Bodenwert + Gebäude + Garage",
                "Wert (€)": round(soll_sachwert)
            }
        ],
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# TAB 2 – ERTRAGSWERTVERFAHREN
# =========================================================

with tab2:

    st.caption("German property valuation – simplified Ertragswertverfahren")

    st.subheader("Valuation assumptions")

    c1, c2 = st.columns(2)

    with c1:
        monatliche_miete = st.number_input(
            "Monthly net cold rent (€)",
            min_value=0.0, value=1200.0, step=50.0,
            key="ew_miete"
        )

        bewirtschaftungskosten = st.number_input(
            "Annual Bewirtschaftungskosten (€)",
            min_value=0.0, value=2000.0, step=100.0,
            key="ew_kosten"
        )

    with c2:
        liegenschaftszins = st.number_input(
            "Liegenschaftszinssatz (%)",
            min_value=0.1, value=3.5, step=0.1,
            key="ew_zins"
        )

        restnutzungsdauer = st.number_input(
            "Restnutzungsdauer (years)",
            min_value=1, value=int(restnutzungsdauer_default),
            step=1, key="ew_rnd"
        )

    # Calculations

    jahresmiete = monatliche_miete * 12

    reinertrag = jahresmiete - bewirtschaftungskosten

    liegenschaftszins_decimal = liegenschaftszins / 100

    bodenwertverzinsung = bodenwert * liegenschaftszins_decimal

    gebaeudereinertrag = reinertrag - bodenwertverzinsung

    barwertfaktor = (
        (1 - (1 + liegenschaftszins_decimal) ** -restnutzungsdauer)
        / liegenschaftszins_decimal
    )

    gebaeudeertragswert = gebaeudereinertrag * barwertfaktor

    ertragswert = bodenwert + gebaeudeertragswert

    ertragswert_m2 = (
        ertragswert / wohnflaeche if wohnflaeche > 0 else 0
    )

    ertragswert_diff = ask_price - ertragswert

    ertragswert_diff_pct = (
        ertragswert_diff / ertragswert * 100
        if ertragswert > 0 else 0
    )

    # Results

    st.subheader("Valuation results")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Bodenwert", f"€{bodenwert:,.0f}")
    c2.metric("Jahresmiete", f"€{jahresmiete:,.0f}")
    c3.metric("Gebäudeertragswert", f"€{gebaeudeertragswert:,.0f}")
    c4.metric("Soll-Ertragswert", f"€{ertragswert:,.0f}")
    c5.metric(
        "Difference",
        f"€{ertragswert_diff:,.0f}",
        delta=f"{ertragswert_diff_pct:+.1f}%",
        delta_color="inverse"
    )

    st.metric("Ertragswert pro m²", f"€{ertragswert_m2:,.0f}")

    st.markdown("### Detailed breakdown")

    st.dataframe(
        [
            {"Position": "Annual rental income", "Wert (€)": round(jahresmiete)},
            {"Position": "Bewirtschaftungskosten", "Wert (€)": round(-bewirtschaftungskosten)},
            {"Position": "Reinertrag", "Wert (€)": round(reinertrag)},
            {"Position": "Bodenwertverzinsung", "Wert (€)": round(-bodenwertverzinsung)},
            {"Position": "Gebäudereinertrag", "Wert (€)": round(gebaeudereinertrag)},
            {"Position": "Barwertfaktor", "Wert (€)": round(barwertfaktor, 3)},
            {"Position": "Gebäudeertragswert", "Wert (€)": round(gebaeudeertragswert)},
            {"Position": "Bodenwert", "Wert (€)": round(bodenwert)},
            {"Position": "Soll-Ertragswert", "Wert (€)": round(ertragswert)}
        ],
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# TAB 3 – VERGLEICHSWERTVERFAHREN
# =========================================================

with tab3:

    st.caption("German property valuation – simplified Vergleichswertverfahren")

    st.subheader("Comparable properties")

    st.info(
        "Enter actual transaction prices per m² of comparable properties. "
        "Adjustments account for differences relative to the property being valued."
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        vergleich_1 = st.number_input(
            "Comparable 1 (€/m²)",
            min_value=0.0, value=3500.0, step=50.0,
            key="vw_1"
        )

        anpassung_1 = st.number_input(
            "Adjustment 1 (%)",
            value=0.0, step=1.0, key="vwa_1"
        )

    with c2:
        vergleich_2 = st.number_input(
            "Comparable 2 (€/m²)",
            min_value=0.0, value=3700.0, step=50.0,
            key="vw_2"
        )

        anpassung_2 = st.number_input(
            "Adjustment 2 (%)",
            value=0.0, step=1.0, key="vwa_2"
        )

    with c3:
        vergleich_3 = st.number_input(
            "Comparable 3 (€/m²)",
            min_value=0.0, value=3400.0, step=50.0,
            key="vw_3"
        )

        anpassung_3 = st.number_input(
            "Adjustment 3 (%)",
            value=0.0, step=1.0, key="vwa_3"
        )

    # Calculations

    vergleichswerte = [
        vergleich_1 * (1 + anpassung_1 / 100) if vergleich_1 > 0 else 0,
        vergleich_2 * (1 + anpassung_2 / 100) if vergleich_2 > 0 else 0,
        vergleich_3 * (1 + anpassung_3 / 100) if vergleich_3 > 0 else 0
    ]

    gueltige_werte = [x for x in vergleichswerte if x > 0]

    durchschnitt_vergleich = (
        sum(gueltige_werte) / len(gueltige_werte)
        if gueltige_werte else 0
    )

    vergleichswert = durchschnitt_vergleich * wohnflaeche

    vergleich_diff = ask_price - vergleichswert

    vergleich_diff_pct = (
        vergleich_diff / vergleichswert * 100
        if vergleichswert > 0 else 0
    )

    # Results

    st.subheader("Valuation results")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Average €/m²", f"€{durchschnitt_vergleich:,.0f}")
    c2.metric("Wohnfläche", f"{wohnflaeche:,.0f} m²")
    c3.metric("Soll-Vergleichswert", f"€{vergleichswert:,.0f}")
    c4.metric(
        "Difference",
        f"€{vergleich_diff:,.0f}",
        delta=f"{vergleich_diff_pct:+.1f}%",
        delta_color="inverse"
    )

    st.markdown("### Detailed breakdown")

    st.dataframe(
        [
            {
                "Property": f"Comparable {i+1}",
                "Original €/m²": values,
                "Adjustment (%)": adjustments,
                "Adjusted €/m²": round(adjusted)
            }
            for i, (values, adjustments, adjusted) in enumerate(
                zip(
                    [vergleich_1, vergleich_2, vergleich_3],
                    [anpassung_1, anpassung_2, anpassung_3],
                    vergleichswerte
                )
            )
            if values > 0
        ] + [
            {
                "Property": "Average",
                "Original €/m²": None,
                "Adjustment (%)": None,
                "Adjusted €/m²": round(durchschnitt_vergleich)
            },
            {
                "Property": "Total property value",
                "Original €/m²": None,
                "Adjustment (%)": None,
                "Adjusted €/m²": round(vergleichswert)
            }
        ],
        use_container_width=True,
        hide_index=True
    )

# =========================================================
# END
# =========================================================

st.divider()

st.caption(
    "All three methods are simplified analytical estimates, "
    "not complete ImmoWertV-compliant Verkehrswertermittlungen."
)


#-------

st.subheader("Income statement with bank loan")

rent_income = round(65 * price_per_m2 * 12)
interest_cost = df_amortization['Interest'].iloc[:12].sum()
amortization_cost = (gebaude_wert_anteil*price/ 100 * 0.025)
laufende_kosten = 1000
tax = ( rent_income - interest_cost - amortization_cost) * (0.42)
earnings_after_tax2 = (rent_income - interest_cost - amortization_cost) * (1-0.42)

figX = go.Figure(go.Waterfall(
    name="20", orientation="v",
    measure=["relative", "relative", "relative", "relative", "total", "relative", "total", "relative", "total" , "relative", "total"],
    x=[ "Rent income",  "Interest payment",  "Amortisation", "Laufende Kosten", "Taxable Income", \
       "Income Tax", "Profit after tax", "Without Amortisation", "Income", "7%/pa Return of S&P 500 investment", "Final Income"],
    textposition="outside",
    text=[f"+{rent_income:.0f}", f"-{interest_cost:.0f}", f"-{amortization_cost:.0f}",  f"-{laufende_kosten:.0f}", \
          f"{(rent_income-interest_cost-amortization_cost-laufende_kosten):.0f}",f"-{tax:.0f}", f"{earnings_after_tax2:.0f}", \
          f"+{amortization_cost:.0f}", f"{(earnings_after_tax2+amortization_cost):.0f} €", f"{(total_cost - total_cost*eigen/100) *0.07:.0f} €"],
    y=[rent_income, interest_cost*-1, amortization_cost*-1, laufende_kosten*-1, 0 , tax*-1 , earnings_after_tax2, amortization_cost,0,
       (total_cost - total_cost*eigen/100) *0.07, 0],
    connector={"line": {"color": "rgb(63, 63, 63)"}},
))

st.plotly_chart(figX)

#-------
st.subheader("Income statement with cash")

rent_income = round(65 * price_per_m2 * 12)
tax = ( rent_income ) * (0.42)
earnings_after_tax3 = (rent_income) * (1-0.42)

figX = go.Figure(go.Waterfall(
    name="20", orientation="v",
    measure=["relative", "relative", "total"],
    x=[ "Rent income", "Income Tax", "Final Income"],
    textposition="outside",
    text=[f"+{rent_income:.0f}",f"-{tax:.0f}", f"{earnings_after_tax3:.0f}"],
    y=[rent_income, tax*-1 , earnings_after_tax3 ],
    connector={"line": {"color": "rgb(63, 63, 63)"}},
))

st.plotly_chart(figX)

#-------

st.metric(label="Benefit of getting a mortgage", value=f"📈{(earnings_after_tax2 + amortization_cost + (total_cost - total_cost*eigen/100) *0.07 - earnings_after_tax3):,.1f} €")

st.markdown("""
| Tax Type | Description | Deductible |
| ----------- | ----------- |----------- |
| Grunderwerbsteuer | |
| Grundsteuer | Immobilienwert x Grundsteuermesszahl [0,034%] x Hebesatz [440%] = 258 €/Jahr. | Yes
| Einkommen-/Körperschaftsteuer | |
| Erbschaft- und Schenkungsteuer | |
| Umsatzsteuer | |
| Gewerbesteuer | |
\
""")

st.markdown("""
| Costs | Description | Deductible |
| ----------- | ----------- |----------- |
| Instandhaltungsrücklage  | Die Instandhaltungsrücklage (auch Erhaltungsrücklage) ist der Spartopf, \
            auf den Wohnungs- oder Hauseigentümer zurückgreifen, wenn Reparaturen anfallen. \
            Das Wohnungseigentumsgesetz (WEG) empfiehlt eine Instandhaltungsrücklage anzulegen, gesetzlich vorgeschrieben ist sie aber nicht. \
            Bei einem Verkauf steigert die Instandhaltungsrücklage den Wert des Hauses oder der Eigentumswohnung. \
            ```Höhe der jährlichen Rücklagen = Baukosten pro m² x 1,5 : 80 Jahre x 0,7 x Fläche in m²``` \
            i.e. 164 € / monat | yes \
| Paragraph | Text |
""")

# ---- HIDE STREAMLIT STYLE ----
hide_st_style = """
            <style>
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
            header {visibility: hidden;}
            section[data-testid="stSidebar"] {
                    width: 200px !important;
                    }
            </style>
            """
st.markdown(hide_st_style, unsafe_allow_html=True)

