-- Run as a DBA after migrations, against the intended IBEDC database.
-- Provision a separate login through the deployment secret store and grant it this role.
DO $setup$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ibedc_copilot_reader') THEN
        CREATE ROLE ibedc_copilot_reader NOLOGIN;
    END IF;
END
$setup$;

GRANT USAGE ON SCHEMA public TO ibedc_copilot_reader;
GRANT SELECT (
    id, asset_id, state, region, business_hub_id, feeder_id, status, condition,
    voltage_level, feeder_pillar_metering, rating_mva_unconfirmed, geom, ingest_batch_id, source_row
) ON public.asset_dss TO ibedc_copilot_reader;

GRANT SELECT (ingest_batch_id, source_row, rule_id)
ON public.data_quality_issue TO ibedc_copilot_reader;
