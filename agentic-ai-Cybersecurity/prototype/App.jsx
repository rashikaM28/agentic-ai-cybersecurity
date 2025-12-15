import React, { useState } from "react";
import "./assets/style.css";

const pages = [
  "Dashboard",
  "Agents Overview",
  "Logs & Reports",
  "Settings",
  "Anomaly Detection Agent",
  "Malware Signature Agent",
  "Network Analysis Agent",
  "User Behavior Agent",
];

function Sidebar({ onNavigate, current }) {
  return (
    <aside>
      <nav>
        <ul>
          <li><button onClick={() => onNavigate("Dashboard")} className={current==="Dashboard"?"active":undefined}>Home</button></li>
          <li><button onClick={() => onNavigate("Agents Overview")} className={current==="Agents Overview"?"active":undefined}>Agents Overview</button></li>
          <li><button onClick={() => onNavigate("Logs & Reports")} className={current==="Logs & Reports"?"active":undefined}>Logs & Reports</button></li>
          <li><button onClick={() => onNavigate("Settings")} className={current==="Settings"?"active":undefined}>Settings</button></li>
        </ul>
      </nav>
    </aside>
  );
}

function Header() {
  return (
    <header>
      <h1>Cybersecurity Multi-Agent System</h1>
      <div className="alerts">Global Alerts: <span id="global-alerts">None</span></div>
      <div className="profile">User: <span id="user-profile">admin</span></div>
    </header>
  );
}

function Footer() {
  return (
    <footer>
      <div>Compliance Status: <span id="compliance-status">Compliant</span></div>
      <div>System Health: <span id="system-health">Healthy</span></div>
      <div>Azure Integration: <span id="azure-status">Connected</span></div>
    </footer>
  );
}

function Dashboard() {
  return (
    <main>
      <section className="threat-map">
        <h2>Global Threat Map</h2>
        <div id="threat-visualization">[Map Placeholder]</div>
      </section>
      <section className="summary-cards">
        <div className="card">Total anomalies detected: <span id="anomaly-count">0</span></div>
        <div className="card">Malware signatures matched: <span id="malware-count">0</span></div>
        <div className="card">Suspicious network events: <span id="network-count">0</span></div>
        <div className="card">User behavior deviations: <span id="user-deviation-count">0</span></div>
      </section>
      <section className="workflow-canvas">
        <h2>Workflow Canvas</h2>
        <div id="canvas">[Drag-and-drop orchestration placeholder]</div>
      </section>
    </main>
  );
}

function AgentsOverview({ onNavigate }) {
  return (
    <main>
      <ul>
        <li><button onClick={() => onNavigate("Anomaly Detection Agent")}>Anomaly Detection Agent</button></li>
        <li><button onClick={() => onNavigate("Malware Signature Agent")}>Malware Signature Agent</button></li>
        <li><button onClick={() => onNavigate("Network Analysis Agent")}>Network Analysis Agent</button></li>
        <li><button onClick={() => onNavigate("User Behavior Agent")}>User Behavior Agent</button></li>
      </ul>
    </main>
  );
}

function LogsReports() {
  return (
    <main>
      <section>
        <h2>System Logs</h2>
        <table>
          <thead><tr><th>Timestamp</th><th>Event</th><th>Severity</th></tr></thead>
          <tbody>
            <tr><td>2025-12-05 10:00</td><td>Agent started</td><td>Info</td></tr>
            <tr><td>2025-12-05 09:55</td><td>Anomaly detected</td><td>Warning</td></tr>
            <tr><td>2025-12-05 09:50</td><td>Malware signature updated</td><td>Info</td></tr>
          </tbody>
        </table>
      </section>
      <section>
        <h2>Reports</h2>
        <ul>
          <li><a href="#">Daily Threat Report (PDF)</a></li>
          <li><a href="#">Weekly Activity Summary (PDF)</a></li>
          <li><a href="#">Export All Logs (CSV)</a></li>
        </ul>
      </section>
    </main>
  );
}

function Settings() {
  return (
    <main>
      <section>
        <h2>General</h2>
        <div>
          <label>System Name: <input type="text" defaultValue="Cybersecurity Multi-Agent System" /></label>
        </div>
        <div>
          <label>Timezone: <select defaultValue="UTC"><option>UTC</option><option>PST</option><option>EST</option></select></label>
        </div>
      </section>
      <section>
        <h2>Notifications</h2>
        <div>
          <label><input type="checkbox" defaultChecked /> Enable Email Alerts</label>
        </div>
        <div>
          <label><input type="checkbox" /> Enable SMS Alerts</label>
        </div>
      </section>
      <section>
        <h2>Integration</h2>
        <div>
          <label>Azure Integration: <input type="checkbox" defaultChecked /></label>
        </div>
        <div>
          <label>Defender Sync: <input type="checkbox" /></label>
        </div>
      </section>
      <section>
        <h2>Security</h2>
        <div>
          <label>Multi-Factor Authentication: <input type="checkbox" defaultChecked /></label>
        </div>
        <div>
          <label>Password Policy: <select defaultValue="Strong"><option>Strong</option><option>Medium</option><option>Weak</option></select></label>
        </div>
      </section>
      <button>Save Settings</button>
    </main>
  );
}

