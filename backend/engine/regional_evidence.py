"""Public context, not verified backup relationships or facility calibration."""
def regional_context():
    return {
        "source":"Lucknow District Administration hospital directory",
        "source_url":"https://lucknow.nic.in/public-utility-category/hospitals/",
        "facilities":[
            {"name":"Civil Hospital","locality":"Hazratganj, Lucknow"},
            {"name":"KGMU","locality":"Chowk, Lucknow"},
            {"name":"SGPGI","locality":"Raebareli Road, Lucknow"},
        ],
        "aggregate_context":{"scope":"Uttar Pradesh DGMH medical reports, first total OPD table",
            "period":"2024-25","opd_attendances":219789312,
            "source_url":"https://dgmh.up.gov.in/"},
        "limitation":"Directory and statewide aggregate context only. These facilities are not the fictional providers, no capacity or dependency is attributed to them, and aggregate attendance cannot calibrate a single hospital or winter risk."
    }
