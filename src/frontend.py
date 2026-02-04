import streamlit as st
import requests
import re

# --- Configuration ---
API_URL = "http://localhost:8001/search"
PAGE_TITLE = "Semantic Search"
PAGE_ICON = "🔍"

# --- Page Setup ---
st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout="wide")
st.title(f"{PAGE_ICON} {PAGE_TITLE}")

# --- Custom CSS for Button Styling ---
st.markdown(
    """
    <style>
    /* Remove or repurpose .custom-button if not used elsewhere */
    /*
    .custom-button {
        width: 100%;
        height: 50px; 
        font-size: 16px; 
        background-color: #ADD8E6; 
        color: black; 
        border: none;
        border-radius: 5px;
        cursor: pointer;
    }
    .custom-button:hover {
        background-color: #87CEEB; 
    }
    */

    /* Style all streamlit buttons */
    .stButton>button {
        width: 100%;
        height: 50px; /* Consistent height */
        font-size: 16px; /* Adjust font size */
        background-color: #ADD8E6; /* Light Blue Background */
        color: black; /* Black text */
        border: none; /* Remove default border */
        border-radius: 5px; /* Rounded corners */
        cursor: pointer;
        transition: background-color 0.3s ease; /* Smooth hover transition */
    }
    .stButton>button:hover {
        background-color: #87CEEB; /* Slightly darker blue on hover */
    }

    /* Keep the text input style if you still want it, otherwise remove */
    /*
    div[data-testid="stTextInput"] input {
        background-color: #e6f2ff; 
        border-radius: 5px; 
    }
    */
    </style>
    """,
    unsafe_allow_html=True
)

# --- Session State Initialization ---
if "results" not in st.session_state:
    st.session_state.results = None
if "query" not in st.session_state:
    st.session_state.query = ""

# --- Search Input and Controls ---
query = st.text_input(
    "Enter your search query:",
    value=st.session_state.query,  # Use session state for persistence
    key="query_input",
    placeholder="Search for documents, images, tables..."
)

# Update session state query if text input changes
if query != st.session_state.query:
    st.session_state.query = query

col1, col2 = st.columns([1, 1])  # Equal column widths for uniform button sizes
with col1:
    search_button = st.button("Search", use_container_width=True)  # Ensure container width is used
with col2:
    clear_button = st.button("Clear Results", use_container_width=True)  # Match size with Search button

# --- Event Handling ---

# Handle Clear Button
if clear_button:
    st.session_state.results = None
    st.session_state.query = ""
    st.rerun()

# Handle Search Button
if search_button and st.session_state.query:
    query_text = st.session_state.query
    with st.spinner(f"Searching for: {query_text}..."):
        try:
            response = requests.post(API_URL, json={"query": query_text})
            response.raise_for_status()
            st.session_state.results = response.json().get("response", {})
        except requests.exceptions.RequestException as e:
            st.error(f"Error connecting to backend API: {e}")
            st.session_state.results = None
        except Exception as e:
            st.error(f"An error occurred: {e}")
            st.session_state.results = None
elif search_button and not st.session_state.query:
    st.warning("Please enter a search query.")

# --- Results Display ---
st.divider() # Separator before results area

if st.session_state.results is not None:
    text_response = st.session_state.results.get("text_response", {})
    
    scores = []
    # Check if results were found
    if not text_response: # Assuming if scores is empty, results are empty
         st.info("No results found for your query.")
    else:
        st.write(text_response)
        query_documents = st.session_state.results.get("query_documents")
        st.subheader(f"Search Results ({len(query_documents)} found):")
        # # Iterate through results
        # for idx, (score, content, doc_name, type_name) in enumerate(zip(scores, contents, doc_names, types)):
        #     alt_text = alt_texts[idx]
        #     extra = extra_content[idx]
        for idx, document in enumerate(query_documents):
        #     # Use st.container with border for each card
            with st.container(border=True):
                st.subheader(f"Result #{idx + 1}")
                
        #         # Display content based on type
        #         if type_name == "table":
        #             if extra:  # Table markdown
        #                 st.markdown(extra, unsafe_allow_html=True)
        #             if content:  # Table image
        #                 st.image(content, caption=alt_text if alt_text else None, width=400)
        #         elif type_name == "image":
        #             if content:  # Image data
        #                 st.image(content, caption=alt_text if alt_text else None, width=400)
        #         else: # Chunk
        #             if extra:  # Group summary
        #                 # Remove the prefix if it exists using regex
        #                 summary = re.sub(r'^Here is a (concise|concise and accurate) summary of the text:', '', extra)
        #                 # Remove any leading newlines and whitespace
        #                 summary = re.sub(r'^\s*\n\s*', '', summary).strip()
        #                 st.write(summary)

        #         # Footer with document name and score
                document_data = query_documents.get(document)
                st.caption(f"Document: {document_data.get("FileName")}" if document_data or document_data.get("FileName") else f"Document #{document}: Document name is not available.")
            # # Add vertical space between containers
                st.markdown("<br>", unsafe_allow_html=True)

else:
    # Initial state before any search
    st.info("Enter a query and click 'Search' to begin.")