function AnomalyAgent() {
  return (
    <main>
      <header><h2>Anomaly Detection Agent</h2><span>Status: <span id="agent-status">Active</span></span></header>
      <section>
        <h3>Recent Anomalies</h3>
        <table>
          <thead><tr><th>Timestamp</th><th>Source</th><th>Severity</th></tr></thead>
          <tbody>
            <tr><td>2025-12-05 10:00</td><td>Firewall</td><td>High</td></tr>
            <tr><td>2025-12-05 09:45</td><td>Endpoint</td><td>Medium</td></tr>
          </tbody>
        </table>
      </section>
      <section>
        <h3>Trend Graph</h3>
        <div id="trend-graph">[Graph Placeholder]</div>
      </section>
      <section>
        <h3>Configuration Panel</h3>
        <div>Threshold: <input type="number" defaultValue="5" /></div>
        <div>Detection Model: <select><option>Isolation Forest</option><option>Autoencoder</option></select></div>
      </section>
      <footer>
        <button>Export Logs</button>
        <span>Azure Sentinel Integration: Enabled</span>
      </footer>
    </main>
  );
}

function MalwareAgent() {
  return (
    <main>
      <header><h2>Malware Signature Agent</h2><span>Signature DB Version: <span id="db-version">2.1.0</span></span></header>
      <section>
        <h3>Detection Summary</h3>
        <div>Matches: <span id="match-count">3</span></div>
        <div>Quarantined Files: <span id="quarantine-count">2</span></div>
      </section>
      <section>
        <h3>Signature Database Viewer</h3>
        <div>Latest Updates: <span id="latest-update">2025-12-05</span></div>
        <div>Categories: <span id="categories">Trojan, Worm, Ransomware</span></div>
      </section>
      <section>
        <h3>Malware Families Detected</h3>
        <div id="malware-bar-chart">[Bar Chart Placeholder]</div>
      </section>
      <footer>
        <button>Update Signatures</button>
        <button>Export to Defender</button>
      </footer>
    </main>
  );
}

function NetworkAgent() {
  return (
    <main>
      <header><h2>Network Analysis Agent</h2><span>Traffic Monitoring: <span id="monitor-status">Active</span></span></header>
      <section>
        <h3>Traffic Heatmap</h3>
        <div id="traffic-heatmap">[Heatmap Placeholder]</div>
      </section>
      <section>
        <h3>Protocol Breakdown</h3>
        <div id="protocol-pie-chart">[Pie Chart Placeholder]</div>
      </section>
      <section>
        <h3>Alerts Panel</h3>
        <div id="alerts-panel">Flagged connections: <span id="flagged-count">1</span></div>
      </section>
      <footer>
        <span>Azure Monitor Integration: Enabled</span>
      </footer>
    </main>
  );
}

function UserAgent() {
  return (
    <main>
      <header><h2>User Behavior Agent</h2><span>Baseline Model Version: <span id="model-version">1.0.3</span></span></header>
      <section>
        <h3>Behavior Deviation Graph</h3>
        <div id="deviation-graph">[Graph Placeholder]</div>
      </section>
      <section>
        <h3>User Profiles Table</h3>
        <table>
          <thead><tr><th>User</th><th>Risk Score</th></tr></thead>
          <tbody>
            <tr><td>alice</td><td>7.2</td></tr>
            <tr><td>bob</td><td>3.1</td></tr>
          </tbody>
        </table>
      </section>
      <section>
        <h3>Configuration Panel</h3>
        <div>Baseline Update: <button>Update</button></div>
        <div>Threshold: <input type="number" defaultValue="5" /></div>
      </section>
      <footer>
        <button>Export Incidents to Sentinel</button>
      </footer>
    </main>
  );
}

export default function App() {
  const [page, setPage] = useState("Dashboard");
  let content;
  switch (page) {
    case "Dashboard": content = <Dashboard />; break;
    case "Agents Overview": content = <AgentsOverview onNavigate={setPage} />; break;
    case "Logs & Reports": content = <LogsReports />; break;
    case "Settings": content = <Settings />; break;
    case "Anomaly Detection Agent": content = <AnomalyAgent />; break;
    case "Malware Signature Agent": content = <MalwareAgent />; break;
    case "Network Analysis Agent": content = <NetworkAgent />; break;
    case "User Behavior Agent": content = <UserAgent />; break;
    default: content = <Dashboard />;
  }
  return (
    <div>
      <Header />
      <Sidebar onNavigate={setPage} current={page} />
      {content}
      <Footer />
    </div>
  );
}
