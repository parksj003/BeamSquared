import streamlit as st
import math

# --- Safety Standards & Default Values ---
# User provided defaults: 
# Optics: 2 MW/cm^2 (CW/Pulse Peak), 50 J/cm^2 (Fluence)
# Sensor: 0.15 mW/cm^2 (CW), 1.0 uJ/cm^2 (Pulse)

DEFAULT_LIMITS = {
    "SENSOR_CW": 0.15 * 1e-3,      # 0.15 mW/cm^2 -> W/cm^2
    "SENSOR_PULSE": 1.0 * 1e-6,    # 1.0 uJ/cm^2 -> J/cm^2
    "OPTICS_CW_AVG": 2.0 * 1e6,    # 2 MW/cm^2 (CW Avg Limit)
    "OPTICS_PULSE_PEAK": 2.0 * 1e6,# 2 MW/cm^2 (Pulse Peak Limit)
    "OPTICS_FLUENCE": 50.0         # 50 J/cm^2
}

st.set_page_config(page_title="BeamSquared Safety Tool", layout="wide")

# --- UI Header ---
st.title("🛡️ BeamSquared® Safety & Diagnostic Tool")
st.markdown("### Professional Laser Safety Assessment for M² Measurement Systems")
st.markdown("This tool calculates power/energy densities at the **Input Port** (Optics protection) and **Focal Point** (Sensor protection).")
st.divider()

# --- Sidebar: User Inputs ---
with st.sidebar:
    st.header("1. Laser Source Parameters")
    wl_nm = st.number_input("Wavelength (nm)", value=1064.0, step=1.0, help="Laser wavelength")
    m2 = st.number_input("M² Factor", value=1.1, min_value=1.0, step=0.1, help="Beam Quality Factor")
    mode = st.selectbox("Operation Mode", ["CW", "Pulsed"])
    
    # Mode specific inputs
    if mode == "Pulsed":
        p_avg = st.number_input("Average Power (W)", value=1.0, min_value=0.0, step=0.1)
        rep = st.number_input("Repetition Rate (Hz)", value=10000.0, min_value=0.1, step=100.0)
        p_width = st.number_input("Pulse Width (ns)", value=10.0, min_value=0.001, step=1.0)
        
        # Physics Calculations
        if rep > 0:
            p_energy = p_avg / rep # Joules
        else:
            p_energy = 0
            
        if p_width > 0:
            p_peak = p_energy / (p_width * 1e-9) # Watts
        else:
            p_peak = 0
    else:
        p_avg = st.number_input("CW Power (W)", value=1.0, min_value=0.0, step=0.1)

    st.header("2. Optical Path Configuration")
    d_in = st.number_input("Input Beam Diameter (mm, @1/e²)", value=3.0, min_value=0.1, step=0.1)
    
    calc_method = st.radio("Waist Determination", ["Calculate from Lens", "Manual Waist Entry"])
    if calc_method == "Calculate from Lens":
        f_mm = st.number_input("Lens Focal Length (mm)", value=400.0, min_value=1.0, step=10.0)
        # Formula: d0 = (4 * lambda * f * M2) / (pi * D)
        wl_mm = wl_nm * 1e-6
        if d_in > 0:
            d_waist_mm = (4 * wl_mm * f_mm * m2) / (math.pi * d_in)
        else:
            d_waist_mm = 0
    else:
        d_waist_um = st.number_input("Manual Waist Diameter (μm)", value=200.0, min_value=1.0, step=10.0)
        d_waist_mm = d_waist_um / 1000.0

    st.header("3. Safety Thresholds")
    st.markdown("Adjust these limits based on your specific optics/sensor manual.")
    
    # [수정됨] step 파라미터 추가로 +/- 버튼 활성화
    with st.expander("Edit Damage Limits", expanded=False):
        st.subheader("Input Optics Limits")
        
        # CW Limit (단위 100,000 W/cm^2)
        lim_opt_cw = st.number_input(
            "Max CW Irradiance (W/cm²)", 
            value=DEFAULT_LIMITS["OPTICS_CW_AVG"], 
            format="%.1e",
            step=1.0e5 
        )
        
        # Peak Limit (단위 100,000 W/cm^2)
        lim_opt_peak = st.number_input(
            "Max Pulse Peak Irradiance (W/cm²)", 
            value=DEFAULT_LIMITS["OPTICS_PULSE_PEAK"], 
            format="%.1e",
            step=1.0e5
        )
        
        # Fluence Limit (단위 1.0 J/cm^2)
        lim_opt_f = st.number_input(
            "Max Pulse Fluence (J/cm²)", 
            value=DEFAULT_LIMITS["OPTICS_FLUENCE"],
            step=1.0
        )
        
        st.subheader("Sensor Limits (at Waist)")
        # Sensor CW (단위 1e-5 W/cm^2)
        lim_sen_cw = st.number_input(
            "Sensor CW Limit (W/cm²)", 
            value=DEFAULT_LIMITS["SENSOR_CW"], 
            format="%.2e",
            step=1.0e-5
        )
        
        # Sensor Pulse (단위 1e-7 J/cm^2)
        lim_sen_p = st.number_input(
            "Sensor Pulse Limit (J/cm²)", 
            value=DEFAULT_LIMITS["SENSOR_PULSE"], 
            format="%.2e",
            step=1.0e-7
        )

