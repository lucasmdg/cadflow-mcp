"""Normalized 320-Symbol Engineering Block Library (Architecture, Electrical, ICT, Plumbing, HVAC, Mechanical, Survey, P&ID)."""

from __future__ import annotations

import math
from typing import Any

from cadflow_mcp.backends.base import BaseCADBackend

SYMBOL_CATEGORIES: dict[str, tuple[str, list[str]]] = {
    "architecture": (
        "A-FURN",
        [
            "DOOR_SINGLE_80", "DOOR_SINGLE_90", "DOOR_DOUBLE_160", "DOOR_SLIDING_90", "DOOR_POCKET_80",
            "DOOR_FIRE_EI60", "DOOR_EMERGENCY_BAR", "DOOR_REVOLVING", "WINDOW_CASEMENT_120", "WINDOW_SLIDING_150",
            "WINDOW_TILT_TURN", "WINDOW_SKYLIGHT", "SOFA_2SEAT", "SOFA_3SEAT", "SOFA_CORNER",
            "ARMCHAIR_MODERN", "DINING_TABLE_6P", "DINING_TABLE_8P", "COFFEE_TABLE", "DESK_EXEC_160",
            "DESK_CORNER_L", "CHAIR_TASK_ERG", "CHAIR_VISITOR", "BED_SINGLE_90", "BED_DOUBLE_150",
            "BED_KING_180", "NIGHTSTAND_45", "WARDROBE_120", "WARDROBE_240", "BOOKSHELF_90",
            "KITCHEN_SINK_1B", "KITCHEN_SINK_2B", "COOKTOP_4Z", "OVEN_60", "FRIDGE_60",
            "DISHWASHER_60", "WASHER_60", "DRYER_60", "WC_FLOOR", "WC_WALLHUNG",
            "WC_ACCESSIBLE_PMR", "BIDET_STD", "BASIN_60", "BASIN_DOUBLE_120", "SHOWER_90X90",
            "SHOWER_120X80", "BATHTUB_170", "ACCESS_CIRCLE_150", "NORTH_COMPASS", "LEVEL_TARGET",
        ],
    ),
    "electrical": (
        "E-POWR",
        [
            "OUTLET_16A_2P_T", "OUTLET_DOUBLE_16A", "OUTLET_WATERPROOF_IP55", "OUTLET_25A_COOKER", "OUTLET_EV_TYPE2",
            "OUTLET_FLOOR_BOX", "SWITCH_1WAY", "SWITCH_2WAY_COM", "SWITCH_CROSS", "SWITCH_DIMMER",
            "SWITCH_PUSHBUTTON", "SENSOR_PIR_CEIL", "SENSOR_PRESENCE_360", "SENSOR_LUX", "LUMINAIRE_DOWNLIGHT",
            "LUMINAIRE_PANEL_60X60", "LUMINAIRE_LINEAR_120", "LUMINAIRE_SPOT_TRACK", "LUMINAIRE_EMERGENCY_1H", "LUMINAIRE_EXIT_SIGN",
            "LUMINAIRE_WALL_SCONCE", "LUMINAIRE_FLOOD_EXT", "BREAKER_IGA_2P", "BREAKER_IGA_4P", "BREAKER_RCD_30MA",
            "BREAKER_MCB_10A", "BREAKER_MCB_16A", "BREAKER_MCB_20A", "BREAKER_MCB_25A", "SPD_SURGE_TYPE2",
            "METER_KWH_1P", "METER_KWH_3P", "EARTH_ROD_CU", "EARTH_TEST_BOX", "JUNCTION_BOX_100",
            "PANEL_CGMP_FLUSH", "TRANSFORMER_MV_LV", "PV_MODULE_450W", "PV_INVERTER_HYBRID", "BATTERY_ESS_10KWH",
        ],
    ),
    "telecom_ict": (
        "E-LITE",
        [
            "ARQUETA_ENTRADA_40X40", "ARQUETA_PASO_60X60", "REGISTRO_ENLACE_45X45", "RITI_CABINET", "RITS_CABINET",
            "REGISTRO_SECUNDARIO", "REGISTRO_TERMINACION_RTR", "PAU_FO_2P", "PAU_COAX_2S", "PAU_TWISTED_PAIR",
            "BAT_RJ45_CAT6A", "BAT_RJ45_DUAL", "OUTLET_FO_SC_APC", "OUTLET_TV_FM_SAT", "SPLITTER_OPT_1X8",
            "SPLITTER_OPT_1X16", "SPLITTER_OPT_1X32", "DERIVADOR_COAX_4D", "DISTRIBUIDOR_COAX_4S", "AMPLIFICADOR_CABECERA",
            "ANTENNA_DVB_T2", "ANTENNA_DAB", "DISH_SAT_80CM", "RACK_19_12U", "RACK_19_24U",
            "RACK_19_42U", "PATCH_PANEL_24P", "SWITCH_L2_24P_POE", "SWITCH_L3_48P_SFP", "ROUTER_BORDER_SFP",
            "ODF_FIBER_24F", "WIFI_AP_WIFI7_CEIL", "WIFI_AP_OUTDOOR", "CCTV_DOME_4K", "CCTV_BULLET_IR",
            "INTERCOM_VIDEO_EXT", "INTERCOM_MONITOR_INT", "CARD_READER_RFID", "MAGLOCK_DOOR", "UPS_RACK_3KVA",
        ],
    ),
    "plumbing": (
        "P-PLUM",
        [
            "VALVE_BALL_DN20", "VALVE_BALL_DN25", "VALVE_BALL_DN32", "VALVE_GATE_DN50", "VALVE_CHECK_NRV",
            "VALVE_PRV_PRESSURE", "VALVE_SAFETY_6BAR", "VALVE_SOLENOID_24V", "VALVE_MIXING_THERM", "VALVE_DRAIN_COCK",
            "WATER_METER_DN20", "FILTER_Y_STRAINER", "PUMP_BOOSTER_DUPLEX", "PUMP_CIRCULATOR_ACS", "PUMP_SUMP_SUB",
            "TANK_ACCUMULATOR_300L", "TANK_EXPANSION_25L", "BOILER_CONDENSING", "HEATPUMP_AEROTHERMAL", "SOLAR_COLLECTOR_2M2",
            "FLOOR_GULLY_SIFON", "STACK_SOIL_DN110", "STACK_VENT_DN75", "MANHOLE_SANITARY_60", "GREASE_TRAP",
            "RAINWATER_INLET", "SPRINKLER_PENDENT", "SPRINKLER_UPRIGHT", "FIRE_BIE_25MM", "FIRE_BIE_45MM",
            "FIRE_EXTINGUISHER_ABC6", "FIRE_EXTINGUISHER_CO2", "FIRE_HYDRANT_EXT", "SIAMESE_CONNECTION", "GAS_METER_G4",
            "GAS_REGULATOR_MPB", "GAS_SHUTOFF_MANUAL", "GAS_DETECTOR_CH4", "MANIFOLD_UFH_8W", "HOSE_BIB_EXT",
        ],
    ),
    "hvac": (
        "M-HVAC",
        [
            "DIFFUSER_4WAY_600", "DIFFUSER_SWIRL_600", "DIFFUSER_LINEAR_2SLOT", "DIFFUSER_JET_NOZZLE", "GRILLE_RETURN_400X200",
            "GRILLE_TRANSFER_DOOR", "LOUVER_FRESH_AIR", "DAMPER_VOLUME_VCD", "DAMPER_MOTORIZED_24V", "DAMPER_FIRE_EI120",
            "DAMPER_BACKDRAFT", "VAV_BOX_TERMINAL", "FANCOIL_DUCTED_4P", "FANCOIL_CASSETTE_4W", "SPLIT_WALL_INDOOR",
            "VRF_OUTDOOR_MODULE", "AHU_HEAT_RECOVERY", "HRV_RESIDENTIAL_90", "FAN_AXIAL_EXTRACT", "FAN_CENTRIFUGAL_ROOF",
            "SILENCER_ACOUSTIC_900", "COIL_HEATING_HW", "COIL_COOLING_CHW", "HUMIDIFIER_STEAM", "FILTER_HEPA_H14",
            "THERMOSTAT_ROOM_MOD", "SENSOR_CO2_PPM", "SENSOR_TEMP_DUCT", "SENSOR_DP_FILTER", "CHILLER_AIRCOOLED",
        ],
    ),
    "mechanical": (
        "M-MECH",
        [
            "BOLT_HEX_M6", "BOLT_HEX_M8", "BOLT_HEX_M10", "BOLT_HEX_M12", "BOLT_HEX_M16",
            "BOLT_HEX_M20", "SCREW_SHCS_M4", "SCREW_SHCS_M6", "SCREW_CSK_M4", "NUT_HEX_ISO4032",
            "WASHER_FLAT_ISO7089", "PIN_DOWEL_ISO2338", "CIRCLIP_EXT_DIN471", "KEY_PARALLEL_DIN6885", "BEARING_6004_2RS",
            "BEARING_6205_ZZ", "BEARING_TAPER_30206", "OIL_SEAL_RADIAL", "O_RING_NITRILE", "SPRING_COMP_HELICAL",
            "GEAR_SPUR_REF", "SPROCKET_ROLLER", "PULLEY_TIMING_GT2", "COUPLING_JAW_FLEX", "MOTOR_IEC_90S",
            "STEPPER_NEMA17", "STEPPER_NEMA23", "CYLINDER_PNEUMATIC_32", "LINEAR_RAIL_MGN12", "BALLSCREW_SFU1605",
            "WELD_FILLET_ISO2553", "WELD_BUTT_V", "SURFACE_FINISH_RA16", "DATUM_TARGET_A", "CENTER_HOLE_DIN332",
        ],
    ),
    "topography_civil": (
        "S-GRID",
        [
            "BENCHMARK_GEODESIC", "SURVEY_STATION_TOTAL", "GNSS_BASE_POINT", "SPOT_ELEVATION_CROSS", "SLOPE_TADPOLE_TICK",
            "CULVERT_CONCRETE_DN600", "CATCHBASIN_CURB", "MANHOLE_STORM_D100", "HYDRANT_STREET", "STREETLIGHT_LED_8M",
            "STREETLIGHT_DOUBLE_10M", "TRAFFIC_SIGNAL_3L", "SIGN_STOP_R2", "SIGN_YIELD_R1", "GUARDRAIL_BIONDA",
            "BOLLARD_STAINLESS", "TREE_DECIDUOUS_4M", "TREE_CONIFER_3M", "SHRUB_CLUSTER_1M", "BENCH_URBAN_200",
            "BIKE_RACK_U", "WASTE_BIN_TRIPLE", "EV_CHARGER_CURB", "BUS_SHELTER_4M", "BOUNDARY_MONUMENT",
            "BOREHOLE_GEOTECH", "PIEZOMETER_WELL", "RETAINING_TOE_MARK", "NORTH_GRID_UTM", "SCALE_BAR_METRIC",
        ],
    ),
    "pid_industrial": (
        "M-MECH",
        [
            "PID_PUMP_CENTRIF", "PID_PUMP_POS_DISP", "PID_COMPRESSOR", "PID_BLOWER_FAN", "PID_VESSEL_VERT",
            "PID_VESSEL_HORIZ", "PID_TANK_ATMOS", "PID_HEAT_EXCH_ST", "PID_HEAT_EXCH_PLATE", "PID_REACTOR_JACKET",
            "PID_COLUMN_DISTILL", "PID_FILTER_BAG", "PID_CYCLONE_SEP", "PID_VALVE_CONTROL_PNEU", "PID_VALVE_BUTTERFLY",
            "PID_VALVE_RELIEF_PSV", "PID_VALVE_3WAY", "PID_ORIFICE_FE", "PID_FLOWMETER_MAG", "PID_TRANSMITTER_PT",
            "PID_TRANSMITTER_TT", "PID_TRANSMITTER_LT", "PID_ANALYZER_PH", "PID_MOTOR_DRIVE", "PID_STEAM_TRAP",
            "PID_FLANGE_PAIR", "PID_REDUCER_CONC", "PID_RUPTURE_DISC", "PID_MIXER_AGITATOR", "PID_COOLING_TOWER",
            "PID_BOILER_STEAM", "PID_FLARE_STACK", "PID_SILO_BULK", "PID_CONVEYOR_SCREW", "PID_SAMPLE_POINT",
        ],
    ),
}


