import streamlit as st
import gspread
import pandas as pd
from oauth2client.service_account import ServiceAccountCredentials
import plotly.express as px
import os

# --- 1. CONFIGURATION (SABHI 13 SHEETS) ---
SHEETS_CONFIG = [
    {"title": "SALES ORDER FROM CUSTOMER", "id": "1Jtp1U2POGzCnfXT6eEh6FlVwYfrJCkHUazhWiB2jXJA", "tab": "FMS Workflow Log"},
    {"title": "PURCHASE ORDER FOR SUPPLIER (U-I)", "id": "1ud7pQtBmlfrqQedgOJ46Se50_zEkusNEm70R30Bqf1E", "tab": "FMS Workflow Log Unit- I"},
    {"title": "PURCHASE ORDER FOR SUPPLIER (U-II)", "id": "1ud7pQtBmlfrqQedgOJ46Se50_zEkusNEm70R30Bqf1E", "tab": "FMS Workflow Log Unit- II"},
    {"title": "Customer Complaint FMS", "id": "105prUe7ZPuuObCVofhPwutGUL2yVWAbEd2otfxUOUjQ", "tab": "FMS Workflow Log"},
    {"title": "NPD FMS Sheet (Sample)", "id": "1X3mNOnNaojYiEQKtFlQWo8rxyKdShT4OVNGosw9_mlg", "tab": "FMS Workflow Log"},
    {"title": "Order to L - Block", "id": "1V9fgAqrjhOCGddIaaNtQs-9OoYmvpcIU72_QIz3G_ho", "tab": "FMS Workflow Log"},
    {"title": "Production M-BLOCK FMS Sheet (Log 1)", "id": "1_sI4oxAswLLWJvfcn62RJCYpLXX0LDk8dfT47633TlE", "tab": "FMS Workflow Log"},
    {"title": "Production M-BLOCK FMS Sheet (Log 2)", "id": "1_sI4oxAswLLWJvfcn62RJCYpLXX0LDk8dfT47633TlE", "tab": "FMS Workflow Log 2"},
    {"title": "L-BLOCK FMS Sheet_", "id": "18L2rh9HG7DyNDf4-NE8db5oOHt_ReBk_PXDErF-eK1M", "tab": "FMS Workflow Log"},
    {"title": "Dispatch SAKAR Polish Material", "id": "1ZTIhHihICx6VtcWWRpJ9xQWHy6yx5swO-0eo1DfPF98", "tab": "FMS Workflow Log"},
    {"title": "Customer Return Material", "id": "1ZzgPPAZggt0P2CEUHd-S_qKBUA9T_Jj7Ab6nsIwLf_Q", "tab": "FMS Workflow Log"},
    {"title": "Dispatch Polish Material (Log 1)", "id": "1y_Ues3O_4drj2Eq6k5KyQcBXgz_EHrClYseNX7_TWAs", "tab": "FMS Workflow Log"},
    {"title": "Dispatch Polish Material (Log 2)", "id": "1y_Ues3O_4drj2Eq6k5KyQcBXgz_EHrClYseNX7_TWAs", "tab": "FMS Workflow Log 2"}
]

st.set_page_config(page_title="FMS Professional Dashboard", layout="wide")

# --- 2. CONNECTION (Local + Cloud Ready) ---
@st.cache_resource
def get_client():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    
    # Check if running on Streamlit Cloud (Secrets)
    if "gcp_service_account" in st.secrets:
        creds_info = st.secrets["gcp_service_account"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_info, scope)
    else:
        # Running locally with creds.json
        json_files = [f for f in os.listdir('.') if f.endswith('.json')]
        key_file = json_files[0] if json_files else "creds.json"
        creds = ServiceAccountCredentials.from_json_keyfile_name(key_file, scope)
        
    return gspread.authorize(creds)

client = get_client()

# --- 3. SIDEBAR: DROP DOWN (K2:K) ---
st.sidebar.markdown("# 👤 User Control Panel")

