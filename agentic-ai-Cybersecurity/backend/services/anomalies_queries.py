"""KQL queries for UEBA, ML-based, and Security anomalies.
Keep all anomaly-related queries centralized here.
"""

# 24h Sentinel SecurityAlert anomalies (UEBA/ML wording heuristics)
KQL_SECURITY_ALERTS = r"""
SecurityAlert
| where ProductName == "Azure Sentinel"
| where AlertName has_any ("Anomaly", "UEBA", "Machine Learning", "Unusual", "Abnormal")
    or Description has_any ("anomaly", "unusual", "abnormal", "ML")
| where TimeGenerated > ago(24h)
| project TimeGenerated, AlertName, Description, Severity, Entities, CompromisedEntity, ExtendedProperties, ProviderName, ProductName
| extend SourceIP = tostring(ExtendedProperties["SourceIP"]),
         DestinationIP = tostring(ExtendedProperties["DestinationIP"]),
         Location = tostring(ExtendedProperties["Location"]),
         AnomalyScore = todouble(ExtendedProperties["AnomalyScore"]) 
"""

# 24h UEBA-focused alerts
KQL_UEBA = r"""
let uebaAlerts = (
    SecurityAlert
    | where ProductName == "Azure Sentinel"
    | where AlertName has_any ("UEBA", "User and Entity Behavior", "Behavior Analytics")
        or Description has_any ("UEBA", "behavior", "entity")
    | where TimeGenerated > ago(24h)
    | project TimeGenerated, AlertName, Description, Severity, Entities, CompromisedEntity, ExtendedProperties
    | extend User = tostring(ExtendedProperties["User"]),
             Device = tostring(ExtendedProperties["Device"]),
             Geo = tostring(ExtendedProperties["Geo"]),
             AnomalyScore = todouble(ExtendedProperties["AnomalyScore"]) 
);
uebaAlerts
"""

# 24h ML-based anomalies
KQL_ML_BASED = r"""
let mlAlerts = (
    SecurityAlert
    | where ProductName == "Azure Sentinel"
    | where AlertName has_any ("Machine Learning", "ML", "Anomaly")
        or Description has_any ("Machine learning", "ML", "anomaly")
    | where TimeGenerated > ago(24h)
    | project TimeGenerated, AlertName, Description, Severity, Entities, ExtendedProperties
    | extend AnomalyScore = todouble(ExtendedProperties["AnomalyScore"]),
             SourceIP = tostring(ExtendedProperties["SourceIP"]),
             DestinationIP = tostring(ExtendedProperties["DestinationIP"]),
             Location = tostring(ExtendedProperties["Location"]) 
);
mlAlerts
"""