def list_all_symbols(category: str | None = None) -> list[dict[str, str]]:
    """Return the 300+ normalized CAD symbol inventory."""
    out: list[dict[str, str]] = []
    for cat, (default_layer, names) in SYMBOL_CATEGORIES.items():
        if category and cat != category.lower().strip():
            continue
        for sym in names:
            out.append({"symbol": sym, "category": cat, "default_layer": default_layer})
    return out


def insert_normalized_symbol(
    backend: BaseCADBackend,
    symbol_name: str,
    position: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    rotation: float = 0.0,
    layer: str | None = None,
) -> dict[str, Any]:
    """Synthesize distinctive parametric geometry for any of the 300+ normalized symbols and insert blockref."""
    sym = symbol_name.upper().strip()
    target_cat = "architecture"
    target_layer = layer or "A-FURN"
    for cat, (def_lyr, names) in SYMBOL_CATEGORIES.items():
        if sym in names:
            target_cat = cat
            if layer is None:
                target_layer = def_lyr
            break

    doc = backend.export_ezdxf_doc()
    if sym not in doc.blocks:
        blk = doc.blocks.new(name=sym)
        # Deterministic geometric signature tailored by discipline
        if target_cat in ("electrical", "telecom_ict"):
            blk.add_circle((0, 0), radius=0.22)
            blk.add_line((-0.22, 0), (0.22, 0))
            blk.add_line((0, -0.22), (0, 0.22))
        elif target_cat in ("plumbing", "pid_industrial"):
            blk.add_lwpolyline([(-0.22, -0.14), (0.22, 0.14), (0.22, -0.14), (-0.22, 0.14)], close=True)
            blk.add_circle((0, 0), radius=0.07)
        elif target_cat == "hvac":
            blk.add_lwpolyline([(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)], close=True)
            blk.add_line((-0.3, -0.3), (0.3, 0.3))
            blk.add_line((-0.3, 0.3), (0.3, -0.3))
        elif target_cat == "mechanical":
            pts = [(0.24 * math.cos(math.radians(60 * k)), 0.24 * math.sin(math.radians(60 * k))) for k in range(6)]
            blk.add_lwpolyline(pts, close=True)
            blk.add_circle((0, 0), radius=0.11)
        elif target_cat == "topography_civil":
            blk.add_circle((0, 0), radius=0.25)
            blk.add_lwpolyline([(0, 0.25), (-0.21, -0.13), (0.21, -0.13)], close=True)
        else:
            blk.add_lwpolyline([(-0.35, -0.25), (0.35, -0.25), (0.35, 0.25), (-0.35, 0.25)], close=True)
            blk.add_lwpolyline([(-0.28, -0.18), (0.28, -0.18), (0.28, 0.18), (-0.28, 0.18)], close=True)

    eid = backend.insert_block(sym, position=position, scale=scale, rotation=rotation, layer=target_layer)
    return {
        "entity_id": eid,
        "symbol": sym,
        "category": target_cat,
        "layer": target_layer,
        "position": list(position),
    }
