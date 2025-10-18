import streamlit as st
import json
import pandas as pd
import requests
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
import base64
from io import BytesIO
from PIL import Image

# Page configuration
st.set_page_config(
    page_title="GPT Sora Image Generator",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem 0;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        font-weight: bold;
    }
    .stButton>button:hover {
        opacity: 0.9;
    }
    .status-success {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .status-error {
        padding: 1rem;
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .status-info {
        padding: 1rem;
        background-color: #d1ecf1;
        border-left: 4px solid #17a2b8;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .card {
        padding: 1.5rem;
        background: white;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'service_account' not in st.session_state:
    st.session_state.service_account = None
if 'sheets_data' not in st.session_state:
    st.session_state.sheets_data = []
if 'spreadsheet_id' not in st.session_state:
    st.session_state.spreadsheet_id = ""

# Sidebar for authentication
with st.sidebar:
    st.markdown("### 🔐 Authentication")
    
    if not st.session_state.authenticated:
        st.info("Upload your Google Service Account JSON file to get started")
        uploaded_file = st.file_uploader(
            "Service Account JSON",
            type=['json'],
            help="Upload your Google Cloud service account credentials"
        )
        
        if uploaded_file is not None:
            try:
                service_account_info = json.load(uploaded_file)
                st.session_state.service_account = service_account_info
                st.session_state.authenticated = True
                st.success("✅ Authenticated successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error loading service account: {str(e)}")
    else:
        st.success("✅ Authenticated")
        st.info(f"**Account**: {st.session_state.service_account.get('client_email', 'N/A')[:30]}...")
        
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.service_account = None
            st.session_state.sheets_data = []
            st.rerun()
    
    st.markdown("---")
    
    # Configuration section
    if st.session_state.authenticated:
        st.markdown("### ⚙️ Configuration")
        
        st.session_state.spreadsheet_id = st.text_input(
            "Google Sheets ID",
            value=st.session_state.spreadsheet_id,
            placeholder="Enter your spreadsheet ID",
            help="Find this in your Google Sheets URL"
        )
        
        rapidapi_key = st.text_input(
            "RapidAPI Key",
            type="password",
            placeholder="Enter your RapidAPI key"
        )
        
        st.markdown("---")
        st.markdown("### 📊 Quick Stats")
        if st.session_state.sheets_data:
            st.metric("Total Images", len(st.session_state.sheets_data))

# Main header
st.markdown('<div class="main-header">🎨 GPT Sora Image Generator</div>', unsafe_allow_html=True)

# Check authentication
if not st.session_state.authenticated:
    st.warning("⚠️ Please upload your service account JSON file in the sidebar to continue.")
    st.info("""
    ### Getting Started:
    1. Upload your Google Cloud Service Account JSON file in the sidebar
    2. Enter your Google Sheets ID
    3. Add your RapidAPI key for Sora GPT Image API
    4. Start generating images!
    """)
    st.stop()

# Main content tabs
tab1, tab2 = st.tabs(["📝 Generate Image", "📊 View Gallery"])

# Tab 1: Form for image generation
with tab1:
    st.markdown("### Create Your AI-Generated Image")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        with st.form("image_generation_form"):
            st.markdown("#### Image Details")
            
            prompt = st.text_area(
                "Prompt *",
                placeholder="Describe the image you want to generate...",
                height=150,
                help="Provide a detailed description of the image you want to create"
            )
            
            image_url = st.text_input(
                "Source Image URL *",
                placeholder="https://example.com/image.jpg",
                help="URL of the source image to transform"
            )
            
            col_width, col_height = st.columns(2)
            with col_width:
                width = st.number_input("Width", value=1024, min_value=256, max_value=2048, step=128)
            with col_height:
                height = st.number_input("Height", value=1024, min_value=256, max_value=2048, step=128)
            
            submitted = st.form_submit_button("🎨 Generate Image", use_container_width=True)
            
            if submitted:
                if not prompt or not image_url:
                    st.error("❌ Please fill in all required fields (Prompt and Image URL)")
                elif not rapidapi_key:
                    st.error("❌ Please enter your RapidAPI key in the sidebar")
                else:
                    with st.spinner("🔄 Generating your image... This may take a moment."):
                        try:
                            # Make API request to Sora GPT Image API
                            url = "https://sora-gpt-image.p.rapidapi.com/ai-img/img-to-img.php"
                            headers = {
                                "x-rapidapi-host": "sora-gpt-image.p.rapidapi.com",
                                "x-rapidapi-key": rapidapi_key
                            }
                            payload = {
                                "prompt": prompt,
                                "img_url": image_url,
                                "width": width,
                                "height": height
                            }
                            
                            response = requests.post(url, headers=headers, data=payload, timeout=60)
                            
                            if response.status_code == 200:
                                result = response.json()
                                
                                # Save to Google Sheets
                                if st.session_state.spreadsheet_id:
                                    try:
                                        credentials = service_account.Credentials.from_service_account_info(
                                            st.session_state.service_account,
                                            scopes=['https://www.googleapis.com/auth/spreadsheets']
                                        )
                                        service = build('sheets', 'v4', credentials=credentials)
                                        
                                        values = [[
                                            prompt,
                                            f"output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                                            datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                        ]]
                                        
                                        body = {'values': values}
                                        service.spreadsheets().values().append(
                                            spreadsheetId=st.session_state.spreadsheet_id,
                                            range='Sheet1!A:C',
                                            valueInputOption='RAW',
                                            body=body
                                        ).execute()
                                        
                                        st.success("✅ Image generated and logged to Google Sheets successfully!")
                                    except Exception as e:
                                        st.warning(f"⚠️ Image generated but couldn't log to sheets: {str(e)}")
                                else:
                                    st.success("✅ Image generated successfully!")
                                
                                # Display the result
                                if 'image_base64' in result:
                                    st.image(f"data:image/jpeg;base64,{result['image_base64']}", 
                                            caption="Generated Image", use_container_width=True)
                                    
                                    # Download button
                                    st.download_button(
                                        label="💾 Download Image",
                                        data=base64.b64decode(result['image_base64']),
                                        file_name=f"generated_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg",
                                        mime="image/jpeg"
                                    )
                            else:
                                st.error(f"❌ API Error: {response.status_code} - {response.text}")
                        except requests.exceptions.Timeout:
                            st.error("❌ Request timed out. Please try again.")
                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")
    
    with col2:
        st.markdown("#### 💡 Tips")
        st.info("""
        **Good prompts include:**
        - Clear subject description
        - Style preferences
        - Lighting and mood
        - Color schemes
        - Composition details
        
        **Example:**
        "A serene mountain landscape at sunset with vibrant orange and purple skies, photorealistic style"
        """)

# Tab 2: View sheets data
with tab2:
    st.markdown("### 🖼️ Generated Images Gallery")
    
    col_refresh, col_empty = st.columns([1, 4])
    with col_refresh:
        if st.button("🔄 Refresh Data", use_container_width=True):
            if st.session_state.spreadsheet_id:
                with st.spinner("Loading data from Google Sheets..."):
                    try:
                        credentials = service_account.Credentials.from_service_account_info(
                            st.session_state.service_account,
                            scopes=['https://www.googleapis.com/auth/spreadsheets']
                        )
                        service = build('sheets', 'v4', credentials=credentials)
                        
                        result = service.spreadsheets().values().get(
                            spreadsheetId=st.session_state.spreadsheet_id,
                            range='Sheet1!A:C'
                        ).execute()
                        
                        values = result.get('values', [])
                        
                        if values:
                            # Skip header row if present
                            if values[0] == ['Prompt', 'Image', 'Generated Date']:
                                values = values[1:]
                            
                            st.session_state.sheets_data = values
                            st.success(f"✅ Loaded {len(values)} records")
                        else:
                            st.info("No data found in the spreadsheet")
                    except Exception as e:
                        st.error(f"❌ Error loading data: {str(e)}")
            else:
                st.warning("⚠️ Please enter your Spreadsheet ID in the sidebar")
    
    if st.session_state.sheets_data:
        # Convert to DataFrame for better display
        df = pd.DataFrame(
            st.session_state.sheets_data,
            columns=['Prompt', 'Image', 'Generated Date']
        )
        
        st.markdown(f"**Total Records:** {len(df)}")
        
        # Display data in a nice format
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )
        
        # Export option
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download as CSV",
            data=csv,
            file_name=f"image_gallery_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    else:
        st.info("📭 No data available. Click 'Refresh Data' to load records from Google Sheets.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    <p>🎨 GPT Sora Image Generator Dashboard | Powered by n8n Automation</p>
</div>
""", unsafe_allow_html=True)
