(function () {
  const LOCALE_STORAGE_KEY = 'agentsPreferredLocale';

  const createEl = (tag, { className, text, attrs } = {}) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (typeof text === 'string') el.textContent = text;
    if (attrs) {
      Object.entries(attrs).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          el.setAttribute(key, value);
        }
      });
    }
      const getStoredLocale = () => {
        try {
          return window.localStorage ? window.localStorage.getItem(LOCALE_STORAGE_KEY) : null;
        } catch (error) {
          return null;
        }
      };

      const storeLocale = (locale) => {
        try {
          if (window.localStorage) {
            window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
          }
        } catch (error) {
          // Ignore storage errors (private browsing, etc.).
        }
      };

    return el;
  };

  const applyText = (strings, selector, path) => {
    const target = document.querySelector(selector);
    if (!target) return;
    const value = path.split('.').reduce((acc, key) => (acc ? acc[key] : undefined), strings);
    if (typeof value === 'string') {
      target.textContent = value;
    }
  };

  const buildSelectLabel = (labelText, options = []) => {
    const wrapper = createEl('label');
    wrapper.appendChild(createEl('span', { text: labelText }));
    const select = createEl('select');
    options.forEach((optionText) => {
      select.appendChild(createEl('option', { text: optionText }));
    });
    wrapper.appendChild(select);
    return wrapper;
  };

  const renderSpecializedAgents = (data) => {
    const grid = document.getElementById('specialized-grid');
    if (!grid) return;
    grid.innerHTML = '';
    data.forEach((agent) => {
      const card = createEl('article', { className: 'special-card' });
      const header = createEl('header');
      header.appendChild(createEl('h3', { text: agent.title }));
      header.appendChild(createEl('span', { className: 'badge', text: agent.badge }));
      card.appendChild(header);
      card.appendChild(createEl('p', { text: agent.description }));
      const list = createEl('ul', { className: 'trigger-list' });
      agent.bullets.forEach((bullet) => {
        list.appendChild(createEl('li', { text: bullet }));
      });
      card.appendChild(list);
      grid.appendChild(card);
    });
  };

  const renderPromptConsole = (data) => {
    const container = document.getElementById('prompt-console');
    if (!container) return;
    container.innerHTML = '';

    const entry = createEl('article', { className: 'prompt-block prompt-entry' });

    const promptField = createEl('label', { className: 'prompt-field' });
    promptField.appendChild(createEl('span', { text: data.textLabel }));
    const textarea = createEl('textarea');
    textarea.rows = data.textareaRows || 4;
    textarea.placeholder = data.placeholder;
    textarea.setAttribute('aria-label', data.ariaLabel || data.textLabel);
    promptField.appendChild(textarea);
    entry.appendChild(promptField);

    const meta = createEl('div', { className: 'prompt-meta' });
    meta.appendChild(buildSelectLabel(data.routeLabel, data.routeOptions || []));
    meta.appendChild(buildSelectLabel(data.executionLabel, data.executionOptions || []));
    entry.appendChild(meta);

    const chipRow = createEl('div', { className: 'chip-row' });
    (data.macros || []).forEach((macro) => {
      chipRow.appendChild(createEl('button', { text: macro }));
    });
    entry.appendChild(chipRow);

    const actions = createEl('div', { className: 'prompt-actions' });
    const micButton = createEl('button', {
      className: 'mic-toggle',
      attrs: { 'aria-label': data.micLabel }
    });
    micButton.appendChild(createEl('span', { className: 'mic-icon', text: '🎙' }));
    micButton.appendChild(createEl('span', { text: data.micLabel }));
    micButton.appendChild(createEl('small', { text: data.micSubtext }));
    actions.appendChild(micButton);

    const waveform = createEl('div', {
      className: 'waveform mini',
      attrs: { 'aria-label': data.waveformAria, role: 'img' }
    });
    for (let i = 0; i < 8; i += 1) {
      waveform.appendChild(createEl('span'));
    }
    actions.appendChild(waveform);

    actions.appendChild(createEl('button', { className: 'toolbar-btn', text: data.sendButton }));
    entry.appendChild(actions);

    entry.appendChild(createEl('p', { className: 'prompt-footnote muted', text: data.footnote }));
    container.appendChild(entry);
  };

  const renderStats = (stats) => {
    const wrap = document.getElementById('agent-stats');
    if (!wrap) return;
    wrap.innerHTML = '';
    stats.forEach((stat) => {
      const card = createEl('article', { className: 'card' });
      card.appendChild(createEl('strong', { text: stat.title }));
      card.appendChild(createEl('p', { text: stat.description }));
      wrap.appendChild(card);
    });
  };

  const renderAgentGrid = (agents) => {
    const grid = document.getElementById('agent-grid');
    if (!grid) return;
    grid.innerHTML = '';
    agents.forEach((agent) => {
      const card = createEl('article', { className: 'agent-card panel' });
      const header = createEl('header');
      const info = createEl('div');
      info.appendChild(createEl('h3', { text: agent.title }));
      info.appendChild(createEl('p', { text: agent.description }));
      header.appendChild(info);
      header.appendChild(createEl('span', { className: agent.badgeClass, text: agent.badgeText }));
      card.appendChild(header);
      const list = createEl('ul');
      agent.metrics.forEach((metric) => {
        const item = createEl('li');
        item.appendChild(createEl('span', { text: metric.label }));
        item.appendChild(createEl('strong', { text: metric.value }));
        list.appendChild(item);
      });
      card.appendChild(list);
      const footer = createEl('footer');
      footer.appendChild(createEl('a', {
        text: agent.link.text,
        attrs: { href: agent.link.href }
      }));
      card.appendChild(footer);
      grid.appendChild(card);
    });
  };

  const renderInsights = (insights) => {
    const headRow = document.getElementById('insights-head');
    const body = document.getElementById('insights-body');
    if (!headRow || !body) return;
    headRow.innerHTML = '';
    body.innerHTML = '';

    (insights.columns || []).forEach((column) => {
      headRow.appendChild(createEl('th', { text: column }));
    });

    (insights.rows || []).forEach((row) => {
      const tr = createEl('tr');
      tr.appendChild(createEl('td', { text: row.time }));
      tr.appendChild(createEl('td', { text: row.agent }));
      tr.appendChild(createEl('td', { text: row.signal }));
      const severityCell = createEl('td');
      severityCell.appendChild(createEl('span', {
        className: `severity ${row.severity.class}`,
        text: row.severity.label
      }));
      tr.appendChild(severityCell);
      tr.appendChild(createEl('td', { text: row.action }));
      body.appendChild(tr);
    });
  };

  document.addEventListener('DOMContentLoaded', () => {
    const resources = window.RESOURCE_STRINGS;
    if (!resources || !resources.locales) return;

    const localeEntries = Object.entries(resources.locales);
    if (!localeEntries.length) return;

    const languageSelect = document.getElementById('locale-select');
    if (languageSelect) {
      languageSelect.innerHTML = '';
      localeEntries.forEach(([code, data]) => {
        languageSelect.appendChild(createEl('option', {
          text: data.languageName || code.toUpperCase(),
          attrs: { value: code }
        }));
      });
    }

    const resolveInitialLocale = () => {
      const stored = getStoredLocale();
      if (stored && resources.locales[stored]) return stored;
      if (resources.defaultLocale && resources.locales[resources.defaultLocale]) {
        return resources.defaultLocale;
      }
      return localeEntries[0][0];
    };

    const updateCopy = (strings) => {
      if (!strings) return;
      applyText(strings, '[data-res="languageSwitcher.label"]', 'languageSwitcher.label');
      applyText(strings, '[data-res="languageSwitcher.helper"]', 'languageSwitcher.helper');
      applyText(strings, '[data-res="languageSwitcher.ariaLabel"]', 'languageSwitcher.ariaLabel');
      applyText(strings, '[data-res="promptConsole.heading"]', 'promptConsole.heading');
      applyText(strings, '[data-res="promptConsole.description"]', 'promptConsole.description');
      applyText(strings, '[data-res="promptConsole.badge"]', 'promptConsole.badge');
      applyText(strings, '[data-res="insights.heading"]', 'insights.heading');
      applyText(strings, '[data-res="insights.export"]', 'insights.exportLabel');
      if (languageSelect) {
        const ariaText = strings.languageSwitcher?.ariaLabel || strings.languageSwitcher?.label || 'Language selector';
        languageSelect.setAttribute('aria-label', ariaText);
      }
    };

    const renderAll = (strings) => {
      updateCopy(strings);
      renderSpecializedAgents(strings.specializedAgents || []);
      renderPromptConsole(strings.promptConsole || {});
      renderStats(strings.agentStats || []);
      renderAgentGrid(strings.agentCards || []);
      renderInsights(strings.insights || { columns: [], rows: [] });
    };

    const setLocale = (locale) => {
      const bundle = resources.locales[locale];
      if (!bundle) return;
      document.documentElement.setAttribute('lang', locale);
      if (languageSelect) {
        languageSelect.value = locale;
      }
      storeLocale(locale);
      renderAll(bundle);
    };

    if (languageSelect) {
      languageSelect.addEventListener('change', (event) => {
        setLocale(event.target.value);
      });
    }

    setLocale(resolveInitialLocale());
  });
})();
