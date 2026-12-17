import streamlit as st
import requests as req
import os
import json
import plotly.io as pio


# -----------------------------
# Page configuration
# -----------------------------
st.set_page_config(
    page_title="My AI Chatbot",
    page_icon="🤖"
)

st.title("🤖 My AI Chatbot")


# -----------------------------
# Backend URL
# -----------------------------
BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# -----------------------------
# Sidebar: File Upload
# -----------------------------
with st.sidebar:
    st.header("Data Setup")

    uploaded_file = st.file_uploader(
        "Upload a CSV file for analysis",
        type=["csv"]
    )

    if uploaded_file:
        st.success(f"Loaded: {uploaded_file.name}")


# -----------------------------
# Chat history
# -----------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []


# -----------------------------
# Display previous messages
# -----------------------------
for index, message in enumerate(st.session_state.messages):

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        # Render table if present
        if message.get("data"):
            st.dataframe(message["data"])

        # Render chart if present
        if message.get("chart"):

            fig = pio.from_json(
                json.dumps(message["chart"])
            )

            st.plotly_chart(
                fig,
                width="stretch",
                key=f"history_chart_{index}"
            )


# -----------------------------
# User input
# -----------------------------
prompt = st.chat_input("Ask me anything...")


if prompt:

    # -----------------------------
    # Limit query to 100 words
    # -----------------------------
    word_count = len(prompt.split())

    if word_count > 100:
        st.error(
            f"Your query contains {word_count} words. "
            "Please keep it within 100 words."
        )
        st.stop()


    # -----------------------------
    # Save & Display user message
    # -----------------------------
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })


    with st.chat_message("user"):
        st.markdown(prompt)


    # -----------------------------
    # Call FastAPI
    # -----------------------------
    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            try:

                # ==========================================
                # CSV ANALYSIS
                # ==========================================
                if uploaded_file:

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "text/csv"
                        )
                    }

                    form_data = {
                        "query": prompt
                    }


                    response = req.post(
                        f"{BACKEND_URL}/analyze-data",
                        files=files,
                        data=form_data,
                        timeout=120
                    )


                    # --------------------------------------
                    # Show REAL backend error
                    # --------------------------------------
                    if response.status_code != 200:

                        try:
                            error_data = response.json()

                            error_msg = error_data.get(
                                "detail",
                                "Unknown backend error"
                            )

                        except Exception:
                            error_msg = response.text


                        st.error(
                            f"Backend Error "
                            f"{response.status_code}: "
                            f"{error_msg}"
                        )

                        st.stop()


                    # --------------------------------------
                    # Parse response
                    # --------------------------------------
                    data = response.json()


                    answer = data.get(
                        "text",
                        "Here is your analysis."
                    )

                    table_data = data.get("data")
                    chart_data = data.get("chart")


                    # --------------------------------------
                    # Display text response
                    # --------------------------------------
                    st.markdown(answer)


                    # --------------------------------------
                    # Display table
                    # --------------------------------------
                    if table_data:

                        st.dataframe(
                            table_data
                        )


                    # --------------------------------------
                    # Display chart
                    # --------------------------------------
                    if chart_data:

                        fig = pio.from_json(
                            json.dumps(chart_data)
                        )

                        st.plotly_chart(
                            fig,
                            width="stretch",
                            key="current_chart"
                        )


                    # --------------------------------------
                    # Save response to history
                    # --------------------------------------
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "data": table_data,
                        "chart": chart_data
                    })


                # ==========================================
                # NORMAL CHAT
                # ==========================================
                else:

                    response = req.post(
                        f"{BACKEND_URL}/chat",

                        # IMPORTANT:
                        # Backend expects "message"
                        json={
                            "message": prompt
                        },

                        timeout=120
                    )


                    # --------------------------------------
                    # Show REAL backend error
                    # --------------------------------------
                    if response.status_code != 200:

                        try:
                            error_data = response.json()

                            error_msg = error_data.get(
                                "detail",
                                "Unknown backend error"
                            )

                        except Exception:
                            error_msg = response.text


                        st.error(
                            f"Backend Error "
                            f"{response.status_code}: "
                            f"{error_msg}"
                        )

                        st.stop()


                    # --------------------------------------
                    # Parse response
                    # --------------------------------------
                    data = response.json()


                    answer = data["response"]


                    # --------------------------------------
                    # Display response
                    # --------------------------------------
                    st.markdown(answer)


                    # --------------------------------------
                    # Save response
                    # --------------------------------------
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })


            # ==========================================
            # REQUEST / CONNECTION ERROR
            # ==========================================
            except req.exceptions.RequestException as e:

                st.error(
                    "Unable to connect to the backend. "
                    f"Detail: {str(e)}"
                )


            # ==========================================
            # INVALID RESPONSE ERROR
            # ==========================================
            except (ValueError, KeyError) as e:

                st.error(
                    "Invalid response received from the backend. "
                    f"Detail: {str(e)}"
                )