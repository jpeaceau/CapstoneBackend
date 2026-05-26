-- 7. With another spatial operation, for any DeviceDetails where siteId is not null, 
-- get the longitude and latitude, pair to the estimatedEffectRangeKm, and populate the range junction classes' keys.
-- Logic uses the ST_Buffer(geom, estimated_range_km) pattern.
CREATE SCHEMA IF NOT EXISTS conform;