try:
    dropdown_sh = client.open_by_key("1Jtp1U2POGzCnfXT6eEh6FlVwYfrJCkHUazhWiB2jXJA").worksheet("FMS Workflow Log")
    # Col K (11) se Row 2 se saare naam uthaye
    raw_names = dropdown_sh.col_values(11)[1:] 
    user_list = sorted(list(set(filter(None, raw_names))))
    selected_user = st.sidebar.selectbox("Select User Name:", ["Choose User"] + user_list)
except:
    selected_user = "Choose User"

# --- 4. MAIN LOGIC ---
if selected_user != "Choose User":
    st.sidebar.markdown("---")
    st.sidebar.subheader("📂 My Assigned Sheets")
    
    # Filter sheets: Sirf wahi dikhao jisme user ka naam hai
    if 'user_sheets' not in st.session_state or st.session_state.last_user != selected_user:
        with st.spinner('Checking your sheets...'):
            user_sheets = []
            for item in SHEETS_CONFIG:
                try:
                    ws = client.open_by_key(item['id']).worksheet(item['tab'])
                    data = ws.get_all_values()
                    temp_df = pd.DataFrame(data[1:], columns=[str(h).strip() for h in data[0]])
                    if 'Done by' in temp_df.columns and selected_user in temp_df['Done by'].values:
                        user_sheets.append(item)
                except: continue
            st.session_state.user_sheets = user_sheets
            st.session_state.last_user = selected_user

    # Display only relevant buttons
    for item in st.session_state.user_sheets:
        if st.sidebar.button(item['title'], use_container_width=True):
            st.session_state.active_dept = item

    if 'active_dept' in st.session_state:
        target = st.session_state.active_dept
        try:
            ws = client.open_by_key(target['id']).worksheet(target['tab'])
            raw_data = ws.get_all_values()
            
            # --- FIX: DUPLICATE HEADER LOGIC ---
            # Row 1 se header liya
            raw_headers = [str(h).strip() for h in raw_data[0]]
            clean_headers = []
            counts = {}
            for h in raw_headers:
                h_name = h if h != "" else "Unnamed"
                if h_name in counts:
                    counts[h_name] += 1
                    clean_headers.append(f"{h_name}.{counts[h_name]}")
                else:
                    counts[h_name] = 0
                    clean_headers.append(h_name)
            
            df = pd.DataFrame(raw_data[1:], columns=clean_headers)

            # Filtering based on 'Done by' and 'Actual'
            if 'Done by' in df.columns and 'Actual' in df.columns:
                u_df = df[df['Done by'].astype(str).str.strip() == selected_user]
                
                st.title(f"📊 {target['title']}")
                
                t1, t2 = st.columns(2)
                with t1:
                    st.selectbox("Select Week No:", range(1, 53), index=10)
                with t2:
                    status_filter = st.radio("Show Task:", ["Pending", "Complete"], horizontal=True)

                if status_filter == "Pending":
                    display_df = u_df[u_df['Actual'].astype(str).str.strip() == ""]
                else:
                    display_df = u_df[u_df['Actual'].astype(str).str.strip() != ""]

                # Metrics and Charts
                done_v = len(u_df[u_df['Actual'].astype(str).str.strip() != ""])
                pend_v = len(u_df) - done_v
                
                c1, c2 = st.columns([2, 1])
                with c1:
                    fig = px.pie(names=['Done', 'Pending'], values=[done_v, pend_v], hole=0.5, 
                                 color_discrete_sequence=['#2ecc71', '#e74c3c'], title="Progress")
                    st.plotly_chart(fig, use_container_width=True)
                with c2:
                    st.metric("Total Assigned", len(u_df))
                    st.metric("Pending", pend_v)
                    st.metric("Completed", done_v)

                st.subheader(f"📋 {status_filter} Tasks")
                st.dataframe(display_df, use_container_width=True)
            else:
                st.error("Sheet headers 'Done by' or 'Actual' missing in Row 1.")
        except Exception as e:
            st.error(f"Error: {e}")
else:
    st.info("👈 Sidebar se apna naam (K2:K list) select karein.")