# --- Logic: Area Calculation ---
# Area = pi * r^2 = pi * (d/2)^2
# Convert diameters (mm) to Area (cm^2)
if d_in > 0:
    area_in = math.pi * ((d_in / 10) / 2)**2
else:
    area_in = 1e-9 # Avoid div by zero

if d_waist_mm > 0:
    area_waist = math.pi * ((d_waist_mm / 10) / 2)**2
else:
    area_waist = 1e-9

# --- Main Dashboard ---
tab1, tab2 = st.tabs(["🚀 Diagnostic Dashboard", "📖 Theory & Logic"])

with tab1:
    # 1. Metrics Overview
    st.subheader("System Metrics")
    m1, m2, m3 = st.columns(3)
    m1.metric("Waist Diameter (d₀)", f"{d_waist_mm * 1000:.1f} μm")
    
    if mode == "Pulsed":
        m2.metric("Pulse Energy", f"{p_energy * 1e6:.2f} μJ")
        m3.metric("Peak Power", f"{p_peak / 1e3:.2f} kW")
    else:
        m2.metric("Input Area", f"{area_in:.2e} cm²")
        m3.metric("Waist Area", f"{area_waist:.2e} cm²")

    st.divider()

    # 2. Sectional Safety Analysis
    col_in, col_waist = st.columns(2)

    # --- Phase 1: Input Port Analysis ---
    with col_in:
        st.subheader("📍 Phase 1: Input Port (Optics)")
        st.markdown("**Check:** Is the beam entering the device safe for internal mirrors/filters?")
        
        if mode == "Pulsed":
            # Pulsed Mode: Check Peak Irradiance AND Fluence
            in_peak_irrad = p_peak / area_in
            in_fluence = p_energy / area_in
            
            st.write(f"- Peak Irradiance: `{in_peak_irrad:.2e} W/cm²`")
            st.caption(f"(Limit: {lim_opt_peak:.1e} W/cm²)")
            
            st.write(f"- Fluence: `{in_fluence:.2f} J/cm²`")
            st.caption(f"(Limit: {lim_opt_f:.1f} J/cm²)")
            
            # Logic Check
            fail_peak = in_peak_irrad > lim_opt_peak
            fail_fluence = in_fluence > lim_opt_f
            
            if fail_peak or fail_fluence:
                st.error("❌ **DANGER**: Input beam exceeds optics limits!")
                if fail_peak:
                    st.write(f"-> Peak Power is too high ({(in_peak_irrad/lim_opt_peak):.1f}x)")
                if fail_fluence:
                    st.write(f"-> Pulse Energy is too high ({(in_fluence/lim_opt_f):.1f}x)")
                
                # ND Calc (Max of both)
                req_nd = math.log10(max(in_peak_irrad/lim_opt_peak, in_fluence/lim_opt_f))
                st.warning(f"⚠️ Action: Apply External **ND {req_nd:.1f}**")
            else:
                st.success("✅ **SAFE**: Input beam is within limits.")
                
        else:
            # CW Mode: Check Average Irradiance
            in_cw_irrad = p_avg / area_in
            
            st.write(f"- Irradiance: `{in_cw_irrad:.2e} W/cm²`")
            st.caption(f"(Limit: {lim_opt_cw:.1e} W/cm²)")
            
            if in_cw_irrad > lim_opt_cw:
                req_nd = math.log10(in_cw_irrad / lim_opt_cw)
                st.error(f"❌ **DANGER**: Input power density too high ({(in_cw_irrad/lim_opt_cw):.1f}x)")
                st.warning(f"⚠️ Action: Apply External **ND {req_nd:.1f}**")
            else:
                st.success("✅ **SAFE**: Input beam is within limits.")

    # --- Phase 2: Waist Analysis ---
    with col_waist:
        st.subheader("📍 Phase 2: Waist (Sensor)")
        st.markdown("**Check:** Is the focused beam safe for the CCD/InGaAs sensor?")
        
        if mode == "Pulsed":
            # Pulsed Sensor Check (Energy Density)
            w_density = p_energy / area_waist
            w_limit = lim_sen_p
            unit = "J/cm²"
            type_label = "Fluence"
        else:
            # CW Sensor Check (Power Density)
            w_density = p_avg / area_waist
            w_limit = lim_sen_cw
            unit = "W/cm²"
            type_label = "Irradiance"

        st.write(f"- {type_label}: `{w_density:.2e} {unit}`")
        st.caption(f"(Limit: {w_limit:.2e} {unit})")

        if w_density > w_limit:
            req_nd = math.log10(w_density / w_limit)
            st.error(f"❌ **DANGER**: Sensor damage risk ({(w_density/w_limit):.1f}x)")
            st.warning(f"⚠️ Action: Add **ND {req_nd:.1f}** (Internal/External)")
        else:
            st.success("✅ **SAFE**: Sensor is safe.")

