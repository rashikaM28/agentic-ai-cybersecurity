(function () {
  const NAV_ITEMS = [
    { key: "dashboard", href: "index.html", label: "Dashboard", icon: "🏠" },
    { key: "agents", href: "agents.html", label: "Agents", icon: "🤖" },
    { key: "logs", href: "logs.html", label: "Logs", icon: "📄" },
    { key: "settings", href: "settings.html", label: "Settings", icon: "⚙️" }
  ];

  function buildNavigation(activeKey) {
    return NAV_ITEMS.map(({ key, href, label, icon }) => {
      const isActive = key === activeKey;
      const classes = [isActive ? "active" : ""].filter(Boolean).join(" ");
      return `
        <li>
          <a href="${href}" data-key="${key}"${classes ? ` class="${classes}"` : ""}>
            <span>${icon}</span>
            ${label}
          </a>
        </li>`;
    }).join("");
  }

  function renderHeader() {
    const mountPoint = document.getElementById("app-header");
    if (!mountPoint) {
      return;
    }

    const activeKey = document.body.dataset.active || "dashboard";
    const alerts = document.body.dataset.alerts || "None";
    const user = document.body.dataset.user || "admin";

    const navId = "primary-nav";
    const header = document.createElement("header");
    header.className = "header-bar";
    header.innerHTML = `
      <div class="brand">
        <span>
          <svg id="cyber-svg" width="38" height="38" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" style="transition:transform 0.2s;cursor:pointer;">
            <circle cx="24" cy="24" r="22" fill="#fff" stroke="#7f5af0" stroke-width="2"/>
            <rect x="14" y="20" width="20" height="14" rx="4" fill="#f8f8fc" stroke="#ff4b5c" stroke-width="2"/>
            <rect x="20" y="26" width="8" height="6" rx="2" fill="#7f5af0"/>
            <circle cx="24" cy="23" r="3" fill="#ff4b5c"/>
            <rect x="21.5" y="13" width="5" height="8" rx="2.5" fill="#fff" stroke="#7f5af0" stroke-width="2"/>
          </svg>
        </span>
        <span>Cybersecurity Multi-Agent System</span>
      </div>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="${navId}">
        <span class="nav-toggle__icon" aria-hidden="true"></span>
        <span class="nav-toggle__label">Navigation</span>
      </button>
      <nav class="top-nav" id="${navId}" aria-label="Primary navigation" data-nav-state="closed">
        <div class="nav-panel">
          <ul>
            ${buildNavigation(activeKey)}
          </ul>
        </div>
      </nav>
      <div class="status-group">
        <div class="alerts">Global Alerts: <span id="global-alerts">${alerts}</span></div>
        <div class="profile">User: <span id="user-profile">${user}</span></div>
      </div>`;

    mountPoint.replaceWith(header);

    const cyberSvg = header.querySelector("#cyber-svg");
    if (cyberSvg) {
      cyberSvg.addEventListener("mouseenter", () => {
        cyberSvg.style.transform = "scale(1.12) rotate(-6deg)";
      });
      cyberSvg.addEventListener("mouseleave", () => {
        cyberSvg.style.transform = "";
      });
    }

    const topNav = header.querySelector(".top-nav");
    const navToggle = header.querySelector(".nav-toggle");
    let manualOpen = false;
    let hoverTimeout;

    const setNavState = (open, { manual = false } = {}) => {
      if (!topNav || !navToggle) {
        return;
      }
      topNav.dataset.navState = open ? "open" : "closed";
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (!manual && manualOpen && !open) {
        return;
      }
      if (manual) {
        manualOpen = open;
      }
    };

    const closeIfAllowed = () => {
      if (!manualOpen) {
        setNavState(false);
      }
    };

    navToggle?.addEventListener("click", () => {
      manualOpen = !manualOpen;
      setNavState(manualOpen, { manual: true });
    });

    navToggle?.addEventListener("mouseenter", () => {
      if (!manualOpen) {
        setNavState(true);
      }
    });

    navToggle?.addEventListener("mouseleave", () => {
      if (!manualOpen) {
        closeIfAllowed();
      }
    });

    navToggle?.addEventListener("focus", () => {
      if (!manualOpen) {
        setNavState(true);
      }
    });

    navToggle?.addEventListener("blur", () => {
      if (!manualOpen) {
        closeIfAllowed();
      }
    });

    topNav?.addEventListener("mouseenter", () => {
      if (hoverTimeout) {
        window.clearTimeout(hoverTimeout);
      }
      setNavState(true);
    });

    topNav?.addEventListener("mouseleave", () => {
      if (hoverTimeout) {
        window.clearTimeout(hoverTimeout);
      }
      hoverTimeout = window.setTimeout(() => {
        closeIfAllowed();
      }, 140);
    });

    topNav?.addEventListener("focusin", () => {
      setNavState(true);
    });

    topNav?.addEventListener("focusout", (event) => {
      if (!topNav.contains(event.relatedTarget)) {
        closeIfAllowed();
      }
    });

    document.addEventListener("click", (event) => {
      if (!header.contains(event.target)) {
        manualOpen = false;
        setNavState(false, { manual: true });
      }
    });

    window.matchMedia("(max-width: 900px)").addEventListener("change", () => {
      manualOpen = false;
      setNavState(false, { manual: true });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderHeader);
  } else {
    renderHeader();
  }
})();
