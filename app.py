import streamlit as st
import math

# --- Safety Standards & Default Values ---
DEFAULT_LIMITS = {
    "SENSOR_CW": 0.15 * 1e-3,      # 0.15 mW/cm^2 -> W/cm^2
    "SENSOR_PULSE": 1.0 * 1e-6,    # 1.0 uJ/cm^2 -> J/cm^2
    "OPTICS_IRRAD": 2.0 * 1e6,     # 2 MW/cm^2 -> W/cm^2
    "OPTICS_FLUENCE": 50.0         # 50 J/cm^2
}

st.set_page_config(page_title="BeamSquared Safety Tool", layout="wide")

# --- UI Header ---
st.title("🛡️ BeamSquared® Safety & Diagnostic Tool")
st.markdown("### Professional Laser Safety Assessment for M² Measurement Systems")
st.markdown("---")

# --- Sidebar: User Inputs ---
with st.sidebar:
    st.header("1. Laser Source Parameters")
    wl_nm = st.number_input("Wavelength (nm)", value=1064.0, help="Laser wavelength in nanometers.")
    m2 = st.number_input("M² Factor", value=1.1, min_value=1.0, help="Beam quality factor (Ideal Gaussian = 1.0).")
    mode = st.selectbox("Operation Mode", ["CW", "Pulsed"])
    
    if mode == "Pulsed":
        p_avg = st.number_input("Average Power (W)", value=1.0)
        rep = st.number_input("Repetition Rate (Hz)", value=10000.0)
        p_width = st.number_input("Pulse Width (ns)", value=10.0)
        # Intermediate Calculations
        p_energy = p_avg / rep
        p_peak = p_energy / (p_width * 1e-9)
    else:
        p_avg = st.number_input("Power (W)", value=1.0)

    st.header("2. Optical Path Configuration")
    d_in = st.number_input("Input Beam Diameter (mm, @1/e²)", value=3.0)
    
    calc_method = st.radio("Waist Determination", ["Calculate from Lens", "Manual Waist Entry"])
    if calc_method == "Calculate from Lens":
        f_mm = st.number_input("Lens Focal Length (mm)", value=400.0)
        # Formula: d0 = (4 * lambda * f * M2) / (pi * D)
        wl_mm = wl_nm * 1e-6
        d_waist_mm = (4 * wl_mm * f_mm * m2) / (math.pi * d_in)
    else:
        d_waist_um = st.number_input("Manual Waist Diameter (μm)", value=200.0)
        d_waist_mm = d_waist_um / 1000.0

    st.header("3. Safety Thresholds")
    with st.expander("Custom Damage Limits"):
        lim_opt_i = st.number_input("Optics Irradiance Limit (W/cm²)", value=DEFAULT_LIMITS["OPTICS_IRRAD"], format="%.1e")
        lim_opt_f = st.number_input("Optics Fluence Limit (J/cm²)", value=DEFAULT_LIMITS["OPTICS_FLUENCE"])
        lim_sen_cw = st.number_input("Sensor CW Limit (W/cm²)", value=DEFAULT_LIMITS["SENSOR_CW"], format="%.2e")
        lim_sen_p = st.number_input("Sensor Pulse Limit (J/cm²)", value=DEFAULT_LIMITS["SENSOR_PULSE"], format="%.2e")

# --- Calculation Logic ---
# Convert diameters to area (cm^2)
area_in = math.pi * (d_in / 10 / 2)**2
area_waist = math.pi * (d_waist_mm / 10 / 2)**2

# --- Main Dashboard ---
tab1, tab2 = st.tabs(["🚀 Diagnostic Dashboard", "📖 Theory & Calculations"])

