"""NEXUS Regulatory and Operational Document Corpus.

Contains:
1. Public Indian Energy & Disaster Management Guidelines (CEA, NDMA, Ministry of Coal)
2. 5 Synthetic Operational Procedure Documents clearly labeled "SYNTHETIC DEMO DOCUMENT" (INV-003).
"""

from __future__ import annotations

from typing import Any

RAW_DOCUMENTS: list[dict[str, Any]] = [
    # ── 1. Central Electricity Authority (CEA) Guidelines ─────────────
    {
        "document_id": "doc_cea_coal_norms_2023",
        "title": "Central Electricity Authority (CEA) Fuel Stock Management Guidelines",
        "publisher": "Central Electricity Authority, Ministry of Power, Government of India",
        "publication_date": "2023-04-15",
        "source_url": "https://cea.nic.in/reports/fuel-supply-guidelines-2023",
        "is_synthetic": False,
        "sections": [
            {
                "section": "Section 3.1: Normative Coal Stock Level Requirements",
                "page_number": 8,
                "content": (
                    "All thermal power generating stations in India are mandated to maintain normative coal stock levels "
                    "calibrated according to the distance from source mines. Pit-head stations located within 50 km of coalfields "
                    "must maintain a minimum reserve of 12 to 15 days of normative daily generation consumption. "
                    "Non-pit-head stations located up to 500 km must maintain 20 days of stock, and remote non-pit-head stations "
                    "located beyond 1000 km from coalfields must maintain a minimum normative reserve of 25 to 30 days. "
                    "These reserves are designed to absorb scheduled railway line maintenance, seasonal monsoon extraction dips, and rake availability bottlenecks."
                ),
            },
            {
                "section": "Section 4.2: Critical and Super-Critical Stock Thresholds",
                "page_number": 14,
                "content": (
                    "A thermal power station whose coal stock falls below 7 days of normative daily requirement is formally classified as having CRITICAL COAL STOCK. "
                    "Stations with stock below 3 days are categorized as SUPER-CRITICAL STOCK. "
                    "Upon entering critical status, the generating utility must immediately submit daily fuel status returns to the National Power Committee (NPC) "
                    "and the Ministry of Coal for emergency railway rake prioritization."
                ),
            },
            {
                "section": "Section 5.4: Generation Curtailment and Back-down Protocols",
                "page_number": 21,
                "content": (
                    "When a coal-fired plant drops below 3 days of stock with no confirmed freight transit in the preceding 48 hours, "
                    "the regional load despatch centre (RLDC) may order generation back-down up to 50% to 80% of rated capacity to conserve fuel for peak evening load periods. "
                    "Plant operators must avoid complete boiler trip unless coal bunker levels drop below mandatory safety head limits."
                ),
            },
        ],
    },

    # ── 2. National Disaster Management Authority (NDMA) Guidelines ───
    {
        "document_id": "doc_ndma_monsoon_cyclone_2022",
        "title": "NDMA Guidelines for Power Infrastructure Flood and Cyclone Resilience",
        "publisher": "National Disaster Management Authority, Government of India",
        "publication_date": "2022-09-10",
        "source_url": "https://ndma.gov.in/guidelines/power-infrastructure-resilience",
        "is_synthetic": False,
        "sections": [
            {
                "section": "Section 2.3: Monsoon Vulnerability of Open-Cast Coal Mining Corridors",
                "page_number": 12,
                "content": (
                    "During the Southwest Monsoon season (June to September), open-cast coalfields across Jharkhand, Odisha, Chhattisgarh, and Madhya Pradesh "
                    "experience high precipitation events exceeding 100 mm per 24-hour period. "
                    "Excessive pit water inundation reduces heavy earth moving machinery (HEMM) mobility and cuts daily coal dispatch throughput by 40% to 85%. "
                    "Thermal generating stations relying on eastern coal corridors must ensure full yard stockpiling before June 15."
                ),
            },
            {
                "section": "Section 4.1: Rail Freight Disruption and Corridor Waterlogging",
                "page_number": 29,
                "content": (
                    "Heavy rainfall and river catchment swelling frequently disrupt key Dedicated Freight Corridors (DFCs) and South Eastern Railway main lines. "
                    "Railway culvert scouring and track embankment saturation typically result in 3 to 7 days of freight rake transit delays. "
                    "Inter-modal rerouting via secondary loop lines introduces an average route travel delay of 48 to 72 hours per coal train."
                ),
            },
        ],
    },

    # ── 3. Ministry of Coal Supply Security Norms ──────────────────────
    {
        "document_id": "doc_moc_supply_security_2023",
        "title": "Ministry of Coal Strategic Supply Allocation and Rake Movement Policy",
        "publisher": "Ministry of Coal, Government of India",
        "publication_date": "2023-01-20",
        "source_url": "https://coal.nic.in/policies/supply-allocation-framework",
        "is_synthetic": False,
        "sections": [
            {
                "section": "Section 1.2: Fuel Supply Agreement (FSA) Priority Tiers",
                "page_number": 5,
                "content": (
                    "Under the National Coal Distribution Policy, regulated power utilities holding long-term Power Purchase Agreements (PPAs) "
                    "enjoy Tier-1 allocation priority across Coal India Limited (CIL) subsidiaries (NCL, SECL, MCL, ECL, BCCL). "
                    "During nationwide supply deficits, railway rake loading priority is strictly allocated to plants having less than 5 days of fuel reserve."
                ),
            },
            {
                "section": "Section 3.5: Alternative Coal Source Rerouting Protocols",
                "page_number": 19,
                "content": (
                    "In the event of an declared force majeure at a primary captive mine, a thermal station may petition the Inter-Ministerial Sub-Group "
                    "for emergency transfer of coal allocations from secondary CIL subsidiaries. "
                    "Emergency bridge linkage approvals typically require 48 to 96 hours for administrative validation and railway freight scheduling."
                ),
            },
        ],
    },

    # ── 4. Synthetic Operational Procedure Documents (INV-003) ────────
    {
        "document_id": "sop_synth_001_unloading",
        "title": "[SYNTHETIC DEMO DOCUMENT] SOP-01: Coal Rake Railhead Emergency Unloading Protocol",
        "publisher": "NEXUS Synthetic Demonstration Repository",
        "publication_date": "2024-01-01",
        "source_url": "synthetic://nexus/sop-01-railhead-unloading",
        "is_synthetic": True,
        "sections": [
            {
                "section": "Clause 1.0: Emergency Track Hopper Congestion Relief",
                "page_number": 1,
                "content": (
                    "[SYNTHETIC DEMO DOCUMENT] When wagon tippler availability drops below 50% during peak receipt periods, "
                    "the site fuel logistics engineer must activate manual side-discharge bottom discharge chute protocols within 60 minutes. "
                    "Target unloading turnaround time is 3.5 hours per 58-wagon BOXN rake to prevent demurrage penalties and rail congestion."
                ),
            },
        ],
    },
    {
        "document_id": "sop_synth_002_drainage",
        "title": "[SYNTHETIC DEMO DOCUMENT] SOP-02: Pre-Monsoon Coal Yard Drainage & Moisture Mitigation",
        "publisher": "NEXUS Synthetic Demonstration Repository",
        "publication_date": "2024-01-01",
        "source_url": "synthetic://nexus/sop-02-yard-drainage",
        "is_synthetic": True,
        "sections": [
            {
                "section": "Clause 2.1: Heavy Rainfall Coal Slurry Prevention",
                "page_number": 2,
                "content": (
                    "[SYNTHETIC DEMO DOCUMENT] If rainfall exceeds 65 mm in 24 hours, coal stockpiles must be compacted with bulldozers "
                    "to maintain a 15-degree runoff slope. Sump pumps at the crusher house must run continuously to prevent fines buildup and pulverizer clogging."
                ),
            },
        ],
    },
    {
        "document_id": "sop_synth_003_islanding",
        "title": "[SYNTHETIC DEMO DOCUMENT] SOP-03: Forced Generation Back-down & Islanding Procedure",
        "publisher": "NEXUS Synthetic Demonstration Repository",
        "publication_date": "2024-01-01",
        "source_url": "synthetic://nexus/sop-03-generation-backdown",
        "is_synthetic": True,
        "sections": [
            {
                "section": "Clause 3.2: Controlled Ramp-Down under Coal Shortage",
                "page_number": 1,
                "content": (
                    "[SYNTHETIC DEMO DOCUMENT] When active fuel inventory is below 48 hours and no incoming rake is in transit, "
                    "the shift in-charge must initiate a controlled 3% per minute thermal ramp-down to Technical Minimum Generation (55% MCR) "
                    "in coordination with State Load Despatch Centre (SLDC)."
                ),
            },
        ],
    },
    {
        "document_id": "sop_synth_004_conveyor",
        "title": "[SYNTHETIC DEMO DOCUMENT] SOP-04: Captive Pit-Head Conveyor Belt Outage Response",
        "publisher": "NEXUS Synthetic Demonstration Repository",
        "publication_date": "2024-01-01",
        "source_url": "synthetic://nexus/sop-04-conveyor-outage",
        "is_synthetic": True,
        "sections": [
            {
                "section": "Clause 4.1: Cross-Pit Road Haulage Activation",
                "page_number": 3,
                "content": (
                    "[SYNTHETIC DEMO DOCUMENT] Upon failure of the primary overland conveyor system (OCS) connecting the pit-head mine to plant bunker bins, "
                    "emergency road tipper trucks (35-tonne capacity) must be mobilized within 2 hours to sustain at least 60% of hourly boiler burn rate."
                ),
            },
        ],
    },
    {
        "document_id": "sop_synth_005_escalation",
        "title": "[SYNTHETIC DEMO DOCUMENT] SOP-05: Critical Fuel Stock Reserve Declaration & Escalation SOP",
        "publisher": "NEXUS Synthetic Demonstration Repository",
        "publication_date": "2024-01-01",
        "source_url": "synthetic://nexus/sop-05-critical-stock-escalation",
        "is_synthetic": True,
        "sections": [
            {
                "section": "Clause 5.1: Multi-Agency Escalation Ladder",
                "page_number": 1,
                "content": (
                    "[SYNTHETIC DEMO DOCUMENT] Stock level triggers: (a) 7 Days: Level-1 Alert to Regional Coal Controller; "
                    "(b) 4 Days: Level-2 Escalation to Ministry of Power Control Room; "
                    "(c) 2 Days: Emergency Inter-Grid Generation Substitution Request to National Load Despatch Centre (NLDC)."
                ),
            },
        ],
    },
]
