"""TSUNAMI-0: Physical Model, Numerical Method & Open-Source Solver Registry.

Documents all 13 required scientific methods and tsunami simulation frameworks
with inputs, physical assumptions, application domains, numerical stability requirements,
licenses, Turkiye validation requirements, hardware requirements, and TSUNAMI-0 status.
Zero wave simulations are executed in TSUNAMI-0.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TsunamiMethodDefinition(_StrictModel):
    method_id: str
    display_name: str
    category: Literal[
        "SOURCE_DEFORMATION",
        "WAVE_PROPAGATION_EQUATIONS",
        "TRAVEL_TIME_APPROXIMATION",
        "NUMERICAL_DISCRETIZATION",
        "OPEN_SOURCE_SOLVER_FRAMEWORK",
    ]
    primary_literature: str
    reference_url_or_doi: str
    required_inputs: tuple[str, ...]
    physical_assumptions: str
    application_domains: str
    numerical_stability_requirements: str
    software_license_and_availability: str
    turkiye_validation_requirements: str
    hardware_requirements: str
    implementation_status: Literal[
        "DESIGN_ONLY_TS0_NOT_EXECUTED",
        "EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED",
    ] = "DESIGN_ONLY_TS0_NOT_EXECUTED"
    turkiye_calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    official_warning_allowed: Literal[False] = False
    early_warning_substitution_prohibited: Literal[True] = True


TSUNAMI_METHOD_REGISTRY: tuple[TsunamiMethodDefinition, ...] = (
    TsunamiMethodDefinition(
        method_id="okada_elastic_dislocation",
        display_name="Okada Elastic Dislocation Model (1985 / 1992)",
        category="SOURCE_DEFORMATION",
        primary_literature="Okada (1985), BSSA 75(4):1135-1154; Okada (1992), BSSA 82(2):1018-1040",
        reference_url_or_doi="https://doi.org/10.1785/BSSA0750041135",
        required_inputs=(
            "fault_strike_deg",
            "fault_dip_deg",
            "fault_rake_deg",
            "fault_length_km",
            "fault_width_km",
            "fault_slip_m",
            "hypocentral_depth_km",
            "Poisson ratio (typically 0.25)",
        ),
        physical_assumptions=(
            "Homogeneous, isotropic, linear elastic half-space; planar rectangular fault(s); "
            "instantaneous static coseismic rupture."
        ),
        application_domains=(
            "Coseismic vertical and horizontal seafloor deformation for submarine earthquakes "
            "in Marmara, Aegean, Hellenic Arc, and Cyprus Arc."
        ),
        numerical_stability_requirements=(
            "Analytical closed-form expressions; singular-limit guards required when dip=90 deg "
            "or evaluation point coincides with fault edges/corners."
        ),
        software_license_and_availability=(
            "Published analytical equations; open-source implementations available in Python/C/Fortran "
            "(e.g., Clawpack/GeoClaw dtopotools BSD-3-Clause, okada_wrapper MIT)."
        ),
        turkiye_validation_requirements=(
            "Verify against 2020 Samos-Izmir (Mw 7.0) and 2017 Bodrum-Kos (Mw 6.6) coseismic GNSS/InSAR "
            "and finite-fault inversions; cannot model submarine landslides alone."
        ),
        hardware_requirements="CPU-only, < 100 MiB RAM, sub-second to seconds per fault grid.",
    ),
    TsunamiMethodDefinition(
        method_id="seafloor_deformation_composite",
        display_name="Composite Seafloor Deformation (Coseismic + Tanioka-Satake Horizontal Slope Term)",
        category="SOURCE_DEFORMATION",
        primary_literature="Tanioka & Satake (1996), GRL 23(8):861-864",
        reference_url_or_doi="https://doi.org/10.1029/96GL00736",
        required_inputs=(
            "vertical_seabed_displacement_m",
            "horizontal_seabed_displacement_m",
            "bathymetric_slope_deg",
            "seafloor_elevation_m",
        ),
        physical_assumptions=(
            "Adds vertical water uplift u_h * grad(H) caused by horizontal coseismic motion of "
            "steep bathymetric slopes (important in North Anatolian Fault Marmara basins)."
        ),
        application_domains=(
            "Steep submarine canyon/basin margins (Cinarcik, Central, Tekirdag basins in Marmara; "
            "Hellenic Trench)."
        ),
        numerical_stability_requirements=(
            "Requires artifact-free bathymetric gradients; noisy bathymetry causes spurious spikes."
        ),
        software_license_and_availability="Open analytical formulation; implementable in standard NumPy/SciPy.",
        turkiye_validation_requirements=(
            "Sensitivity testing on Marmara Sea strike-slip/oblique faults where vertical Okada term "
            "is small but basin wall slopes are steep."
        ),
        hardware_requirements="CPU-only, < 256 MiB RAM.",
    ),
    TsunamiMethodDefinition(
        method_id="initial_sea_surface_displacement_kajiura",
        display_name="Initial Sea Surface Displacement & Kajiura (1963) Hydrodynamic Filtering",
        category="SOURCE_DEFORMATION",
        primary_literature="Kajiura (1963), Bull. Earthq. Res. Inst. 41:535-571; Glimsdal et al. (2013)",
        reference_url_or_doi="https://doi.org/10.5194/nhess-13-1507-2013",
        required_inputs=(
            "vertical_seabed_displacement_m",
            "water_depth_m",
        ),
        physical_assumptions=(
            "Incompressible inviscid water column acts as a low-pass filter (1 / cosh(k*H)) attenuating "
            "short-wavelength seafloor deformation components relative to water depth H."
        ),
        application_domains=(
            "Translating seabed deformation to realistic initial sea surface elevation eta(x,y,0) "
            "especially in deep basins (>1,000 m, e.g., Marmara troughs, Eastern Mediterranean, Black Sea)."
        ),
        numerical_stability_requirements=(
            "2D FFT or spatial convolution requires zero-padding to avoid wrap-around artifacts; "
            "water depth H must be positive."
        ),
        software_license_and_availability="Standard open mathematical filter; available in research codes.",
        turkiye_validation_requirements=(
            "Compare filtered vs unfiltered initial conditions for 2020 Samos and deep Marmara scenarios."
        ),
        hardware_requirements="CPU-only, < 512 MiB RAM.",
    ),
    TsunamiMethodDefinition(
        method_id="linear_shallow_water_equations",
        display_name="Linear Shallow Water Equations (LSWE)",
        category="WAVE_PROPAGATION_EQUATIONS",
        primary_literature="Pedlosky (1987); Satake (2002); IOC Manual & Guides No. 35",
        reference_url_or_doi="https://unesdoc.unesco.org/ark:/48223/pf0000122367",
        required_inputs=(
            "sea_surface_displacement_m",
            "water_depth_m",
            "bathymetry grid",
        ),
        physical_assumptions=(
            "Long-wave approximation (wavelength >> water depth H) and small amplitude (eta << H); "
            "neglects nonlinear advection, bottom friction, and frequency dispersion."
        ),
        application_domains=(
            "Deep-ocean and open-basin tsunami propagation; NOT valid for nearshore shoaling, "
            "harbor resonance with strong currents, or overland inundation."
        ),
        numerical_stability_requirements=(
            "Strict CFL condition: dt <= dx / sqrt(2 * g * H_max) in 2D explicit schemes."
        ),
        software_license_and_availability="Open PDE system; baseline in COMCOT/MOST/GeoClaw.",
        turkiye_validation_requirements=(
            "Open-basin propagation benchmark against 2017 Bodrum-Kos and 2020 Samos deep-water/offshore gauges."
        ),
        hardware_requirements="CPU-only for coarse regional grids (2-8 GiB RAM).",
    ),
    TsunamiMethodDefinition(
        method_id="nonlinear_shallow_water_equations",
        display_name="Nonlinear Shallow Water Equations (NLSWE)",
        category="WAVE_PROPAGATION_EQUATIONS",
        primary_literature="Liu et al. (1998) COMCOT; LeVeque et al. (2011) Acta Numerica",
        reference_url_or_doi="https://doi.org/10.1017/S0962492911000043",
        required_inputs=(
            "sea_surface_displacement_m",
            "water_depth_m",
            "coastal_elevation_m",
            "surface_roughness_manning_n",
        ),
        physical_assumptions=(
            "Retains nonlinear advection and quadratic Manning bottom friction while maintaining "
            "hydrostatic pressure assumption; omits Boussinesq frequency dispersion (which matters "
            "for steep submarine landslides and long-distance propagation)."
        ),
        application_domains=(
            "Nearshore shoaling, coastal amplification, harbor oscillation, and overland inundation "
            "depth/velocity modeling on high-resolution coastal grids."
        ),
        numerical_stability_requirements=(
            "Strict CFL condition including flow speed (|u| + sqrt(g*h)); shock-capturing or TVD "
            "schemes required for bores; robust dry-bed/wetting-drying treatment mandatory."
        ),
        software_license_and_availability="Open PDE system; implemented in GeoClaw, COMCOT, TsunAWI, MOST.",
        turkiye_validation_requirements=(
            "NTHMP analytical/laboratory benchmarks plus 2020 Samos-Sigacik/Seferihisar and 2017 Bodrum "
            "field run-up and inundation surveys (Dogan et al. 2021; Yalciner et al. 2017)."
        ),
        hardware_requirements="Multi-core CPU or GPU; 4-32+ GiB RAM for nested coastal inundation grids.",
    ),
    TsunamiMethodDefinition(
        method_id="bathymetry_travel_time_approximation",
        display_name="Bathymetry-Based Wave Travel Time Approximation (Huygens / Fast Marching c = sqrt(gH))",
        category="TRAVEL_TIME_APPROXIMATION",
        primary_literature="Wessel (2009), TTT; Shokin et al. (1987); Huygens principle in shallow water",
        reference_url_or_doi="https://doi.org/10.1016/j.cageo.2008.08.012",
        required_inputs=("water_depth_m", "source point or polygon"),
        physical_assumptions=(
            "Kinematic ray/front tracking using linear shallow-water phase speed c = sqrt(g * H); "
            "provides NO wave amplitude, NO run-up, NO inundation, and ignores nonlinear/dispersive effects."
        ),
        application_domains=(
            "Exploratory first-order kinematic travel-time contour research ONLY. MUST NEVER be "
            "presented as actual coastal arrival time prediction or operational early warning."
        ),
        numerical_stability_requirements=(
            "Minimum depth clamp (e.g., H >= 1 m) required to prevent zero-speed singularities; "
            "grid resolution affects coastal strait refraction (Bosphorus/Dardanelles)."
        ),
        software_license_and_availability="Open kinematic Eikonal/Fast-Marching algorithms.",
        turkiye_validation_requirements=(
            "Compare kinematic travel time against 2020 Samos and 2017 Bodrum tide-gauge first-arrival "
            "timestamps; explicitly quantify error in narrow Aegean island channels."
        ),
        hardware_requirements="CPU-only, < 512 MiB RAM, seconds per regional grid.",
    ),
    TsunamiMethodDefinition(
        method_id="finite_difference_and_finite_volume",
        display_name="Finite Difference (FD Leap-Frog) & Finite Volume (FV Godunov/Riemann) Methods",
        category="NUMERICAL_DISCRETIZATION",
        primary_literature="Imamura (1996); LeVeque (2002) Finite Volume Methods for Hyperbolic Problems",
        reference_url_or_doi="https://doi.org/10.1017/CBO9780511791253",
        required_inputs=(
            "Discretized bathymetry/topography grid",
            "Initial & boundary conditions",
        ),
        physical_assumptions=(
            "Staggered-grid leap-frog FD is fast and widely used for smooth propagation (COMCOT/MOST), "
            "whereas conservative FV with Riemann solvers (GeoClaw) handles bores, shocks, and steep "
            "wetting/drying robustly with exact mass conservation."
        ),
        application_domains="Core spatial-temporal discretization for regional propagation and coastal run-up.",
        numerical_stability_requirements=(
            "Well-balanced schemes required to preserve lake-at-rest equilibrium over steep bathymetry; "
            "strict CFL timestep control."
        ),
        software_license_and_availability="Open numerical methods.",
        turkiye_validation_requirements=(
            "Mass conservation audit, lake-at-rest test over Marmara/Aegean bathymetry, NTHMP benchmarks."
        ),
        hardware_requirements="CPU-only for regional coarse grids; HPC/GPU for multi-meter coastal grids.",
    ),
    TsunamiMethodDefinition(
        method_id="wetting_and_drying_schemes",
        display_name="Coastal Wetting and Drying (Moving Shoreline) Schemes",
        category="NUMERICAL_DISCRETIZATION",
        primary_literature="Lynett et al. (2002); George (2011) GeoClaw wetting/drying",
        reference_url_or_doi="https://doi.org/10.1016/j.jcp.2010.11.018",
        required_inputs=(
            "Seamless merged bathymetry-topography DEM (single vertical datum)",
            "surface_roughness_manning_n",
        ),
        physical_assumptions=(
            "Tracks moving shoreline boundary dynamically as water depth transitions between wet (h > h_dry) "
            "and dry (h = 0) cells without creating artificial negative depths or mass gain."
        ),
        application_domains="Coastal inundation extent, run-up height, and overland flow velocity modeling.",
        numerical_stability_requirements=(
            "Dry tolerance threshold h_dry, positivity-preserving Riemann/flux limiters, and friction "
            "implicit treatment to prevent blow-up at vanishing depths."
        ),
        software_license_and_availability="Open numerical algorithms (built into GeoClaw, COMCOT, TsunAWI).",
        turkiye_validation_requirements=(
            "Mandatory seamless vertical-datum merge between coastal bathymetry and bare-earth coastal DTM; "
            "validate against Sigacik/Seferihisar 2020 inundation traces."
        ),
        hardware_requirements="High-resolution coastal grids require 8-32+ GiB RAM.",
    ),
    TsunamiMethodDefinition(
        method_id="coastal_grid_nesting_and_amr",
        display_name="Coastal Grid Nesting & Adaptive Mesh Refinement (AMR)",
        category="NUMERICAL_DISCRETIZATION",
        primary_literature="Berger et al. (2011), Advances in Water Resources 34(9):1195-1206",
        reference_url_or_doi="https://doi.org/10.1016/j.advwatres.2011.02.016",
        required_inputs=(
            "Multi-resolution bathymetry (regional ~450 m -> nearshore ~50 m -> coastal ~5-10 m)",
            "Seamless vertical datum alignment across grid tiers",
        ),
        physical_assumptions=(
            "Couples coarse open-sea propagation grids with fine coastal inundation grids (static nesting "
            "or dynamic wave-tracking AMR) while maintaining flux conservation across grid interfaces."
        ),
        application_domains=(
            "Multi-scale propagation from Eastern Mediterranean / Hellenic Arc or Marmara troughs "
            "into specific Turkish ports, bays, and coastal settlements."
        ),
        numerical_stability_requirements=(
            "Grid refinement ratio constraints (typically 2:1 to 4:1), mass/momentum flux matching, "
            "and avoidance of bathymetric jump reflections at nest boundaries."
        ),
        software_license_and_availability="Open-source in GeoClaw (AMR, BSD-3) and COMCOT (static nesting).",
        turkiye_validation_requirements=(
            "Verify absence of artificial reflections at nest interfaces across Aegean islands and "
            "Marmara/Bosphorus straits."
        ),
        hardware_requirements="Multi-core CPU / HPC workstation depending on finest coastal grid tier.",
    ),
    TsunamiMethodDefinition(
        method_id="solver_comcot",
        display_name="COMCOT (Cornell Multi-grid Coupled Tsunami Model)",
        category="OPEN_SOURCE_SOLVER_FRAMEWORK",
        primary_literature="Wang (2009) COMCOT User Manual; Liu et al. (1998)",
        reference_url_or_doi="https://github.com/AndybnACT/comcot-gfortran",
        required_inputs=(
            "Nested bathymetry/topography grids",
            "Okada fault parameters or initial surface grid",
            "Manning roughness",
        ),
        physical_assumptions=(
            "Explicit leap-frog finite-difference LSWE/NLSWE with multi-level static nested grids "
            "in Cartesian or spherical coordinates."
        ),
        application_domains=(
            "Widely used in Turkish and Mediterranean academic tsunami studies (e.g., Marmara, Aegean)."
        ),
        numerical_stability_requirements="Strict CFL per nested layer; careful bathymetry smoothing at transitions.",
        software_license_and_availability=(
            "Academic/research Fortran codebase (multiple community forks; verify exact redistribution "
            "license per fork before bundling). NOT installed in TSUNAMI-0."
        ),
        turkiye_validation_requirements="NTHMP benchmarks + Turkish historical case re-simulation (2017 Bodrum, 2020 Samos).",
        hardware_requirements="CPU Fortran compiler (gfortran), 2-16 GiB RAM.",
        implementation_status="EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED",
    ),
    TsunamiMethodDefinition(
        method_id="solver_geoclaw",
        display_name="GeoClaw (Clawpack Geophysical Flow Solver)",
        category="OPEN_SOURCE_SOLVER_FRAMEWORK",
        primary_literature="Berger et al. (2011), Adv. Water Resour.; LeVeque et al. (2011)",
        reference_url_or_doi="https://www.clawpack.org/geoclaw.html",
        required_inputs=(
            "Topography/bathymetry files (single vertical datum)",
            "dtopo fault deformation (Okada)",
            "AMR refinement regions and gauge locations",
        ),
        physical_assumptions=(
            "Conservative finite-volume NLSWE with augmented Riemann solver, automatic Adaptive Mesh "
            "Refinement (AMR), well-balanced bathymetry, and positivity-preserving wetting/drying."
        ),
        application_domains=(
            "Preferred open-source candidate for future AFET360 research scenario simulations due to "
            "permissive BSD-3-Clause license, Python/Fortran workflow, and NTHMP verification."
        ),
        numerical_stability_requirements="Adaptive CFL (typically <= 0.75-0.9), dry tolerance, friction source splitting.",
        software_license_and_availability=(
            "Open-source BSD-3-Clause (Clawpack). Requires Fortran/C toolchain. NOT installed in TSUNAMI-0."
        ),
        turkiye_validation_requirements="NTHMP benchmark suite + 2020 Samos-Izmir & 2017 Bodrum-Kos validation.",
        hardware_requirements="Multi-core CPU (OpenMP), 4-32 GiB RAM depending on AMR levels.",
        implementation_status="EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED",
    ),
    TsunamiMethodDefinition(
        method_id="solver_tsunawi",
        display_name="TsunAWI (Unstructured Finite-Element Tsunami Model — AWI)",
        category="OPEN_SOURCE_SOLVER_FRAMEWORK",
        primary_literature="Harig et al. (2008), Ocean Dynamics 58:429-440",
        reference_url_or_doi="https://doi.org/10.1007/s10236-008-0162-5",
        required_inputs=(
            "Unstructured triangular mesh of bathymetry and coastal topography",
            "Initial sea surface displacement",
            "Bottom friction",
        ),
        physical_assumptions=(
            "Unstructured finite-element (P1NC-P1) NLSWE with wetting/drying, enabling smooth "
            "resolution transitions along complex coastlines and islands (e.g., Aegean archipelago)."
        ),
        application_domains=(
            "Complex archipelago coastlines (Aegean Sea, Turkish Straits) where structured rectangular "
            "grids require many nested levels."
        ),
        numerical_stability_requirements="Mesh quality (no obtuse slivers), CFL on smallest coastal triangle.",
        software_license_and_availability=(
            "Research software developed by Alfred Wegener Institute (AWI); license/access requires "
            "explicit verification with AWI before acquisition. NOT installed in TSUNAMI-0."
        ),
        turkiye_validation_requirements="Mesh convergence & Aegean/Marmara benchmark verification.",
        hardware_requirements="Multi-core CPU / HPC cluster, 8-64 GiB RAM.",
        implementation_status="EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED",
    ),
    TsunamiMethodDefinition(
        method_id="solver_most",
        display_name="MOST (Method of Splitting Tsunami — NOAA/PMEL)",
        category="OPEN_SOURCE_SOLVER_FRAMEWORK",
        primary_literature="Titov & Synolakis (1998), J. Waterway Port Coastal Ocean Eng.; Titov et al. (2016)",
        reference_url_or_doi="https://doi.org/10.1061/(ASCE)0733-950X(1998)124:4(157)",
        required_inputs=(
            "3-level nested bathymetry/topography grids (A, B, C)",
            "Coseismic initial deformation",
            "Open boundary conditions",
        ),
        physical_assumptions=(
            "Dimensional-splitting finite-difference NLSWE with numerical dispersion tuned to "
            "approximate physical dispersion in deep water and nested coastal inundation."
        ),
        application_domains=(
            "Operational reference standard used by NOAA PMEL; documented here as scientific reference."
        ),
        numerical_stability_requirements="CFL stability across nested A/B/C grids; smooth bathymetry transitions.",
        software_license_and_availability=(
            "NOAA/PMEL operational/research code; distribution is NOT a general open-source PyPI package "
            "(institutional request/reference). NOT installed in TSUNAMI-0."
        ),
        turkiye_validation_requirements="Scientific literature benchmark comparison only unless formally licensed.",
        hardware_requirements="Workstation / HPC CPU/GPU.",
        implementation_status="EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED",
    ),
)

TSUNAMI_METHOD_MAP: dict[str, TsunamiMethodDefinition] = {
    m.method_id: m for m in TSUNAMI_METHOD_REGISTRY
}
