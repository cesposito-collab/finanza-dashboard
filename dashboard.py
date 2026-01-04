{\rtf1\ansi\ansicpg1252\cocoartf2867
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 import streamlit as st\
import pandas as pd\
import plotly.express as px\
\
# --- CONFIGURAZIONE PAGINA ---\
st.set_page_config(page_title="Dashboard Finanziaria Exentia", layout="wide")\
\
# --- FUNZIONE DI CARICAMENTO DATI ---\
@st.cache_data(ttl=600)  # Cache dei dati per 10 minuti (aggiornamento automatico)\
def load_data():\
    # URL del foglio Google Sheet (export in formato CSV)\
    sheet_id = "1Hze2rACnlIqtIj9wm95MwhLBKEYQ-W24qli1bdkyAFI"\
    sheet_name = "Prima%20nota" # URL encoded "Prima nota"\
    url = f"https://docs.google.com/spreadsheets/d/\{sheet_id\}/gviz/tq?tqx=out:csv&sheet=\{sheet_name\}"\
    \
    # Caricamento dati\
    try:\
        df = pd.read_csv(url)\
    except Exception as e:\
        st.error(f"Errore nel caricamento dei dati: \{e\}")\
        return None\
\
    # --- PULIZIA DATI ---\
    \
    # 1. Rinomina colonne duplicate (Pandas aggiunge .1, .2 ecc. automaticamente)\
    # Identifichiamo le colonne chiave basandoci sulla struttura del file\
    # Mappatura colonne basata sull'ordine visualizzato nel file:\
    # DATA, CLIENTE, ..., NETTO SOCI, CLAUDIO, ITALO, ..., COMPENSO OZIA, ..., COMPENSO DAVINI, ..., COMPENSO EMANUEL\
    \
    # Normalizzazione nomi colonne (rimuove spazi extra)\
    df.columns = df.columns.str.strip()\
    \
    # Conversione colonne monetarie\
    cols_to_clean = [\
        'NETTO SOCI', 'CLAUDIO', 'ITALO', \
        'COMPENSO OZIA', 'COMPENSO DAVINI', 'COMPENSO EMANUEL'\
    ]\
    \
    # Verifica esistenza colonne e pulizia\
    for col in cols_to_clean:\
        if col in df.columns:\
            # Rimuove '\'80', '.' come separatore migliaia, e sostituisce ',' con '.'\
            df[col] = df[col].astype(str).str.replace('\'80', '', regex=False)\
            df[col] = df[col].str.replace('.', '', regex=False) # Rimuove separatore migliaia\
            df[col] = df[col].str.replace(',', '.', regex=False) # Virgola decimale -> punto\
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)\
    \
    # Pulizia colonna DATA (formato atteso: 'set-25', 'ott-25')\
    mesi_map = \{\
        'gen': '01', 'feb': '02', 'mar': '03', 'apr': '04', 'mag': '05', 'giu': '06',\
        'lug': '07', 'ago': '08', 'set': '09', 'ott': '10', 'nov': '11', 'dic': '12'\
    \}\
    \
    def parse_date(date_str):\
        try:\
            if not isinstance(date_str, str): return None\
            parts = date_str.split('-')\
            if len(parts) == 2:\
                mese_txt = parts[0].lower()\
                anno = parts[1]\
                if len(anno) == 2: anno = "20" + anno\
                mese_num = mesi_map.get(mese_txt, '01')\
                return pd.to_datetime(f"\{anno\}-\{mese_num\}-01")\
            return None\
        except:\
            return None\
\
    df['DATA_ISO'] = df['DATA'].apply(parse_date)\
    # Ordina per data\
    df = df.sort_values('DATA_ISO')\
    df['Mese'] = df['DATA_ISO'].dt.strftime('%Y-%m') # Stringa YYYY-MM per i grafici\
    \
    return df\
