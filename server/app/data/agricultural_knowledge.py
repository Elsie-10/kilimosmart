"""
Agricultural research literature and extension manuals for Kenya smallholder farming.
Sources: KALRO (Kenya Agricultural & Livestock Research Organization), FAO, CIMMYT, Ministry of Agriculture Kenya.
"""

KNOWLEDGE_DOCUMENTS = [
    {
        "id": "kalro_maize_drought_01",
        "crop": "Maize",
        "topic": "Drought & Moisture Stress Mitigation",
        "region": "Rift Valley / Eastern / Central Kenya",
        "citation": "KALRO Advisory Bulletin No. 44 (2023) - Soil Moisture Conservation Strategies for Drought-Prone Maize Belts.",
        "content": (
            "During prolonged dry spells with soil moisture dropping below 30%, smallholder maize fields suffer vegetative stunting "
            "and tassel blasting. Recommended mitigation: 1) Apply dry organic mulch (maize stalks, dry grass) at 3-5 cm depth "
            "to reduce soil evaporation by up to 45%. 2) Practice tied-ridging or ripping along contours to capture and retain any trace precipitation. "
            "3) If irrigating, prioritize early morning (5:00 AM - 7:00 AM) micro-drip pulses to avoid daytime evaporative loss. "
            "4) Delay top-dressing nitrogen (CAN/Urea) until adequate soil moisture is restored, as applying fertilizer in dry soil causes root burning."
        ),
        "recommended_actions": [
            "Apply 3-5 cm organic mulch around maize root zones immediately",
            "Construct tied ridges along contours to trap surface runoff",
            "Delay high-nitrogen fertilizer application until soil moisture recovers above 35%",
            "Implement early-morning or late-evening drip irrigation"
        ]
    },
    {
        "id": "kalro_maize_heat_02",
        "crop": "Maize",
        "topic": "Heat Stress and Canopy Temperature Management",
        "region": "Rift Valley / Lake Basin",
        "citation": "CIMMYT & KALRO Technical Note (2022) - Managing Extreme Temperature Events in Tropical Maize Production.",
        "content": (
            "Ambient temperatures exceeding 33°C during silking and grain-filling cause pollen desiccation and yield reduction up to 40%. "
            "Mitigation strategies: 1) Maintain higher inter-row shading through companion legume intercropping (e.g. cowpeas or desmodium). "
            "2) Ensure foliar potassium spray (1-2% potassium nitrate) to enhance stomatal regulation and plant osmotic balance during heatwaves. "
            "3) Irrigate root zones in evening hours to cool the micro-environment canopy by 2-3°C."
        ),
        "recommended_actions": [
            "Foliar spray with 1% potassium solution to boost stomatal heat resilience",
            "Evening micro-irrigation to lower canopy temperature",
            "Plan companion cover cropping (desmodium or cowpeas) for subsequent plantings"
        ]
    },
    {
        "id": "kalro_coffee_heat_03",
        "crop": "Coffee",
        "topic": "Thermal Stress & Sun Scorch Mitigation in Arabica Coffee",
        "region": "Kiambu / Nyeri / Murang'a",
        "citation": "Coffee Research Institute (CRI-KALRO) Bulletin (2021) - Climate-Smart Arabica Management.",
        "content": (
            "Arabica coffee suffers photosynthetic depression and leaf chlorosis when sustained temperatures exceed 30°C. "
            "Mitigation protocol: 1) Integrate agroforestry shade trees (e.g., Cordia africana, Albizia gummifera, Grevillea robusta) "
            "to provide 30-40% canopy filtration. 2) Spread heavy banana-leaf or grass mulch around coffee tree basins at least 15 cm away "
            "from the main stem to protect surface feeder roots. 3) Prune non-bearing suckers to minimize internal transpiration demand."
        ),
        "recommended_actions": [
            "Apply basin mulching 15 cm clear of coffee stems to conserve root hydration",
            "Establish fast-growing agroforestry shade canopy (Grevillea / Cordia)",
            "Prune excess vegetative suckers to reduce plant water loss"
        ]
    },
    {
        "id": "kalro_tea_frost_moisture_04",
        "crop": "Tea",
        "topic": "Soil Moisture Depletion and Frost Recovery in High-Altitude Tea",
        "region": "Kericho / Nandi / Kiambu",
        "citation": "Tea Research Institute (TRI) Guide (2023) - Weather Shock Resilience in Smallholder Tea Estates.",
        "content": (
            "Tea bushes experience severe shoot drop when soil moisture falls below 35% in dry seasons or following night radiation frost. "
            "Actions: 1) Maintain undisturbed prunings between tea rows as in-situ mulch to preserve sub-surface moisture. "
            "2) Avoid hard plucking during dry spells; shift to maintenance plucking leaving two leaves and a bud to preserve canopy cover. "
            "3) Ensure soil drainage trenches are cleared before rainfall resumes to prevent waterlogging root asphyxiation."
        ),
        "recommended_actions": [
            "Retain vegetative pruning mulch between rows",
            "Suspend aggressive harvest; adopt light maintenance plucking",
            "Inspect and maintain perimeter drainage channels"
        ]
    },
    {
        "id": "kalro_beans_drought_05",
        "crop": "Beans",
        "topic": "Terminal Drought Management in Common Beans and Legumes",
        "region": "Eastern / Central Kenya",
        "citation": "KALRO Katumani Dryland Research Centre Report (2024) - Drought Tolerance Protocols for Grain Legumes.",
        "content": (
            "Common beans (Rosecoco, Mwitemania, Nyayo) are vulnerable to flower abortion during dry spells. When moisture levels drop below 28%, "
            "farmers should: 1) Lightly hoe between rows to break soil crust and create a dust mulch barrier that slows capillary water loss. "
            "2) Protect flower blooms by spraying bio-stimulants or seaweed extract if available. "
            "3) Prepare for early supplemental watering during pod-formation."
        ),
        "recommended_actions": [
            "Break surface soil crust with shallow hoeing to suppress capillary evaporation",
            "Prioritize supplemental watering at 50% flowering stage",
            "Apply organic compost around legume base"
        ]
    },
    {
        "id": "kalro_excess_rain_06",
        "crop": "All Crops",
        "topic": "Excess Precipitation and Waterlogging Flood Management",
        "region": "Nationwide",
        "citation": "Ministry of Agriculture Kenya Extension Manual (2022) - Drainage and Erosion Control in Highland Farms.",
        "content": (
            "When heavy rainfall causes soil saturation (> 85% moisture) and root rot risk, immediate interventions include: "
            "1) Excavate cutoff drains and diversion ditches at upper field boundaries to redirect overland runoff. "
            "2) Mound soil around crop bases to elevate root crowns above standing water. "
            "3) Apply copper-based fungicide preventative spray on coffee, potatoes, or tomatoes to prevent fungal blight outbreak."
        ),
        "recommended_actions": [
            "Excavate emergency contour trenches to drain standing surface water",
            "Elevate root bed mounds around sensitive crop stalks",
            "Apply preventative antifungal sprays against damping off and blight"
        ]
    }
]
