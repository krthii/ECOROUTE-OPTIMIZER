-- Cleanup Script to remove unused tables from the database
-- Run this script to ensure your database matches the current application schema.

-- Confirmed Unused Tables (No references in code)
DROP TABLE IF EXISTS system_analytics;
DROP TABLE IF EXISTS traffic_cache;
DROP TABLE IF EXISTS vehicle_specs;
DROP TABLE IF EXISTS weather_cache;

-- Tables previously identified (Legacy)
DROP TABLE IF EXISTS courier_boys;
DROP TABLE IF EXISTS tbl_location;

-- Note: 'driver_performance' is still referenced by the Chatbot engine. 
-- Do not drop it unless you update the Chatbot logic.
-- Note: 'route_history' is used for archiving completed routes.
