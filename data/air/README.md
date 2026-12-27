# Hourly particulate and dew point readings

**Song Chen (2017). [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G).
UCI Machine Learning Repository.** The observations and the two-column
extract are provided under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
Please preserve attribution and indicate further changes when sharing.
The code license does not replace the data license.

The [dataset record](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data)
describes hourly measurements at twelve locations. It credits
the Beijing Municipal Environmental Monitoring Center for air quality
and the China Meteorological Administration for weather observations.
Nearby air-quality sites may share a weather station.

[stations.zip](stations.zip) contains a credit notice and one CSV per
site in the original hourly order from 1 March 2013 00 through
28 February 2017 23 inclusive. Each has 35,064 rows after its header.
The first column is ten times PM2.5 concentration in micrograms per
cubic meter. The second is ten times dew point in degrees Celsius.
Both scales are exact. Blanks preserve the original `NA` entries.
All other columns were omitted. Timestamp and site identity were
verified before their removal. No value was imputed. These are tests
of numerical storage, with no conclusions about health or climate.

The [manifest](manifest.json) gives the source and extract hashes.
The direct UCI archive endpoint returned HTTP 403 during acquisition.
All twelve station filenames, sizes and Git blob IDs matched across
[mirror one](https://github.com/ginafiles/Air-Quality-Analysis/tree/311c1fd64b6847d748c84316c1d2cda7a201bad5/data),
[mirror two](https://github.com/ikanurfitriani/Air-Quality-Analysis/tree/1c0ccd5189b6d8b49792ba5685bf852895f87416/data)
and [mirror three](https://github.com/abhranilchandra/AirQualityForecastingAI60002/tree/6a225beadffd436742a1840320e1a0886aec8d82/PRSA_Data_20130301-20170228).
The first supplied the bytes. These mirrors may share a common
origin. We could not directly compare to an institutional download.

To reproduce the transformation from the original CSV files, run
`python3 -I tools/air_source.py path/to/stations` from the project
root. With the extract present this checks all 420,768 site-hours,
both values and every checksum. ZIP compression settings of the
reader need not match those of the writer.