with tab2:
    st.header("Technical Background & Step-by-Step Logic")
    
    st.subheader("1. Waist Diameter Calculation")
    st.latex(rf"d_{{waist}} = \frac{{4 \cdot \lambda \cdot f \cdot M^2}}{{\pi \cdot D_{{in}}}}")
    st.markdown(f"Using: $\lambda$ = {wl_nm} nm, $f$ = {f_mm if calc_method == 'Calculate from Lens' else 'N/A'} mm, $D_{{in}}$ = {d_in} mm")
    
    st.subheader("2. Area Calculation")
    st.latex(r"Area = \pi \cdot \left(\frac{Diameter}{2}\right)^2")
    st.write(f"- Input Area: {area_in:.2e} cm²")
    st.write(f"- Waist Area: {area_waist:.2e} cm²")

    st.subheader("3. Peak Irradiance Calculation (Pulsed Mode)")
    st.markdown("To calculate **Peak Irradiance** (or Peak Power Density), we first determine the Peak Power of a single pulse:")
    
    st.latex(r"P_{peak} [W] = \frac{E_{pulse} [J]}{\tau_{width} [s]}")
    st.markdown("Then divide by the beam area:")
    st.latex(r"I_{peak} [W/cm^2] = \frac{P_{peak}}{Area [cm^2]}")
    
    if mode == "Pulsed":
        st.info(f"Current Calculation: {p_peak:.1e} W / {area_in:.2e} cm² = **{p_peak/area_in:.2e} W/cm²**")

    st.subheader("4. Safety Threshold Logic")
    st.markdown("""
    **Input Optics Protection:**
    - **CW Mode:** Compare Average Irradiance vs `Optics CW Limit`.
    - **Pulsed Mode:** Compare Peak Irradiance vs `Optics Peak Limit` **AND** Fluence vs `Optics Fluence Limit`.
    
    **Sensor Protection:**
    - **CW Mode:** Compare Average Irradiance at Waist vs `Sensor CW Limit`.
    - **Pulsed Mode:** Compare Fluence at Waist vs `Sensor Pulse Limit`.
    """)
