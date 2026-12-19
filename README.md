# ECO346 Assignment 3 (Section B), Remittances Across the World

**Student:** FA24-BED-066 | **Language:** Python (pandas, geopandas, matplotlib) | **Code:** `code/remittances_a3.py` (reads every file straight from the course repository URL; writes `figures/*.svg` and `results.json`)

**Focus country:** N = 066, so k = ((66 − 1) mod 217) + 1 = 66. Row 66 of `countries.csv` is **FRO, Faroe Islands**.

---

## Question 1: From a raw World Bank file to a world map

**1.1 Reading, reshaping, removing aggregates.** The file has four lines of notes above the header, so I read it with `skiprows=4`, melted the year columns into one row per country-year, and left-joined the metadata on `Country Code`. Aggregates (World, "Low income", "Euro area" and so on) have an empty Region, so I dropped every row without one. The join check: the raw file has 266 codes and the metadata has 265 rows. Exactly one code, `INX` ("Not classified"), found no match, and it is dropped with the 48 aggregates. **217 economies remain, and 174 of them have a value for 2023.**

**1.2 Joining 2023 values to the 177 map units, once per key.**

| Join key | Map units with a value |
|---|---|
| ISO_A3 | 141 |
| ADM0_A3 | 142 |
| ISO_A3_EH | **143** (best) |

**1.3 Anti-joins and recoding (best key: ISO_A3_EH).** The anti-join of map against data leaves 34 map units with no value (Antarctica included). The anti-join of data against map leaves 48 of the 217 economies with no map unit, and 31 of those do have a 2023 value (Singapore, Malta, Mauritius, Maldives, Hong Kong, Tonga and others). One unit can be recovered by recoding: **Kosovo**. Natural Earth stores `-99` in ISO_A3_EH (its code is `KOS` in ADM0_A3), while the World Bank uses `XKX`. After recoding Kosovo to `XKX`, **144 of 177 map units have a value.**

> **Why ISO_A3 misses two large countries, and why units still lack a value (64 words).** Natural Earth puts `-99` in ISO_A3 for France and Norway, a known quirk linked to their overseas territories, so they never match. ISO_A3_EH fills in the code. Many units still have no value for two reasons. The World Bank has no 2023 figure for places like Cuba, Iran, Syria and Afghanistan. The 110m map also leaves out small economies, for example Singapore and Malta.

**1.4 Focus country.** Faroe Islands (FRO) has a **2023 value of 4.22% of GDP**. It has **no map unit** after the join, because the 110m world map keeps only 177 larger units and drops very small territories like the Faroes.

**1.5 Map of 2023 remittances (Equal Earth, sequential palette, Antarctica omitted).**

![Remittances 2023 in Equal Earth](figures/q1_remittances_2023_equal_earth.svg)

---

## Question 2: Projections change what a map says

**2.1 Share of total area by continent (Antarctica excluded), in %.**

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|---|---:|---:|
| Asia | 14.4 | 23.1 |
| Africa | 10.2 | 22.2 |
| North America | 34.6 | 18.1 |
| Europe | 31.1 | 17.1 |
| South America | 6.4 | 13.2 |
| Oceania | 3.3 | 6.3 |
| Seven seas (open ocean) | 0.0 | 0.0 |

**2.2 Web Mercator beside Equal Earth.**

![Mercator vs Equal Earth](figures/q2_mercator_vs_equal_earth.svg)

> **2.3 Which projection for a choropleth (81 words).** A choropleth should use an equal-area projection such as Equal Earth. On a choropleth the reader judges importance by how much area a colour covers. Mercator stretches land far from the equator: Europe takes up 31.1% of the map area but only 17.1% in Equal Earth, while Africa shrinks to 10.2% against its true 22.2%. Africa looks about a third of Europe when it is really larger. Colours on the Mercator map therefore give the wrong visual weight to different regions.

---

## Question 3: Mapping change

**3.1 Change in remittances, 2023 minus 2013 (percentage points of GDP).**

- Countries with a value in both years: 167 in the data, of which **141 have a map unit** (the number on the map).
- **Falls: 57** (rises: 84).
- **Largest rise: Nicaragua, +16.34 pp** (9.85% in 2013 to 26.18% in 2023).
- **Largest fall: Armenia, −13.32 pp** (19.71% in 2013 to 6.40% in 2023).
- **Focus country (Faroe Islands):** 6.69% in 2013 and 4.22% in 2023, so the change is **−2.48 pp**. It can be computed from the data but is not drawn, because the Faroes have no map unit.

**3.2 Diverging map, zero midpoint, symmetric classes (blue = rise, red = fall).**

![Change 2013 to 2023](figures/q3_change_2013_2023.svg)

> **3.3 Why the midpoint must be zero (69 words).** Zero is the only meaningful neutral point here: it separates a rise from a fall. If the colour change sits at zero, red always means a drop and blue always means a gain. If the two sides are different lengths, the same colour shade stands for different sized changes on each side. The neutral colour then drifts off zero, and one direction looks more dramatic than it really is.

---

## Bonus: Dorling cartogram

Circle area is proportional to population in 2023 (`wdi_multi.csv`), colour is remittances as % of GDP. Python has no `cartogram_dorling()`, so the script contains my own version: each circle starts at its country's position in Equal Earth, then overlapping circles are pushed apart.

![Dorling cartogram](figures/bonus_dorling_cartogram.svg)

> **What it shows that Question 1 hides (68 words).** The area map is dominated by large, thinly populated countries, so Central America and Central Asia look important. The Dorling map weights by people. Countries with 5% or more of GDP from remittances cover only 4.2% of the map's land area, yet hold 11.6% of the mapped population. China and the United States, with very low shares, hold huge circles, and Pakistan, Bangladesh and the Philippines stand out.
