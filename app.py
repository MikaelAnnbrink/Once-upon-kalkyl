import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Kostnads- och volymöversikt",
    page_icon="📊",
    layout="wide",
)

st.title("Kostnads- och volymöversikt")
st.write(
    "Ladda upp en Excel-fil för att beräkna kostnader för Böcker, "
    "Photo Prints och Frakter, samt antal produkter per produkttyp."
)

uploaded_file = st.file_uploader(
    "Välj Excel-fil",
    type=["xlsx", "xls"],
)

if uploaded_file is None:
    st.info("Ladda upp en Excel-fil för att börja.")
    st.stop()

try:
    df = pd.read_excel(uploaded_file, sheet_name=0)
except Exception as error:
    st.error(f"Kunde inte läsa Excel-filen: {error}")
    st.stop()

required_columns = [
    "OrderLineProductName",
    "QuantityOrdered",
    "RowTotal",
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(
        "Saknade kolumner i Excel-filen: "
        + ", ".join(missing_columns)
    )
    st.stop()

product_name = df["OrderLineProductName"].astype(str)
quantity = pd.to_numeric(
    df["QuantityOrdered"],
    errors="coerce",
).fillna(0)

cost = pd.to_numeric(
    df["RowTotal"],
    errors="coerce",
).fillna(0)


def contains(text):
    return product_name.str.contains(
        text,
        case=False,
        regex=False,
    )


books = contains("cover")
photo_prints = contains("Photo Prints")

freight = (
    contains("BRING")
    | contains("Frakt - order")
    | contains("MyPack")
    | contains("Postnord")
    | contains("Returfrakt")
    | contains("Varubrev")
)

freight_rows = int(freight.sum())

segment = pd.Series("", index=df.index)
segment[books] = "Böcker"
segment[photo_prints] = "Photo Prints"
segment[freight] = "Frakter"

unmatched = df[segment == ""]

if len(unmatched) > 0:
    st.error(
        f"Varning: {len(unmatched)} rader matchar inget segment. "
        "Kontrollera OrderLineId och produktnamn nedan."
    )

    st.dataframe(
        unmatched[["OrderLineId", "OrderLineProductName"]],
        use_container_width=True,
        hide_index=True,
    )

segment_costs = (
    df.assign(segment=segment)
    .groupby("segment")["RowTotal"]
    .sum()
)

total_cost = cost.sum()
segment_total = segment_costs.sum()

if abs(total_cost - segment_total) > 0.01:
    st.error(
        "Varning: segmentkostnaderna summerar till "
        f"{segment_total:,.2f} kr, men total kostnad i kolumn AT är "
        f"{total_cost:,.2f} kr. Avvikelse: "
        f"{total_cost - segment_total:,.2f} kr."
    )
else:
    st.success(
        "Kontroll OK: segmentkostnaderna summerar exakt "
        "till total kostnaden."
    )

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Böcker",
    f"{segment_costs.get('Böcker', 0):,.2f} kr",
)

col2.metric(
    "Photo Prints",
    f"{segment_costs.get('Photo Prints', 0):,.2f} kr",
)

col3.metric(
    "Frakter",
    f"{segment_costs.get('Frakter', 0):,.2f} kr",
)

col4.metric(
    "Total kostnad",
    f"{total_cost:,.2f} kr",
)

col5.metric(
    "Antal fraktrader",
    freight_rows,
)

st.subheader("Kostnadsfördelning")

segment_table = pd.DataFrame(
    {
        "Segment": segment_costs.index,
        "Kostnad": segment_costs.values,
    }
)

segment_table["Andel"] = (
    segment_table["Kostnad"] / total_cost
)

st.dataframe(
    segment_table.style.format(
        {
            "Kostnad": "{:,.2f} kr",
            "Andel": "{:.1%}",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Antal produkter per produkttyp")

product_types = [
    "Hard Cover 200x200",
    "Hard Cover 200x200 Silk",
    "Hard Cover 270x270",
    "Hard Cover 270x270 Silk",
    "Soft Cover 200x200",
    "Soft Cover 200x200 Silk",
    "Photo Prints Gloss",
    "Photo Prints Matt",
]

product_counts = []

for product_type in product_types:
    count = int(
        quantity[product_name == product_type].sum()
    )

    product_counts.append(
        {
            "Produkttyp": product_type,
            "Antal produkter": count,
        }
    )

counts_table = pd.DataFrame(product_counts)

counts_table["Andel"] = (
    counts_table["Antal produkter"]
    / counts_table["Antal produkter"].sum()
)

st.dataframe(
    counts_table.style.format(
        {
            "Andel": "{:.1%}",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

st.bar_chart(
    counts_table.set_index("Produkttyp")["Antal produkter"]
)

st.subheader("Ladda ner resultat")

csv_data = counts_table.to_csv(
    index=False,
    encoding="utf-8-sig",
).encode("utf-8-sig")

st.download_button(
    label="Ladda ner produktvolym som CSV",
    data=csv_data,
    file_name="produktvolym.csv",
    mime="text/csv",
)    