\
# --- MAIN ---\
st.title("\uc0\u55357 \u56522  Dashboard Finanziaria Exentia")\
st.markdown("Analisi dati dal foglio *Prima nota* con aggiornamento automatico.")\
\
df = load_data()\
\
if df is not None:\
    # Filtri laterali\
    st.sidebar.header("Filtri")\
    mesi_disponibili = df['Mese'].dropna().unique()\
    mese_selezione = st.sidebar.multiselect("Seleziona Mese", options=mesi_disponibili, default=mesi_disponibili)\
    \
    clienti_disponibili = df['CLIENTE'].dropna().unique()\
    cliente_selezione = st.sidebar.multiselect("Seleziona Cliente", options=clienti_disponibili, default=clienti_disponibili)\
    \
    # Filtra dataset\
    df_filtered = df[\
        (df['Mese'].isin(mese_selezione)) & \
        (df['CLIENTE'].isin(cliente_selezione))\
    ]\
\
    # --- SEZIONE 1: QUOTE NETTO SOCI PER CLIENTE ---\
    st.header("1. Quote Netto Soci per Cliente")\
    st.write("Analisi mensile del Netto Soci suddiviso per Cliente.")\
    \
    fig_netto_soci = px.bar(\
        df_filtered, \
        x="Mese", \
        y="NETTO SOCI", \
        color="CLIENTE", \
        title="Quote Netto Soci per Mese e Cliente",\
        text_auto='.2s',\
        labels=\{'NETTO SOCI': 'Netto Soci (\'80)'\}\
    )\
    st.plotly_chart(fig_netto_soci, use_container_width=True)\
\
    col1, col2 = st.columns(2)\
    with col1:\
        st.dataframe(df_filtered.groupby(['Mese', 'CLIENTE'])['NETTO SOCI'].sum().reset_index())\
\
    # --- SEZIONE 2: CLAUDIO vs ITALO ---\
    st.header("2. Analisi Compensi Soci (Claudio e Italo)")\
    \
    # Raggruppamento per soci\
    df_soci = df_filtered.melt(id_vars=['Mese'], value_vars=['CLAUDIO', 'ITALO'], var_name='Socio', value_name='Compenso')\
    df_soci_grouped = df_soci.groupby(['Mese', 'Socio'])['Compenso'].sum().reset_index()\
    \
    fig_soci = px.bar(\
        df_soci_grouped, \
        x="Mese", \
        y="Compenso", \
        color="Socio", \
        barmode='group',\
        title="Confronto Compensi Mensili: Claudio vs Italo",\
        text_auto='.2s'\
    )\
    st.plotly_chart(fig_soci, use_container_width=True)\
\
    # --- SEZIONE 3: ANALISI COMPENSO CONSULENTI ---\
    st.header("3. Analisi Compensi Consulenti")\
    st.write("Dettaglio compensi per Ozia, Davini ed Emanuel.")\
    \
    # Verifica esistenza colonne (gestione errori se mancano nel CSV)\
    cols_consulenti = [c for c in ['COMPENSO OZIA', 'COMPENSO DAVINI', 'COMPENSO EMANUEL'] if c in df.columns]\
    \
    if cols_consulenti:\
        df_consulenti = df_filtered.melt(id_vars=['Mese'], value_vars=cols_consulenti, var_name='Consulente', value_name='Compenso')\
        # Puliamo i nomi per la legenda (toglie "COMPENSO ")\
        df_consulenti['Consulente'] = df_consulenti['Consulente'].str.replace('COMPENSO ', '').str.title()\
        \
        df_cons_grouped = df_consulenti.groupby(['Mese', 'Consulente'])['Compenso'].sum().reset_index()\
        \
        fig_consulenti = px.line(\
            df_cons_grouped, \
            x="Mese", \
            y="Compenso", \
            color="Consulente", \
            markers=True,\
            title="Trend Compensi Consulenti",\
            labels=\{'Compenso': 'Compenso (\'80)'\}\
        )\
        st.plotly_chart(fig_consulenti, use_container_width=True)\
        \
        # Tabella riepilogativa consulenti\
        st.write("Totali per periodo selezionato:")\
        st.dataframe(df_cons_grouped.pivot(index='Mese', columns='Consulente', values='Compenso').fillna(0))\
    else:\
        st.warning("Colonne compensi consulenti non trovate nel file.")}