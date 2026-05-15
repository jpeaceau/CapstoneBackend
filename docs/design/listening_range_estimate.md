Fields required to compute or upgrade the per-station listening-range estimate, drawn from the ACMA RRL data and the broadcast .mdb.
The rule-of-thumb tooltip estimate uses EIRP, FREQUENCY, HEIGHT and CLASS_OF_STATION_CODE; the remaining entries preserve the inputs needed for a future rigorous propagation-model-based coverage polygon.

- device_details.EIRP — Effective Isotropic Radiated Power; the dominant variable in any broadcast range formula. Drives the rule-of-thumb tooltip directly.
- device_details.EIRP_UNIT — Unit annotation for EIRP (always 'W' across the broadcast subset). Required to ensure unit consistency across stations before applying the formula.
- device_details.FREQUENCY — Operating frequency in Hz. Selects the propagation regime (FM, DAB+, DTV-VHF, DTV-UHF, AM) and therefore the formula coefficient.
- device_details.HEIGHT — Antenna height above ground in metres. Sets the radio-horizon limit; range scales roughly with sqrt(height / 100m).
- device_details.CLASS_OF_STATION_CODE — Station-class identifier (broadcasting FM, DTV main, etc.). Selects the service-contour threshold appropriate to that service.
- device_details.ANTENNA_ID — Foreign key to ANTENNA and ANTENNA_PATTERN. Without it, coverage must be assumed omnidirectional and directional refinement is unavailable.
- device_details.AZIMUTH — Antenna boresight bearing in degrees from north. Required to orient the radiation pattern in real-world geography.
- device_details.TILT — Mechanical / electrical down-tilt in degrees. Affects how the vertical pattern modifies close-in versus distant reception.
- device_details.POLARISATION — Polarisation code; foreign key to ANTENNA_POLARITY. Selects which pattern slice and reception assumption applies.
- device_details.TRANSMITTER_POWER — Transmitter output power in Watts. Combined with antenna gain and feeder loss, can reconstruct EIRP if the EIRP field is missing or suspect.
- device_details.TRANSMITTER_POWER_UNIT — Unit annotation for TRANSMITTER_POWER. Required for unit consistency.
- device_details.FEEDER_LOSS — Cable / feeder loss in dB between transmitter and antenna. Subtracted from transmitter power on the way to EIRP.
- device_details.SITE_ID — Foreign key to SITE. Attaches geographic position to the transmitter row, anchoring any map plot or coverage polygon.
- device_details.LICENCE_NO — Foreign key to LICENCE. Used to scope the estimate to the community-broadcasting licence subset before computing range.
- device_details.TECH_SPEC_ID — Non-null on the broadcast subset of device rows. Useful as a sanity filter for which device rows the estimate should apply to.
- site.LATITUDE — Latitude of the transmitter in decimal degrees. Positions the station on the map and acts as the centre of any computed coverage polygon.
- site.LONGITUDE — Longitude of the transmitter in decimal degrees. Same role as latitude.
- site.ELEVATION — Site elevation above sea level in metres. Combined with antenna HEIGHT gives Height Above Average Terrain (HAAT), the input ITU-R P.1546 / P.1812 actually consume.
- site.HCIS_L2 — High Capacity Information System Level 2 area code; the licensed service area boundary. Serves as the "intended coverage" proxy when surveyed coverage is unavailable.
- antenna.GAIN — Peak antenna gain in dBi. Used with TRANSMITTER_POWER and FEEDER_LOSS to reconstruct EIRP when needed.
- antenna.H_BEAMWIDTH — Horizontal -3 dB beamwidth in degrees. First-order directionality proxy when a full radiation pattern is not present.
- antenna.V_BEAMWIDTH — Vertical -3 dB beamwidth in degrees. Same role as horizontal beamwidth.
- antenna_pattern.AZ_TYPE — Polarisation cross-product label (AZHH / AZHV / AZVH / AZVV). Selects which pattern slice applies for a given reception polarisation.
- antenna_pattern.ANGLE — Angle from boresight in degrees. The independent variable of the radiation-pattern table.
- antenna_pattern.ATTENUATION — Attenuation in dB at the given angle. Defines the pattern shape; required for any directional propagation model.

Notes:
- Rule-of-thumb estimate accuracy is roughly +/- 30% on flat terrain and considerably worse in hilly or mountainous areas; not a substitute for surveyed coverage.
- AM (medium-wave) cannot be estimated by the same formula because of ground-wave physics and day/night skywave variation; leave the estimate NULL for AM rows.
- Future upgrade path: (a) join ACMA's published spatial coverage layers (Spectrum Maps / RadComms Coverage) on LICENCE_NO or SITE_ID, or (b) run SPLAT! / GRASS r.coverage against a national terrain DEM (Geoscience Australia 1-second DEM is free) using the preserved inputs above. Either replaces the rule-of-thumb scalar with a polygon, which a Power BI ArcGIS / Azure Maps custom visual can then render.
