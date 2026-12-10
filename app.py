
import streamlit as st
import pandas as pd
import joblib
import os

from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from auth import (
    init_db,
    register_user,
    authenticate_user,
    get_all_users
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Smart Water Quality System",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. CUSTOM WATERTECH DESIGN
# =====================================================

st.markdown("""
<style>

/* Application background */

.stApp {
    background: linear-gradient(
        135deg,
        #f0f9ff 0%,
        #e8f7f8 100%
    );
    color: #153449;
}

/* Main content */

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

/* Headings */

h1 {
    color: #075985 !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
}

h2, h3 {
    color: #087e8b !important;
    font-weight: 700 !important;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #063b59 0%,
        #087e8b 100%
    );
}

[data-testid="stSidebar"] * {
    color: white !important;
}

[data-testid="stSidebar"] button {
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 12px;
    padding: 10px;
    transition: 0.3s;
}

[data-testid="stSidebar"] button:hover {
    background: rgba(255,255,255,0.28);
    border: 1px solid white;
    transform: translateY(-2px);
}

/* Buttons */

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(
        90deg,
        #087e8b,
        #06a6a6
    );
    color: white !important;
    border: none;
    border-radius: 12px;
    padding: 0.65rem 1.2rem;
    font-weight: 700;
    transition: 0.3s;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: linear-gradient(
        90deg,
        #056477,
        #078b9b
    );
    color: white !important;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(8,126,139,0.25);
}

/* Metric cards */

[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 16px;
    border: 1px solid #d7eef0;
    box-shadow: 0 4px 15px rgba(8,126,139,0.08);
    transition: 0.3s;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 7px 20px rgba(8,126,139,0.15);
}

[data-testid="stMetricLabel"] {
    color: #527184 !important;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: #075985 !important;
    font-weight: 800;
}

/* Input fields */

.stTextInput input,
.stNumberInput input,
.stDateInput input {
    border-radius: 10px !important;
}

/* Tabs */

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    border-bottom: 2px solid #cde9ec;
}

.stTabs [data-baseweb="tab"] {
    background: white;
    border-radius: 10px 10px 0 0;
    padding: 10px 20px;
    color: #075985;
    font-weight: 600;
}

/* Tables */

[data-testid="stDataFrame"] {
    border: 1px solid #d7eef0;
    border-radius: 12px;
    overflow: hidden;
}

/* Alerts */

[data-testid="stAlert"] {
    border-radius: 12px;
    border-left-width: 5px;
}

/* Expanders */

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #d7eef0;
    border-radius: 12px;
}

/* Divider */

hr {
    border-color: #c9e5e8 !important;
}

/* Progress bar */

.stProgress > div > div > div {
    background: linear-gradient(
        90deg,
        #087e8b,
        #22c5b5
    );
}

/* Custom banner */

.water-banner {
    background: linear-gradient(
        110deg,
        #063b59,
        #087e8b,
        #22a6a1
    );
    padding: 28px;
    border-radius: 18px;
    color: white;
    margin-bottom: 22px;
    box-shadow: 0 8px 22px rgba(6,59,89,0.15);
}

.water-banner h1 {
    color: white !important;
    margin-bottom: 5px;
}

.water-banner p {
    color: #e0f7fa;
    font-size: 16px;
    margin-bottom: 0;
}

/* Section cards */

.section-card {
    background: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #d7eef0;
    box-shadow: 0 4px 15px rgba(8,126,139,0.06);
    margin-bottom: 15px;
}

/* Footer */

.water-footer {
    text-align: center;
    padding: 18px;
    color: #527184;
    font-size: 13px;
    border-top: 1px solid #cde9ec;
    margin-top: 30px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. DATABASE INITIALIZATION
# =====================================================

init_db()


# =====================================================
# 4. SESSION STATE INITIALIZATION
# =====================================================

defaults = {
    "logged_in": False,
    "user": None,
    "page": "Prediction",
    "prediction_history": [],
    "latest_prediction": None,
    "contamination_alert_history": []
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 5. CUSTOM PAGE BANNER
# =====================================================

def show_banner(title, subtitle):

    st.markdown(
        f"""
        <div class="water-banner">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# 6. LOGIN AND REGISTRATION
# =====================================================

def authentication_page():

    show_banner(
        "💧 Smart Water Quality System",
        "Intelligent water analysis, contamination detection "
        "and quality monitoring."
    )

    st.markdown(
        """
        <div class="section-card">
            <h3>Welcome!</h3>
            <p>
            Login to your account or register to access
            the Smart Water Quality Prediction System.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    login_tab, register_tab = st.tabs(
        ["🔐 Login", "📝 Register"]
    )

    with login_tab:

        st.subheader("User Login")

        username = st.text_input(
            "Username",
            key="login_username",
            placeholder="Enter your username"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
            placeholder="Enter your password"
        )

        if st.button(
            "Login to Dashboard",
            type="primary",
            use_container_width=True
        ):

            user = authenticate_user(
                username.strip(),
                password
            )

            if user:

                st.session_state.logged_in = True
                st.session_state.user = user
                st.session_state.page = "Prediction"

                st.success("Login successful!")

                st.rerun()

            else:

                st.error("Invalid username or password.")

    with register_tab:

        st.subheader("Create New Account")

        new_username = st.text_input(
            "Choose Username",
            key="register_username",
            placeholder="Create a username"
        )

        new_email = st.text_input(
            "Email Address",
            key="register_email",
            placeholder="Enter your email"
        )

        new_password = st.text_input(
            "Create Password",
            type="password",
            key="register_password",
            placeholder="Minimum 8 characters"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password",
            placeholder="Re-enter your password"
        )

        if st.button(
            "Create Account",
            use_container_width=True
        ):

            if not all([
                new_username.strip(),
                new_email.strip(),
                new_password,
                confirm_password
            ]):

                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:

                st.error("Passwords do not match.")

            elif len(new_password) < 8:

                st.error(
                    "Password must contain at least 8 characters."
                )

            elif "@" not in new_email or "." not in new_email:

                st.error("Enter a valid email address.")

            else:

                success, message = register_user(
                    new_username.strip(),
                    new_email.strip(),
                    new_password
                )

                if success:

                    st.success(message)
                    st.info("You can now log in.")

                else:

                    st.error(message)


# =====================================================
# 7. CHECK LOGIN
# =====================================================

if not st.session_state.logged_in:

    authentication_page()

    st.stop()


current_user = st.session_state.user


# =====================================================
# 8. SIDEBAR NAVIGATION
# =====================================================

st.sidebar.markdown(
    """
    <div style="text-align:center; padding:15px 5px;">
        <div style="font-size:45px;">💧</div>
        <h2 style="color:white !important;">
            WaterTech
        </h2>
        <p style="color:#d8f5f5;">
            Smart Monitoring System
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.divider()

st.sidebar.success(
    f"Welcome, {current_user['username']}!"
)

st.sidebar.write(
    f"👤 Role: {current_user['role'].title()}"
)

st.sidebar.divider()

st.sidebar.caption("MAIN MENU")

if st.sidebar.button(
    "🔍 Prediction Screen",
    use_container_width=True
):

    st.session_state.page = "Prediction"
    st.rerun()


if st.sidebar.button(
    "📊 Analytics Dashboard",
    use_container_width=True
):

    st.session_state.page = "Dashboard"
    st.rerun()


if current_user["role"] == "admin":

    if st.sidebar.button(
        "👨‍💼 Admin Dashboard",
        use_container_width=True
    ):

        st.session_state.page = "Admin Dashboard"
        st.rerun()


st.sidebar.divider()

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.page = "Prediction"

    st.rerun()


st.sidebar.markdown(
    """
    <div style="
        text-align:center;
        padding-top:30px;
        color:#d8f5f5;
        font-size:12px;">
        💧 WaterTech Platform<br>
        Machine Learning System
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 9. LOAD MACHINE LEARNING MODEL
# =====================================================

@st.cache_resource
def load_model():

    model_path = "models/contamination_model.pkl"

    if not os.path.exists(model_path):

        raise FileNotFoundError(
            "Model file not found in the models folder."
        )

    return joblib.load(model_path)


try:

    package = load_model()

    model = package["model"]
    imputer = package["imputer"]
    scaler = package["scaler"]
    threshold = package["threshold"]

except Exception as e:

    st.error(f"Error loading model: {e}")
    st.stop()


# =====================================================
# 10. CONTAMINATION ALERT FUNCTION
# =====================================================

def generate_contamination_alert(
    predicted_class,
    unsafe_probability
):

    if predicted_class == 1:

        return (
            "No Alert",
            "No contamination alert was triggered by the model. "
            "This prediction does not certify that the water is safe."
        )

    if unsafe_probability >= 0.80:

        return (
            "Critical",
            "Avoid using this sample for drinking until its quality "
            "has been verified. Arrange laboratory testing."
        )

    elif unsafe_probability >= 0.60:

        return (
            "High",
            "Do not rely on this sample as drinking water until "
            "laboratory testing has been completed."
        )

    else:

        return (
            "Moderate",
            "The model has flagged this sample as potentially "
            "non-potable. Arrange laboratory testing."
        )


# =====================================================
# 11. WATER QUALITY INDEX CALCULATOR
# =====================================================

def calculate_wqi(parameters):

    reference_values = {
        "pH": 1.5,
        "Hardness": 200,
        "Solids": 500,
        "Chloramines": 4,
        "Sulfate": 200,
        "Conductivity": 1500,
        "Organic Carbon": 5,
        "Trihalomethanes": 80,
        "Turbidity": 5
    }

    quality_scores = {}
    weights = {}

    for parameter, reference_value in reference_values.items():

        measured_value = float(parameters[parameter])

        if parameter == "pH":

            quality_score = (
                abs(measured_value - 7.0) / reference_value
            ) * 100

        else:

            quality_score = (
                measured_value / reference_value
            ) * 100

        weights[parameter] = 1 / reference_value

        quality_scores[parameter] = quality_score

    numerator = sum(
        quality_scores[key] * weights[key]
        for key in reference_values
    )

    denominator = sum(weights.values())

    wqi = numerator / denominator

    if wqi <= 25:
        category = "Excellent"

    elif wqi <= 50:
        category = "Good"

    elif wqi <= 75:
        category = "Poor"

    elif wqi <= 100:
        category = "Very Poor"

    else:
        category = "Unsuitable"

    return round(wqi, 2), category


# =====================================================
# 12. PDF REPORT GENERATOR
# =====================================================

def generate_pdf_report(prediction):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#087E8B"),
        fontSize=18
    )

    story = []

    story.append(
        Paragraph(
            "SMART WATER QUALITY PREDICTION SYSTEM",
            title_style
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            f"<b>Report Date:</b> "
            f"{escape(str(prediction['Date and Time']))}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 15))

    rows = [
        ["Detail", "Value"],
        ["Water Source", prediction["Water Source"]],
        ["Location", prediction["Location"]],
        ["pH", prediction["pH"]],
        ["Hardness", prediction["Hardness"]],
        ["Solids", prediction["Solids"]],
        ["Chloramines", prediction["Chloramines"]],
        ["Sulfate", prediction["Sulfate"]],
        ["Conductivity", prediction["Conductivity"]],
        ["Organic Carbon", prediction["Organic Carbon"]],
        ["Trihalomethanes", prediction["Trihalomethanes"]],
        ["Turbidity", prediction["Turbidity"]],
        ["Prediction", prediction["Result"]],
        [
            "Class 0 Probability",
            f"{prediction['Class 0 Probability (%)']:.2f}%"
        ],
        ["Decision Threshold", prediction["Decision Threshold"]],
        ["Alert Severity", prediction["Alert Severity"]],
        ["WQI Score", prediction["WQI Score"]],
        ["WQI Category", prediction["WQI Category"]]
    ]

    # Escape values before adding them to the PDF table.

    safe_rows = [
        [
            escape(str(cell))
            for cell in row
        ]
        for row in rows
    ]

    table = Table(
        safe_rows,
        colWidths=[220, 260]
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#087E8B")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#EAF5F5")
                ]
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            )
        ])
    )

    story.append(table)

    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            "<b>Recommended Action:</b>",
            styles["Heading3"]
        )
    )

    story.append(
        Paragraph(
            escape(str(prediction["Recommended Action"])),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "<b>Important Disclaimer:</b> This is a machine learning "
            "screening prototype. The WQI and alert categories are "
            "project-defined calculations. This report is not a "
            "certified laboratory result or official water-safety "
            "assessment. Laboratory testing is required to confirm "
            "water quality.",
            styles["Normal"]
        )
    )

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================================
# 13. PREDICTION SCREEN
# =====================================================

if st.session_state.page == "Prediction":

    show_banner(
        "💧 Smart Water Quality Prediction",
        "Intelligent water analysis, contamination detection "
        "and water quality monitoring."
    )

    st.info(
        "This is an ML-based screening prototype, "
        "not a laboratory water-safety test."
    )

    st.subheader("📍 Water Source and Location")

    col1, col2 = st.columns(2)

    with col1:

        water_source = st.text_input(
            "Water Source Name",
            placeholder="Example: Borewell, River, Lake"
        )

    with col2:

        location = st.text_input(
            "Location",
            placeholder="Example: Coimbatore"
        )

    st.divider()

    st.subheader("🧪 Water Quality Parameters")

    st.caption(
        "Enter the nine water quality parameters below."
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        ph = st.number_input(
            "pH",
            0.0,
            14.0,
            7.0
        )

        hardness = st.number_input(
            "Hardness",
            0.0,
            500.0,
            196.0
        )

        solids = st.number_input(
            "Solids",
            0.0,
            100000.0,
            22000.0
        )

    with col2:

        chloramines = st.number_input(
            "Chloramines",
            0.0,
            20.0,
            7.0
        )

        sulfate = st.number_input(
            "Sulfate",
            0.0,
            1000.0,
            333.0
        )

        conductivity = st.number_input(
            "Conductivity",
            0.0,
            2000.0,
            425.0
        )

    with col3:

        organic_carbon = st.number_input(
            "Organic Carbon",
            0.0,
            50.0,
            14.0
        )

        trihalomethanes = st.number_input(
            "Trihalomethanes",
            0.0,
            200.0,
            66.0
        )

        turbidity = st.number_input(
            "Turbidity",
            0.0,
            10.0,
            4.0
        )

    st.divider()

    if st.button(
        "🔍 Predict Water Quality",
        type="primary",
        use_container_width=True
    ):

        if not water_source.strip():

            st.error(
                "Please enter the water source name."
            )

        elif not location.strip():

            st.error(
                "Please enter the location."
            )

        else:

            input_data = pd.DataFrame(
                [[
                    ph,
                    hardness,
                    solids,
                    chloramines,
                    sulfate,
                    conductivity,
                    organic_carbon,
                    trihalomethanes,
                    turbidity
                ]],
                columns=[
                    "ph",
                    "Hardness",
                    "Solids",
                    "Chloramines",
                    "Sulfate",
                    "Conductivity",
                    "Organic_carbon",
                    "Trihalomethanes",
                    "Turbidity"
                ]
            )

            input_imputed = imputer.transform(
                input_data
            )

            input_scaled = scaler.transform(
                input_imputed
            )

            probabilities = model.predict_proba(
                input_scaled
            )[0]

            class_0_index = list(
                model.classes_
            ).index(0)

            unsafe_probability = probabilities[
                class_0_index
            ]

            if unsafe_probability >= threshold:

                predicted_class = 0
                result = "Not Potable"

            else:

                predicted_class = 1
                result = "Potable"

            alert_severity, recommended_action = (
                generate_contamination_alert(
                    predicted_class,
                    unsafe_probability
                )
            )

            wqi_parameters = {
                "pH": ph,
                "Hardness": hardness,
                "Solids": solids,
                "Chloramines": chloramines,
                "Sulfate": sulfate,
                "Conductivity": conductivity,
                "Organic Carbon": organic_carbon,
                "Trihalomethanes": trihalomethanes,
                "Turbidity": turbidity
            }

            wqi_score, wqi_category = calculate_wqi(
                wqi_parameters
            )

            prediction_record = {

                "Prediction Number": (
                    len(st.session_state.prediction_history) + 1
                ),

                "Date and Time": datetime.now().strftime(
                    "%d-%m-%Y %I:%M:%S %p"
                ),

                "Water Source": water_source.strip(),

                "Location": location.strip(),

                "pH": ph,

                "Hardness": hardness,

                "Solids": solids,

                "Chloramines": chloramines,

                "Sulfate": sulfate,

                "Conductivity": conductivity,

                "Organic Carbon": organic_carbon,

                "Trihalomethanes": trihalomethanes,

                "Turbidity": turbidity,

                "Class 0 Probability (%)": round(
                    unsafe_probability * 100,
                    2
                ),

                "Decision Threshold": float(threshold),

                "Predicted Class": predicted_class,

                "Result": result,

                "Alert Severity": alert_severity,

                "Recommended Action": recommended_action,

                "WQI Score": wqi_score,

                "WQI Category": wqi_category
            }

            st.session_state.prediction_history.append(
                prediction_record
            )

            st.session_state.latest_prediction = (
                prediction_record
            )

            if predicted_class == 0:

                st.session_state.contamination_alert_history.append(
                    prediction_record.copy()
                )

            st.success(
                "Prediction completed successfully!"
            )

            st.rerun()

    # =================================================
    # LATEST PREDICTION
    # =================================================

    latest = st.session_state.latest_prediction

    if latest is not None:

        st.divider()

        st.subheader("📊 Latest Prediction Results")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Prediction Result",
            latest["Result"]
        )

        col2.metric(
            "Class 0 Probability",
            f"{latest['Class 0 Probability (%)']:.2f}%"
        )

        col3.metric(
            "Alert Severity",
            latest["Alert Severity"]
        )

        st.progress(
            latest["Class 0 Probability (%)"] / 100
        )

        col1, col2 = st.columns(2)

        with col1:

            st.markdown(
                f"**💧 Water Source:** {latest['Water Source']}"
            )

        with col2:

            st.markdown(
                f"**📍 Location:** {latest['Location']}"
            )

        if latest["Predicted Class"] == 0:

            st.error(
                f"⚠️ {latest['Alert Severity']} "
                "contamination alert"
            )

            st.warning(
                latest["Recommended Action"]
            )

        else:

            st.success(
                "Model Prediction: POTABLE (Class 1)"
            )

            st.info(
                "No contamination alert was triggered. "
                "This does not guarantee water safety."
            )

        st.warning(
            "Confirm water quality through appropriate laboratory testing."
        )

        st.divider()

        st.subheader("💧 Water Quality Index")

        col1, col2 = st.columns(2)

        col1.metric(
            "WQI Score",
            latest["WQI Score"]
        )

        col2.metric(
            "WQI Category",
            latest["WQI Category"]
        )

        st.caption(
            "This is a simplified project-defined WQI, "
            "not an official drinking-water certification."
        )

        st.divider()

        st.subheader("📄 PDF Prediction Report")

        pdf_data = generate_pdf_report(latest)

        st.download_button(
            "📥 Download PDF Report",
            data=pdf_data,
            file_name="water_quality_prediction_report.pdf",
            mime="application/pdf",
            use_container_width=True
        )


# =====================================================
# 14. DASHBOARD SCREEN
# =====================================================

elif st.session_state.page == "Dashboard":

    show_banner(
        "📊 Water Quality Analytics Dashboard",
        "Monitor predictions, contamination alerts, "
        "water quality trends and locations."
    )

    history = st.session_state.prediction_history

    if not history:

        st.info(
            "No prediction history available. "
            "Go to Prediction Screen and make your first prediction."
        )

    else:

        history_df = pd.DataFrame(history)

        total = len(history_df)

        potable = (
            history_df["Predicted Class"] == 1
        ).sum()

        not_potable = (
            history_df["Predicted Class"] == 0
        ).sum()

        locations_count = history_df["Location"].nunique()

        average_wqi = history_df["WQI Score"].mean()

        alert_count = not_potable

        # SUMMARY METRICS

        st.subheader("📈 Prediction Summary")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Predictions",
            total
        )

        col2.metric(
            "Potable Samples",
            int(potable)
        )

        col3.metric(
            "Not Potable Samples",
            int(not_potable)
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Locations",
            locations_count
        )

        col5.metric(
            "Contamination Alerts",
            int(alert_count)
        )

        col6.metric(
            "Average WQI",
            f"{average_wqi:.2f}"
        )

        st.divider()

        # PREDICTION DISTRIBUTION

        st.subheader("📊 Prediction Distribution")

        distribution = pd.DataFrame({
            "Category": [
                "Potable",
                "Not Potable"
            ],
            "Samples": [
                potable,
                not_potable
            ]
        })

        st.bar_chart(
            distribution.set_index("Category")
        )

        st.divider()

        # LOCATION FILTER

        st.subheader("📍 Location-Based Monitoring")

        available_locations = sorted(
            history_df["Location"].dropna().unique().tolist()
        )

        selected_location = st.selectbox(
            "Select Location",
            ["All Locations"] + available_locations
        )

        if selected_location == "All Locations":

            filtered_df = history_df.copy()

        else:

            filtered_df = history_df[
                history_df["Location"] == selected_location
            ].copy()

        st.write(
            f"Total predictions: {len(filtered_df)}"
        )

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # LOCATION COMPARISON

        st.subheader("📍 Location-Wise Comparison")

        location_comparison = pd.crosstab(
            history_df["Location"],
            history_df["Result"]
        )

        location_comparison = location_comparison.reindex(
            columns=[
                "Potable",
                "Not Potable"
            ],
            fill_value=0
        )

        st.bar_chart(location_comparison)

        st.divider()

        # CONTAMINATION ALERT HISTORY

        st.subheader("🚨 Contamination Alert History")

        if st.session_state.contamination_alert_history:

            alert_df = pd.DataFrame(
                st.session_state.contamination_alert_history
            )

            st.dataframe(
                alert_df[
                    [
                        "Prediction Number",
                        "Date and Time",
                        "Water Source",
                        "Location",
                        "Class 0 Probability (%)",
                        "Alert Severity",
                        "Recommended Action"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success(
                "No contamination alerts recorded."
            )

        st.divider()

        # WQI HISTORY

        st.subheader("💧 WQI History")

        wqi_history = history_df[
            [
                "Prediction Number",
                "Date and Time",
                "Water Source",
                "Location",
                "WQI Score",
                "WQI Category"
            ]
        ]

        st.dataframe(
            wqi_history,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("WQI Score Comparison")

        st.line_chart(
            history_df.set_index("Prediction Number")[
                ["WQI Score"]
            ]
        )

        st.divider()

        # FEATURE IMPORTANCE

        st.header("🤖 AI-Based Feature Importance")

        model_feature_names = [
            "ph",
            "Hardness",
            "Solids",
            "Chloramines",
            "Sulfate",
            "Conductivity",
            "Organic_carbon",
            "Trihalomethanes",
            "Turbidity"
        ]

        display_names = {
            "ph": "pH",
            "Hardness": "Hardness",
            "Solids": "Solids",
            "Chloramines": "Chloramines",
            "Sulfate": "Sulfate",
            "Conductivity": "Conductivity",
            "Organic_carbon": "Organic Carbon",
            "Trihalomethanes": "Trihalomethanes",
            "Turbidity": "Turbidity"
        }

        if hasattr(model, "feature_importances_"):

            scores = model.feature_importances_

            if len(scores) == len(model_feature_names):

                importance_df = pd.DataFrame({

                    "Parameter": [
                        display_names[name]
                        for name in model_feature_names
                    ],

                    "Importance Score": scores

                })

                importance_df = importance_df.sort_values(
                    "Importance Score",
                    ascending=False
                ).reset_index(drop=True)

                importance_df.insert(
                    0,
                    "Rank",
                    range(1, len(importance_df) + 1)
                )

                top_feature = importance_df.iloc[0]

                col1, col2 = st.columns(2)

                col1.metric(
                    "Top Parameter",
                    top_feature["Parameter"]
                )

                col2.metric(
                    "Importance Score",
                    f"{top_feature['Importance Score']:.4f}"
                )

                st.subheader("Feature Importance Chart")

                st.bar_chart(
                    importance_df.set_index("Parameter")[
                        ["Importance Score"]
                    ]
                )

                st.subheader("Feature Ranking")

                st.dataframe(
                    importance_df.style.format({
                        "Importance Score": "{:.4f}"
                    }),
                    use_container_width=True,
                    hide_index=True
                )

                st.info(
                    "Feature importance describes how the trained "
                    "model uses each parameter. It does not prove "
                    "that a parameter causes contamination."
                )

            else:

                st.error(
                    "Feature importance scores do not match "
                    "the nine input parameters."
                )

        else:

            st.warning(
                "The loaded model does not provide feature importance."
            )

        st.divider()

        # TREND ANALYSIS

        st.header("📈 Water Quality Trend Analysis")

        trend_df = history_df.copy()

        trend_df["Parsed Date"] = pd.to_datetime(
            trend_df["Date and Time"],
            format="%d-%m-%Y %I:%M:%S %p",
            errors="coerce"
        )

        trend_df = trend_df.dropna(
            subset=["Parsed Date"]
        )

        if not trend_df.empty:

            earliest_date = (
                trend_df["Parsed Date"].dt.date.min()
            )

            latest_date = (
                trend_df["Parsed Date"].dt.date.max()
            )

            col1, col2 = st.columns(2)

            with col1:

                start_date = st.date_input(
                    "Start Date",
                    value=earliest_date,
                    min_value=earliest_date,
                    max_value=latest_date,
                    key="trend_start"
                )

            with col2:

                end_date = st.date_input(
                    "End Date",
                    value=latest_date,
                    min_value=earliest_date,
                    max_value=latest_date,
                    key="trend_end"
                )

            if start_date > end_date:

                st.error(
                    "Start date cannot be later than end date."
                )

                trend_filtered = trend_df.iloc[0:0].copy()

            else:

                trend_filtered = trend_df[
                    (
                        trend_df["Parsed Date"].dt.date >= start_date
                    )
                    &
                    (
                        trend_df["Parsed Date"].dt.date <= end_date
                    )
                ].copy()

            trend_locations = [
                "All Locations"
            ] + sorted(
                trend_filtered["Location"].dropna().unique().tolist()
            )

            trend_location = st.selectbox(
                "Trend Analysis Location",
                trend_locations,
                key="trend_location"
            )

            if trend_location != "All Locations":

                trend_filtered = trend_filtered[
                    trend_filtered["Location"] == trend_location
                ].copy()

            if not trend_filtered.empty:

                trend_filtered["Prediction Date"] = (
                    trend_filtered["Parsed Date"].dt.date
                )

                st.subheader(
                    "Daily Potable and Not Potable Predictions"
                )

                daily_results = pd.crosstab(
                    trend_filtered["Prediction Date"],
                    trend_filtered["Result"]
                ).reindex(
                    columns=[
                        "Potable",
                        "Not Potable"
                    ],
                    fill_value=0
                )

                st.bar_chart(daily_results)

                st.subheader(
                    "Daily Average Contamination Probability"
                )

                daily_probability = (
                    trend_filtered.groupby("Prediction Date")[
                        "Class 0 Probability (%)"
                    ].mean().to_frame(
                        "Average Class 0 Probability (%)"
                    )
                )

                st.line_chart(daily_probability)

                st.subheader("Daily Average WQI")

                daily_wqi = (
                    trend_filtered.groupby("Prediction Date")[
                        "WQI Score"
                    ].mean().to_frame(
                        "Average WQI Score"
                    )
                )

                st.line_chart(daily_wqi)

                st.subheader("Selected Period Summary")

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Samples",
                    len(trend_filtered)
                )

                col2.metric(
                    "Not Potable",
                    int(
                        (
                            trend_filtered["Predicted Class"] == 0
                        ).sum()
                    )
                )

                col3.metric(
                    "Average Class 0 Probability",
                    f"{trend_filtered['Class 0 Probability (%)'].mean():.2f}%"
                )

                col4.metric(
                    "Average WQI",
                    f"{trend_filtered['WQI Score'].mean():.2f}"
                )

            else:

                st.info(
                    "No predictions available for the selected filters."
                )

        else:

            st.info(
                "No valid prediction dates available."
            )

        st.divider()

        # COMPLETE HISTORY

        st.subheader("📋 Complete Prediction History")

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # PROBABILITY ANALYSIS

        st.subheader("📉 Prediction Probability Analysis")

        st.line_chart(
            history_df.set_index("Prediction Number")[
                ["Class 0 Probability (%)"]
            ]
        )

        st.divider()

        # CSV DOWNLOAD

        st.subheader("📥 Download Prediction History")

        csv_data = history_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download CSV History",
            data=csv_data,
            file_name="water_quality_predictions.csv",
            mime="text/csv",
            use_container_width=True
        )

        st.divider()

        # CLEAR HISTORY

        if st.button(
            "🗑️ Clear Prediction History",
            type="secondary"
        ):

            st.session_state.prediction_history = []

            st.session_state.latest_prediction = None

            st.session_state.contamination_alert_history = []

            st.rerun()

    st.caption(
        "Dashboard data is currently stored in the active "
        "Streamlit session. It is not permanent database storage."
    )


# =====================================================
# 15. ADMIN DASHBOARD
# =====================================================

elif st.session_state.page == "Admin Dashboard":

    if current_user["role"] != "admin":

        st.error(
            "You do not have permission to access this page."
        )

    else:

        show_banner(
            "👨‍💼 Administrator Dashboard",
            "Manage registered users and monitor system activity."
        )

        users = get_all_users()

        total_users = len(users)

        admin_count = sum(
            1 for user in users
            if user[3] == "admin"
        )

        normal_users = total_users - admin_count

        st.subheader("📊 Registered User Statistics")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Users",
            total_users
        )

        col2.metric(
            "Normal Users",
            normal_users
        )

        col3.metric(
            "Administrators",
            admin_count
        )

        st.divider()

        st.subheader("👥 Registered User Details")

        if users:

            users_df = pd.DataFrame(
                users,
                columns=[
                    "User ID",
                    "Username",
                    "Email",
                    "Role",
                    "Registration Date"
                ]
            )

            st.dataframe(
                users_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "No registered users available."
            )

        st.divider()

        st.subheader("📈 Prediction Summary")

        history = st.session_state.prediction_history

        col1, col2 = st.columns(2)

        col1.metric(
            "Predictions in This Session",
            len(history)
        )

        col2.metric(
            "Contamination Alerts in This Session",
            len(st.session_state.contamination_alert_history)
        )

        st.info(
            "These prediction counts represent the current "
            "Streamlit session, not all users' permanent records."
        )


# =====================================================
# 16. FOOTER
# =====================================================

st.markdown("""
<div class="water-footer">
    💧 <b>Smart Water Quality Prediction and
    Contamination Alert System</b>
    <br><br>
    Machine Learning Based Water Monitoring Platform
    <br>
    Intelligent Analysis | Contamination Detection | Water Quality Monitoring
</div>
""", unsafe_allow_html=True)
