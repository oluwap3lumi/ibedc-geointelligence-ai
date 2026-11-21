# Data dictionary

Status: Profile and column semantics approved for Phase 1 ingest on 21 November 2026. Units explicitly marked pending still require IBEDC confirmation.

Source snapshot: `TECHNICAL DATA AS AT 30-10-2026.xlsx`.

Rates use physical data rows as the denominator. Nulls are empty or whitespace-only cells.
Placeholder rates use the approved missing tokens documented in `docs/data-quality-rules.md`. Distinct counts exclude nulls/placeholders and compare trimmed values case-insensitively. Pattern summaries contain no source values.

## Sheet: TECHNICAL DATA

- Detected header row: 1
- Physical rows after header: 22,502
- Populated rows: 22,502
- Blank rows: 0
- Populated headers: 77
- Duplicate raw headers: 0

| # | Raw header | Proposed canonical name | Draft type | Null % | Placeholder % | Missing % | Usable | Distinct | Value patterns |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | Asset ID | `asset_id` | string | 0.00% | 0.00% | 0.00% | 22,502 | 22,502 | alphanumeric_text 100.0%, free_text 0.0% |
| 2 | Asset Type | `asset_type` | string | 0.00% | 0.00% | 0.00% | 22,502 | 4 | free_text 100.0% |
| 3 | Left | `left` | decimal | 0.10% | 28.19% | 28.30% | 16,135 | 14,469 | decimal 76.3%, integer 23.7%, alphabetic_text 0.0% |
| 4 | Top | `top` | decimal | 0.10% | 28.19% | 28.29% | 16,136 | 14,471 | decimal 76.7%, integer 23.3%, alphabetic_text 0.0% |
| 5 | Latitude | `latitude` | decimal | 0.00% | 0.00% | 0.00% | 22,502 | 20,941 | decimal 99.8%, free_text 0.2%, coordinate_text 0.0% |
| 6 | Longtitude | `longitude` | decimal | 0.00% | 0.00% | 0.00% | 22,502 | 20,843 | decimal 99.8%, free_text 0.1%, integer 0.1% |
| 7 | Nac Code | `nac_code` | string | 0.13% | 27.93% | 28.06% | 16,189 | 16,069 | free_text 99.6%, integer_text 0.3%, alphabetic_text 0.0% |
| 8 | X_image | `image_x` | decimal | 0.04% | 28.26% | 28.31% | 16,132 | 3,086 | integer 100.0%, decimal 0.0%, free_text 0.0% |
| 9 | Y_image | `image_y` | decimal | 0.04% | 28.26% | 28.30% | 16,133 | 3,258 | integer 100.0%, decimal 0.0%, identifier_like 0.0% |
| 10 | Capture_DateTime | `capture_datetime` | decimal | 0.10% | 26.41% | 26.51% | 16,537 | 4,935 | decimal 96.9%, free_text 1.0%, integer 0.9% |
| 11 | Synced_DateTime | `synced_datetime` | decimal | 0.13% | 27.97% | 28.10% | 16,179 | 13,269 | decimal 99.0%, integer 0.4%, identifier_like 0.3% |
| 12 | Queried | `queried` | string | 0.04% | 99.93% | 99.97% | 6 | 6 | integer_text 66.7%, coordinate_text 16.7%, free_text 16.7% |
| 13 | Queried_Date | `queried_date` | string | 0.04% | 99.93% | 99.98% | 5 | 5 | integer_text 80.0%, free_text 20.0% |
| 14 | Queried_Comment | `queried_comment` | decimal | 0.04% | 99.94% | 99.98% | 4 | 4 | coordinate_text 100.0% |
| 15 | Queried_By | `queried_by` | string | 0.04% | 99.72% | 99.76% | 53 | 5 | free_text 92.5%, coordinate_text 7.5% |
| 16 | Verified | `verified` | string | 0.04% | 99.70% | 99.75% | 57 | 3 | free_text 98.2%, boolean_token 1.8% |
| 17 | Verified_DateTime | `verified_datetime` | string | 0.04% | 99.92% | 99.96% | 8 | 2 | integer_text 87.5%, free_text 12.5% |
| 18 | Verified_By | `verified_by` | string | 0.05% | 99.92% | 99.96% | 8 | 2 | alphabetic_text 87.5%, free_text 12.5% |
| 19 | DSS_Parent | `dss_parent` | string | 0.04% | 22.10% | 22.14% | 17,520 | 15,690 | alphanumeric_text 97.7%, free_text 2.3%, alphabetic_text 0.0% |
| 20 | DSS_Owner | `dss_owner` | string | 0.00% | 0.00% | 0.00% | 22,502 | 308 | alphabetic_text 74.8%, free_text 20.8%, identifier_like 4.4% |
| 21 | DSS_Name | `dss_name` | string | 0.00% | 0.00% | 0.00% | 22,502 | 22,278 | free_text 83.7%, alphabetic_text 14.6%, identifier_like 1.6% |
| 22 | DSS_Address | `dss_address` | string | 0.00% | 1.08% | 1.08% | 22,259 | 19,148 | free_text 97.8%, alphabetic_text 2.0%, identifier_like 0.1% |
| 23 | DSS_Rating | `dss_rating` | decimal | 0.00% | 0.00% | 0.00% | 22,502 | 35 | decimal 98.7%, integer 1.3% |
| 24 | DSS_Make | `dss_make` | string | 0.02% | 15.39% | 15.41% | 19,035 | 790 | alphabetic_text 67.3%, free_text 32.0%, identifier_like 0.7% |
| 25 | DSS_Feederpillar_Type | `dss_feederpillar_type` | string | 0.00% | 23.11% | 23.11% | 17,301 | 207 | free_text 97.2%, identifier_like 2.3%, alphabetic_text 0.4% |
| 26 | DSS_Condition | `dss_condition` | string | 0.00% | 22.88% | 22.89% | 17,352 | 9 | alphabetic_text 100.0%, boolean_token 0.0%, free_text 0.0% |
| 27 | DSS_Catridge | `dss_cartridge` | string | 0.11% | 15.23% | 15.34% | 19,051 | 31 | integer_text 92.7%, alphabetic_text 3.7%, integer 2.1% |
| 28 | DSS_HV_Fuse | `dss_hv_fuse` | string | 0.00% | 13.78% | 13.78% | 19,401 | 46 | identifier_like 60.4%, free_text 37.2%, alphabetic_text 1.1% |
| 29 | DSS_HV_Fuse_Condition | `dss_hv_fuse_condition` | string | 0.01% | 13.67% | 13.69% | 19,422 | 14 | alphabetic_text 98.7%, free_text 1.2%, boolean_token 0.2% |
| 30 | DSS_Lightning_Arrester | `dss_lightning_arrester` | string | 0.01% | 13.63% | 13.64% | 19,432 | 12 | alphabetic_text 99.1%, boolean_token 0.5%, integer_text 0.2% |
| 31 | DSS_Serial_No | `dss_serial_no` | string | 0.10% | 16.08% | 16.18% | 18,861 | 12,679 | integer_text 40.4%, alphanumeric_text 20.5%, alphabetic_text 18.7% |
| 32 | DSS_Voltage_Ratio | `dss_voltage_ratio` | string | 0.00% | 0.00% | 0.00% | 22,502 | 11 | identifier_like 100.0%, free_text 0.0% |
| 33 | DSS_Oil_Temp | `dss_oil_temp` | string | 0.01% | 49.76% | 49.77% | 11,303 | 30 | alphabetic_text 99.3%, identifier_like 0.5%, alphanumeric_text 0.1% |
| 34 | DSS_Winding_Temp | `dss_winding_temp` | string | 0.05% | 55.73% | 55.78% | 9,950 | 25 | alphabetic_text 99.8%, alphanumeric_text 0.1%, identifier_like 0.1% |
| 35 | DSS_Manufacture_Year | `dss_manufacture_year` | integer | 0.02% | 38.11% | 38.13% | 13,922 | 140 | integer_text 92.7%, integer 6.7%, identifier_like 0.2% |
| 36 | DSS_Installation_Year | `dss_installation_year` | integer | 0.12% | 43.11% | 43.24% | 12,773 | 120 | integer_text 92.0%, integer 7.6%, identifier_like 0.1% |
| 37 | DSS_country_of_Manufacture | `dss_country_of_manufacture` | string | 0.03% | 15.28% | 15.31% | 19,057 | 150 | alphabetic_text 91.9%, free_text 8.0%, integer 0.1% |
| 38 | DSS_Percentage_Loading | `dss_percentage_loading` | decimal | 0.12% | 98.91% | 99.04% | 217 | 43 | integer_text 72.4%, decimal_text 15.2%, integer 11.5% |
| 39 | DSS_No_Load_Loss | `dss_no_load_loss` | decimal | 0.26% | 52.73% | 52.99% | 10,578 | 172 | decimal_text 66.7%, integer_text 32.0%, integer 0.8% |
| 40 | DSS_Load_Loss | `dss_load_loss` | string | 0.15% | 98.32% | 98.47% | 345 | 174 | integer_text 37.1%, decimal_text 27.5%, integer 24.3% |
| 41 | DSS_Impedence | `dss_impedance` | string | 0.01% | 15.51% | 15.52% | 19,010 | 848 | decimal_text 35.6%, coordinate_text 28.1%, alphabetic_text 22.1% |
| 42 | DSS_Upriser_Number | `dss_upriser_number` | integer | 0.12% | 14.79% | 14.92% | 19,145 | 12 | integer_text 95.0%, integer 5.0%, alphabetic_text 0.0% |
| 43 | DSS_Oil_Level | `dss_oil_level` | string | 0.00% | 35.75% | 35.75% | 14,457 | 13 | alphabetic_text 99.9%, boolean_token 0.1%, integer_text 0.0% |
| 44 | DSS_Silica_Condition | `dss_silica_condition` | string | 0.01% | 57.14% | 57.15% | 9,643 | 11 | alphabetic_text 99.7%, boolean_token 0.3%, integer_text 0.0% |
| 45 | DSS_Security | `dss_security` | string | 0.00% | 14.64% | 14.64% | 19,208 | 49 | alphabetic_text 68.1%, free_text 30.6%, boolean_token 1.3% |
| 46 | DSS_Substation_gravelled | `dss_substation_gravelled` | string | 0.00% | 14.18% | 14.18% | 19,311 | 10 | boolean_token 99.4%, free_text 0.3%, alphabetic_text 0.3% |
| 47 | DSS_Substation_vegetation | `dss_substation_vegetation` | string | 0.00% | 15.31% | 15.31% | 19,057 | 11 | boolean_token 97.2%, alphabetic_text 2.8%, free_text 0.0% |
| 48 | DSS_Low_Voltage_Cable_Size | `dss_low_voltage_cable_size` | string | 0.01% | 14.73% | 14.74% | 19,186 | 660 | free_text 98.4%, alphanumeric_text 1.2%, boolean_token 0.3% |
| 49 | DSS_Is_Tranformer_leaking_Oil | `dss_is_transformer_leaking_oil` | string | 0.00% | 14.32% | 14.32% | 19,280 | 5 | boolean_token 100.0%, integer_text 0.0%, free_text 0.0% |
| 50 | DSS_Number_of_HV_Fuse | `dss_number_of_hv_fuse` | integer | 0.00% | 14.46% | 14.46% | 19,249 | 12 | integer_text 94.8%, integer 5.2%, boolean_token 0.1% |
| 51 | DSS_Feederpillar_Available | `dss_feederpillar_available` | string | 0.00% | 14.13% | 14.13% | 19,322 | 15 | boolean_token 97.8%, free_text 2.0%, alphabetic_text 0.2% |
| 52 | DSS_Placement | `dss_placement` | string | 0.00% | 13.43% | 13.43% | 19,480 | 44 | free_text 99.0%, alphabetic_text 0.9%, boolean_token 0.1% |
| 53 | DSS_Cus_Profile | `dss_customer_profile` | string | 0.00% | 0.00% | 0.00% | 22,502 | 2 | alphabetic_text 100.0% |
| 54 | DSS_Red_line | `dss_red_line` | string | 0.02% | 42.33% | 42.35% | 12,973 | 804 | integer_text 91.8%, alphabetic_text 4.3%, free_text 1.4% |
| 55 | DSS_Yellow_line | `dss_yellow_line` | string | 0.02% | 44.51% | 44.53% | 12,481 | 763 | integer_text 92.2%, alphabetic_text 4.3%, free_text 1.5% |
| 56 | DSS_Blue_line | `dss_blue_line` | string | 0.02% | 42.71% | 42.73% | 12,887 | 771 | integer_text 92.4%, alphabetic_text 4.1%, free_text 1.4% |
| 57 | DSS_Neutral_line | `dss_neutral_line` | string | 0.02% | 45.15% | 45.17% | 12,338 | 330 | integer_text 91.9%, alphabetic_text 4.1%, free_text 1.5% |
| 58 | DSS_Percent | `dss_percent` | string | 0.02% | 36.37% | 36.39% | 14,314 | 2,703 | integer_text 52.5%, alphabetic_text 15.8%, coordinate_text 15.7% |
| 59 | DSS_Omage | `dss_omage` | decimal | 0.15% | 36.33% | 36.48% | 14,293 | 989 | decimal_text 90.5%, integer_text 4.6%, free_text 2.2% |
| 60 | DSS_Mounting | `dss_mounting` | string | 0.00% | 16.76% | 16.76% | 18,731 | 42 | free_text 98.7%, alphabetic_text 1.0%, boolean_token 0.3% |
| 61 | DSS_Fp_with_meter | `dss_feeder_pillar_with_meter` | string | 0.00% | 0.03% | 0.03% | 22,496 | 4 | alphabetic_text 100.0%, free_text 0.0%, boolean_token 0.0% |
| 62 | DSS_Cooling_type | `dss_cooling_type` | string | 0.00% | 24.21% | 24.21% | 17,054 | 20 | alphabetic_text 99.9%, alphanumeric_text 0.1%, identifier_like 0.0% |
| 63 | DSS_Terminal_arrangement | `dss_terminal_arrangement` | string | 0.00% | 28.46% | 28.46% | 16,099 | 48 | alphanumeric_text 86.8%, alphabetic_text 12.2%, free_text 0.9% |
| 64 | DSS_Trenches_available | `dss_trenches_available` | string | 0.00% | 88.59% | 88.59% | 2,567 | 7 | boolean_token 96.6%, alphabetic_text 3.3%, alphanumeric_text 0.0% |
| 65 | DSS_Trenches_with_granite | `dss_trenches_with_granite` | string | 0.00% | 94.12% | 94.12% | 1,323 | 8 | boolean_token 99.6%, alphabetic_text 0.2%, free_text 0.2% |
| 66 | DSS_Fence_type | `dss_fence_type` | string | 0.06% | 85.08% | 85.13% | 3,345 | 54 | alphabetic_text 52.3%, free_text 43.3%, boolean_token 4.3% |
| 67 | Bhub_id | `business_hub_id` | string | 0.12% | 7.20% | 7.32% | 20,855 | 46 | integer_text 93.2%, integer 3.9%, alphanumeric_text 2.8% |
| 68 | Bhub_Name | `business_hub_name` | string | 0.00% | 0.00% | 0.00% | 22,502 | 27 | alphabetic_text 86.4%, identifier_like 12.2%, free_text 1.5% |
| 69 | Region | `region` | string | 0.00% | 0.00% | 0.00% | 22,502 | 10 | alphabetic_text 72.8%, free_text 27.2% |
| 70 | Status | `status` | string | 0.00% | 0.00% | 0.00% | 22,502 | 3 | alphabetic_text 100.0%, identifier_like 0.0% |
| 71 | DSS_MeterNo | `dss_meter_number` | string | 0.87% | 94.72% | 95.59% | 993 | 727 | integer_text 68.1%, alphabetic_text 16.9%, free_text 10.5% |
| 72 | DSS_Local_Govt | `dss_local_government` | string | 0.00% | 0.46% | 0.46% | 22,398 | 183 | free_text 53.7%, alphabetic_text 44.2%, identifier_like 2.2% |
| 73 | DSS_State | `dss_state` | string | 0.00% | 0.00% | 0.00% | 22,502 | 8 | alphabetic_text 100.0% |
| 74 | DSS_Comment | `dss_comment` | string | 0.00% | 0.00% | 0.00% | 22,502 | 11 | alphabetic_text 95.7%, free_text 4.3%, identifier_like 0.0% |
| 75 | Feeder_Name | `feeder_name` | string | 0.00% | 0.00% | 0.00% | 22,502 | 546 | free_text 100.0%, alphabetic_text 0.0% |
| 76 | Feeder_ID | `feeder_id` | string | 0.00% | 0.06% | 0.06% | 22,489 | 533 | alphanumeric_text 100.0% |
| 77 | Feeder_Band | `feeder_band` | string | 0.12% | 0.00% | 0.12% | 22,475 | 5 | alphanumeric_text 100.0% |

## Approved interpretation rules

- Operational hierarchy: Region → Business Hub → Feeder → DSS.
- State is an independent geographic attribute and filter, not Region's parent.
- V1 exposure is limited to Oyo, Ogun, and Kwara; all states remain staged.
- Feeder-pillar metering is not customer metering.
- Loading, workflow fields, survey-canvas coordinates, and incomplete timestamps are excluded from analytics.
- Raw source values are preserved alongside cleaned values.
