"""Notebook specifications consumed by ``generate_example_notebooks.py``.

Each entry describes one domain example notebook: its source script, entity
naming, workflow text and the declarative queries/statistics to render.
"""

from __future__ import annotations

from typing import Any

SPECS: list[dict[str, Any]] = [
    {
        "slug": "agriculture_precision_farming",
        "emoji": "🌾",
        "title": "Precision Farming",
        "source": "examples/agriculture/precision_farming.py",
        "entity": "zone",
        "entity_plural": "crop-zone",
        "intro": (
            "Multi-zone crop monitoring: each field reports soil moisture, soil and "
            "ambient temperature, humidity, light, NDVI, leaf wetness, wind and "
            "rainfall, plus the sensor battery level."
        ),
        "volume": "4 zones × 24 hourly readings",
        "records": 96,
        "constants": ["ZONES"],
        "call_args": "ZONES",
        "extra_imports": [],
        "delete_key": "ZONE_A_FIELD_01",
        "workflow": [
            "Create the `precision_farming_data` collection with a schema",
            "Generate and send 4 zones × 24 hourly readings",
            "Query by zone, drought stress, disease risk and NDVI ranking",
            "Aggregate soil moisture, ambient temperature and battery statistics",
            "Delete a 12-hour window for `ZONE_A_FIELD_01`",
            "Delete the collection",
        ],
        "highlights": [
            "Drought stress detection (low moisture + high temperature)",
            "Disease risk detection (high leaf wetness + high humidity)",
            "NDVI ranking across zones",
        ],
        "queries": [
            {
                "label": "🔍 Zone A readings (limit 5)",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "ZONE_A_FIELD_01",
                    }
                ],
                "limit": 5,
            },
            {
                "label": "🏜️ Drought stress (moisture < 25 % and temp > 30 °C)",
                "filters": [
                    {
                        "property_name": "soil_moisture_pct",
                        "operator": "lt",
                        "property_value": 25.0,
                    },
                    {
                        "property_name": "ambient_temperature_c",
                        "operator": "gt",
                        "property_value": 30.0,
                    },
                ],
                "limit": 10,
            },
            {
                "label": "🍄 Disease risk (leaf wetness > 120 min and humidity > 80 %)",
                "filters": [
                    {
                        "property_name": "leaf_wetness_duration_min",
                        "operator": "gt",
                        "property_value": 120,
                    },
                    {
                        "property_name": "ambient_humidity_pct",
                        "operator": "gt",
                        "property_value": 80.0,
                    },
                ],
                "limit": 10,
            },
            {
                "label": "Top 3 healthiest readings (NDVI)",
                "attributes": ["key", "ndvi", "timestamp"],
                "order_by": ("ndvi", "desc"),
                "limit": 3,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average soil moisture (%)", "soil_moisture_pct", "AVG"),
            ("Maximum ambient temperature (°C)", "ambient_temperature_c", "MAX"),
            ("Minimum battery level (%)", "battery_pct", "MIN"),
            ("Distinct zones", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "agriculture_greenhouse_automation",
        "emoji": "🏡",
        "title": "Greenhouse Automation",
        "source": "examples/agriculture/greenhouse_automation.py",
        "entity": "greenhouse zone",
        "entity_plural": "greenhouse climate",
        "intro": (
            "Greenhouse climate control with actuator feedback: air temperature, "
            "humidity, CO2, PAR light, substrate moisture/EC/pH, VPD and the state of "
            "the vent, heating, irrigation and fogger actuators."
        ),
        "volume": "3 zones × 48 half-hourly readings",
        "records": 144,
        "constants": [],
        "call_args": "",
        "extra_imports": [],
        "delete_key": "GH_01_ZONE_A",
        "workflow": [
            "Create the `greenhouse_sensors` collection with a schema",
            "Generate and send 3 zones × 48 half-hourly readings",
            "Query heat stress, low CO2, active irrigation and VPD ranking",
            "Aggregate air temperature, CO2 and substrate moisture statistics",
            "Delete a 12-hour window for `GH_01_ZONE_A`",
            "Delete the collection",
        ],
        "highlights": [
            "Heat stress detection (air temp > 35 °C with vents barely open)",
            "CO2 depletion detection (below 400 ppm)",
            "Actuator auditing (vent / heating / irrigation / fogger flags)",
        ],
        "queries": [
            {
                "label": "🔥 Heat stress (air temp > 35 °C and vents < 50 %)",
                "filters": [
                    {
                        "property_name": "air_temperature_c",
                        "operator": "gt",
                        "property_value": 35,
                    },
                    {
                        "property_name": "vent_position_pct",
                        "operator": "lt",
                        "property_value": 50,
                    },
                ],
            },
            {
                "label": "🫁 Low CO2 (< 400 ppm)",
                "filters": [
                    {
                        "property_name": "co2_ppm",
                        "operator": "lt",
                        "property_value": 400,
                    }
                ],
            },
            {
                "label": "💧 Irrigation active",
                "filters": [
                    {
                        "property_name": "irrigation_active",
                        "operator": "eq",
                        "property_value": 1,
                    }
                ],
            },
            {
                "label": "Top 5 highest VPD",
                "attributes": ["key", "vpd_kpa", "air_temperature_c"],
                "order_by": ("vpd_kpa", "desc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average air temperature (°C)", "air_temperature_c", "AVG"),
            ("Maximum CO2 (ppm)", "co2_ppm", "MAX"),
            ("Minimum substrate moisture (%)", "substrate_moisture_pct", "MIN"),
            ("Distinct zones", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "agriculture_livestock_tracking",
        "emoji": "🐄",
        "title": "Livestock Tracking",
        "source": "examples/agriculture/livestock_tracking.py",
        "entity": "animal",
        "entity_plural": "cattle health",
        "intro": (
            "Cattle health and GPS tracking: body temperature, heart rate, activity "
            "level, rumination, step count, ambient temperature, position and collar "
            "battery."
        ),
        "volume": "5 animals × 24 hourly readings",
        "records": 120,
        "constants": [],
        "call_args": "",
        "extra_imports": [],
        "delete_key": "CATTLE_001",
        "workflow": [
            "Create the `livestock_sensors` collection with a schema",
            "Generate and send 5 animals × 24 hourly readings",
            "Query fever, illness, heat stress and body-temperature ranking",
            "Aggregate body temperature, heart rate and rumination statistics",
            "Delete a 12-hour window for `CATTLE_001`",
            "Delete the collection",
        ],
        "highlights": [
            "Fever detection (body temperature > 39.5 °C)",
            "Illness detection (low activity + low rumination)",
            "Heat stress alerts (ambient > 30 °C with elevated heart rate)",
        ],
        "queries": [
            {
                "label": "🔍 CATTLE_001 readings",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "CATTLE_001",
                    }
                ],
            },
            {
                "label": "🌡️ Fever (body temp > 39.5 °C)",
                "filters": [
                    {
                        "property_name": "body_temperature_c",
                        "operator": "gt",
                        "property_value": 39.5,
                    }
                ],
            },
            {
                "label": "😴 Illness risk (activity < 2 and rumination < 10 min)",
                "filters": [
                    {
                        "property_name": "activity_level",
                        "operator": "lt",
                        "property_value": 2,
                    },
                    {
                        "property_name": "rumination_min",
                        "operator": "lt",
                        "property_value": 10,
                    },
                ],
            },
            {
                "label": "🥵 Heat stress (ambient > 30 °C and heart rate > 80 bpm)",
                "filters": [
                    {
                        "property_name": "ambient_temperature_c",
                        "operator": "gt",
                        "property_value": 30,
                    },
                    {
                        "property_name": "heart_rate_bpm",
                        "operator": "gt",
                        "property_value": 80,
                    },
                ],
            },
            {
                "label": "Top 5 body temperatures",
                "attributes": ["key", "body_temperature_c"],
                "order_by": ("body_temperature_c", "desc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average body temperature (°C)", "body_temperature_c", "AVG"),
            ("Maximum heart rate (bpm)", "heart_rate_bpm", "MAX"),
            ("Minimum rumination (min)", "rumination_min", "MIN"),
            ("Distinct animals", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "smart_city_air_quality_monitoring",
        "emoji": "🏙️",
        "title": "Air Quality Monitoring",
        "source": "examples/smart_city/air_quality_monitoring.py",
        "entity": "station",
        "entity_plural": "air-quality",
        "intro": (
            "Urban air-quality network: four stations (downtown, industrial, highway "
            "and park) with distinct pollution profiles report PM2.5, PM10, NO2, O3, "
            "CO, SO2, meteorology and a derived AQI index."
        ),
        "volume": "4 stations × 48 half-hourly readings",
        "records": 192,
        "constants": ["STATION_PROFILES"],
        "call_args": "",
        "extra_imports": [],
        "delete_key": "AQ_STATION_DOWNTOWN",
        "workflow": [
            "Create the `air_quality_stations` collection with a schema",
            "Generate and send 4 stations × 48 half-hourly readings",
            "Query unhealthy PM2.5, ozone peaks, stagnation events and AQI ranking",
            "Aggregate PM2.5, AQI and wind-speed statistics",
            "Delete a 12-hour window for `AQ_STATION_DOWNTOWN`",
            "Delete the collection",
        ],
        "highlights": [
            "Station-specific pollution profiles",
            "Rush-hour traffic multipliers on PM/NO2/CO",
            "Stagnation detection (high PM10 with low wind)",
        ],
        "queries": [
            {
                "label": "🏭 Industrial station readings",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "AQ_STATION_INDUSTRIAL",
                    }
                ],
            },
            {
                "label": "😷 Unhealthy PM2.5 (> 55 µg/m³)",
                "filters": [
                    {
                        "property_name": "pm25_ugm3",
                        "operator": "gt",
                        "property_value": 55,
                    }
                ],
            },
            {
                "label": "🌫️ Ozone peak (> 60 ppb)",
                "filters": [
                    {"property_name": "o3_ppb", "operator": "gt", "property_value": 60}
                ],
            },
            {
                "label": "🌬️ Stagnation (PM10 > 80 µg/m³ and wind < 3 m/s)",
                "filters": [
                    {
                        "property_name": "pm10_ugm3",
                        "operator": "gt",
                        "property_value": 80,
                    },
                    {
                        "property_name": "wind_speed_ms",
                        "operator": "lt",
                        "property_value": 3,
                    },
                ],
            },
            {
                "label": "Top 5 AQI readings",
                "attributes": ["key", "aqi_index", "pm25_ugm3"],
                "order_by": ("aqi_index", "desc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average PM2.5 (µg/m³)", "pm25_ugm3", "AVG"),
            ("Maximum AQI", "aqi_index", "MAX"),
            ("Minimum wind speed (m/s)", "wind_speed_ms", "MIN"),
            ("Distinct stations", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "smart_energy_microgrid_monitoring",
        "emoji": "⚡",
        "title": "Microgrid Monitoring",
        "source": "examples/smart_energy/microgrid_monitoring.py",
        "entity": "asset",
        "entity_plural": "solar/wind/battery",
        "intro": (
            "Solar/wind/battery microgrid: two solar arrays, a wind turbine and a "
            "battery bank report power output, cumulative energy, voltage, current, "
            "temperature, efficiency, grid frequency and status."
        ),
        "volume": "4 assets × 48 half-hourly readings",
        "records": 192,
        "constants": [],
        "call_args": "",
        "extra_imports": ["import math"],
        "delete_key": "SOLAR_ARRAY_01",
        "workflow": [
            "Create the `microgrid_assets` collection with a schema",
            "Generate and send 4 assets × 48 half-hourly readings",
            "Query solar output, low battery SOC, faults and peak production",
            "Aggregate power output, temperature and battery SOC statistics",
            "Delete a 12-hour window for `SOLAR_ARRAY_01`",
            "Delete the collection",
        ],
        "highlights": [
            "Realistic day/night solar curves and wind gusts",
            "Battery charge/discharge cycles with SOC tracking",
            "Fault detection via the `status` flag",
        ],
        "queries": [
            {
                "label": "☀️ SOLAR_ARRAY_01 readings",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "SOLAR_ARRAY_01",
                    }
                ],
            },
            {
                "label": "🔋 Low battery SOC (< 30 %)",
                "filters": [
                    {
                        "property_name": "battery_soc_pct",
                        "operator": "lt",
                        "property_value": 30,
                    }
                ],
            },
            {
                "label": "🚨 Faults (status == 0)",
                "filters": [
                    {"property_name": "status", "operator": "eq", "property_value": 0}
                ],
            },
            {
                "label": "🌞 Peak production (irradiance > 700 W/m² and power > 35 kW)",
                "filters": [
                    {
                        "property_name": "solar_irradiance_wm2",
                        "operator": "gt",
                        "property_value": 700,
                    },
                    {
                        "property_name": "power_output_kw",
                        "operator": "gt",
                        "property_value": 35,
                    },
                ],
            },
            {
                "label": "Top 5 power output readings",
                "attributes": ["key", "power_output_kw"],
                "order_by": ("power_output_kw", "desc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average power output (kW)", "power_output_kw", "AVG"),
            ("Maximum temperature (°C)", "temperature_c", "MAX"),
            ("Minimum battery SOC (%)", "battery_soc_pct", "MIN"),
            ("Distinct assets", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "smart_transportation_fleet_management",
        "emoji": "🚛",
        "title": "Fleet Management",
        "source": "examples/smart_transportation/fleet_management.py",
        "entity": "vehicle",
        "entity_plural": "fleet telemetry",
        "intro": (
            "Vehicle fleet telemetry: trucks, vans and buses report GPS position, "
            "speed, heading, fuel level and consumption, engine RPM and temperature, "
            "odometer, tyre pressure, harsh-braking counts and cargo weight."
        ),
        "volume": "5 vehicles × 24 hourly readings",
        "records": 120,
        "constants": ["VEHICLE_PROFILES"],
        "call_args": "",
        "extra_imports": [],
        "delete_key": "TRUCK_001",
        "workflow": [
            "Create the `fleet_telemetry` collection with a schema",
            "Generate and send 5 vehicles × 24 hourly readings",
            "Query speeding, overheating, low fuel and fuel-consumption ranking",
            "Aggregate speed, engine temperature and fuel-level statistics",
            "Delete a 12-hour window for `TRUCK_001`",
            "Delete the collection",
        ],
        "highlights": [
            "Vehicle-type-specific speed and cargo profiles",
            "Speeding (> 90 km/h) and overheating (> 100 °C) detection",
            "Driver-behaviour signals (harsh braking, idle time)",
        ],
        "queries": [
            {
                "label": "🚚 TRUCK_001 readings",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "TRUCK_001",
                    }
                ],
            },
            {
                "label": "💨 Speeding (> 90 km/h)",
                "filters": [
                    {
                        "property_name": "speed_kmh",
                        "operator": "gt",
                        "property_value": 90,
                    }
                ],
            },
            {
                "label": "🔥 Overheating (engine temp > 100 °C)",
                "filters": [
                    {
                        "property_name": "engine_temperature_c",
                        "operator": "gt",
                        "property_value": 100,
                    }
                ],
            },
            {
                "label": "⛽ Low fuel (< 20 %)",
                "filters": [
                    {
                        "property_name": "fuel_level_pct",
                        "operator": "lt",
                        "property_value": 20,
                    }
                ],
            },
            {
                "label": "Top 5 fuel consumption",
                "attributes": ["key", "fuel_consumption_lph"],
                "order_by": ("fuel_consumption_lph", "desc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average speed (km/h)", "speed_kmh", "AVG"),
            ("Maximum engine temperature (°C)", "engine_temperature_c", "MAX"),
            ("Minimum fuel level (%)", "fuel_level_pct", "MIN"),
            ("Distinct vehicles", "key", "DISTINCT"),
        ],
    },
    {
        "slug": "cyber_physical_robot_fleet_monitoring",
        "emoji": "🤖",
        "title": "Robot Fleet Monitoring",
        "source": "examples/cyber_physical/robot_fleet_monitoring.py",
        "entity": "robot",
        "entity_plural": "robot fleet",
        "intro": (
            "Warehouse robot fleet: AGVs, robotic arms and an inspection drone report "
            "position, velocity, orientation, battery, motor temperature, payload, "
            "task status, LiDAR point count, network latency, CPU usage and error codes."
        ),
        "volume": "5 robots × 24 hourly readings",
        "records": 120,
        "constants": ["ROBOT_PROFILES", "TASK_PREFIXES"],
        "call_args": "",
        "extra_imports": [],
        "delete_key": "AGV_001",
        "workflow": [
            "Create the `robot_fleet` collection with a schema",
            "Generate and send 5 robots × 24 hourly readings",
            "Query errors, low battery, performance bottlenecks and battery ranking",
            "Aggregate battery, motor temperature and obstacle-distance statistics",
            "Delete a 12-hour window for `AGV_001`",
            "Delete the collection",
        ],
        "highlights": [
            "Mixed robot types (AGV, robotic arm, inspection drone)",
            "Error detection (`error_code > 0`) and task-status inspection",
            "Performance bottlenecks (high CPU with high network latency)",
        ],
        "queries": [
            {
                "label": "🤖 AGV_001 readings",
                "filters": [
                    {
                        "property_name": "key",
                        "operator": "eq",
                        "property_value": "AGV_001",
                    }
                ],
            },
            {
                "label": "🚨 Errors (error_code > 0)",
                "filters": [
                    {
                        "property_name": "error_code",
                        "operator": "gt",
                        "property_value": 0,
                    }
                ],
            },
            {
                "label": "🔋 Low battery (< 30 %)",
                "filters": [
                    {
                        "property_name": "battery_pct",
                        "operator": "lt",
                        "property_value": 30,
                    }
                ],
            },
            {
                "label": "🐌 Bottlenecks (CPU > 80 % and latency > 50 ms)",
                "filters": [
                    {
                        "property_name": "cpu_usage_pct",
                        "operator": "gt",
                        "property_value": 80,
                    },
                    {
                        "property_name": "network_latency_ms",
                        "operator": "gt",
                        "property_value": 50,
                    },
                ],
            },
            {
                "label": "Lowest 5 battery levels",
                "attributes": ["key", "battery_pct", "robot_type"],
                "order_by": ("battery_pct", "asc"),
                "limit": 5,
                "ranked": True,
            },
        ],
        "stats": [
            ("Average battery (%)", "battery_pct", "AVG"),
            ("Maximum motor temperature (°C)", "motor_temperature_c", "MAX"),
            ("Minimum obstacle distance (m)", "obstacle_distance_m", "MIN"),
            ("Distinct robots", "key", "DISTINCT"),
        ],
    },
]