with tab1:
    # Summary Metrics
    st.subheader("System Performance Summary")
    sm1, sm2, sm3 = st.columns(3)
    sm1.metric("Calculated Waist (d₀)", f"{d_waist_mm * 1000:.1f} μm")
    if mode == "Pulsed":
        sm2.metric("Pulse Energy", f"{p_energy * 1e6:.2f} μJ")
        sm3.metric("Peak Power", f"{p_peak / 1e3:.2f} kW")
    else:
        sm2.metric("Input Area", f"{area_in:.2e} cm²")
        sm3.metric("Waist Area", f"{area_waist:.2e} cm²")

    st.divider()

    # Sectional Analysis
    col_left, col_right = st.columns(2)

    # 1. Input Port Analysis (Optics Protection)
    with col_left:
        st.subheader("📍 Phase 1: Input Port (Optics)")
        st.markdown("**Location:** Before the internal focusing lens")
        
        if mode == "Pulsed":
            in_irrad = p_peak / area_in
            in_fluence = p_energy / area_in
            st.write(f"- Peak Irradiance: `{in_irrad:.2e} W/cm²` (Limit: `{lim_opt_i:.1e}`)")
            st.write(f"- Fluence: `{in_fluence:.2f} J/cm²` (Limit: `{lim_opt_f:.1f}`)")
            
            danger = in_irrad > lim_opt_i or in_fluence > lim_opt_f
            current_val = max(in_irrad/lim_opt_i, in_fluence/lim_opt_f)
        else:
            in_irrad = p_avg / area_in
            st.write(f"- Irradiance: `{in_irrad:.2e} W/cm²` (Limit: `{lim_opt_i:.1e}`)")
            danger = in_irrad > lim_opt_i
            current_val = in_irrad/lim_opt_i

        if danger:
            ext_nd = math.log10(current_val)
            st.error(f"❌ **STATUS: DANGER**\n\nInput optics at risk! External attenuation of **ND {ext_nd:.1f}** is required.")
        else:
            st.success("✅ **STATUS: SAFE**\n\nInput optics are within safety limits.")

    # 2. Waist Analysis (Sensor Protection)
    with col_right:
        st.subheader("📍 Phase 2: Waist / Focus (Sensor)")
        st.markdown("**Location:** At the focal point on the CCD/InGaAs sensor")
        
        if mode == "Pulsed":
            w_density = p_energy / area_waist
            w_limit = lim_sen_p
            w_unit = "J/cm²"
        else:
            w_density = p_avg / area_waist
            w_limit = lim_sen_cw
            w_unit = "W/cm²"

        st.write(f"- Calculated Density: `{w_density:.2e} {w_unit}`")
        st.write(f"- Sensor Threshold: `{w_limit:.2e} {w_unit}`")

        if w_density > w_limit:
            needed_nd = math.log10(w_density / w_limit)
            st.error(f"❌ **STATUS: DANGER**\n\nSensor damage risk! Add **ND {needed_nd:.1f}** internal/external filter.")
        else:
            st.success("✅ **STATUS: SAFE**\n\nSensor is safe at waist position.")

with tab2:
    st.header("Technical Background & Step-by-Step Logic")
    
    
    
    st.subheader("1. Beam Propagation Formula")
    st.markdown("The focused waist diameter ($d_0$) is calculated based on Gaussian beam propagation theory:")
    st.latex(rf"d_{{waist}} = \frac{{4 \lambda f M^2}}{{\pi D_{{in}}}} = \frac{{4 \cdot {wl_nm}nm \cdot {f_mm if calc_method == 'Calculate from Lens' else 'f'}mm \cdot {m2}}}{{\pi \cdot {d_in}mm}} = {d_waist_mm*1000:.1f} \mu m")
    
    st.subheader("2. Power Density Calculation")
    st.markdown("The area at the waist is determined by:")
    st.latex(rf"Area_{{waist}} = \pi \cdot \left(\frac{{d_{{waist}}}}{{2}}\right)^2 = {area_waist:.2e} cm^2")
    
    st.subheader("3. Attenuation Required (ND Filter)")
    st.markdown("If the density exceeds the damage threshold, the required Neutral Density (ND) value is calculated as follows:")
    st.latex(r"ND = \log_{10}\left(\frac{Calculated\ Density}{Damage\ Limit}\right)")
    
    if mode == "Pulsed":
        st.info("Note: For pulsed lasers, safety is assessed by both peak power density (for optics) and energy density (for the sensor).")
    
    st.warning("Disclaimer: This tool provides theoretical estimates. Always start with maximum attenuation and gradually decrease it while monitoring the signal to prevent hardware damage.")