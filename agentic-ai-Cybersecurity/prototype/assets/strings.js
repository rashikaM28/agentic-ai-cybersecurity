window.RESOURCE_STRINGS = {
  defaultLocale: 'en',
  locales: {
    en: {
      languageName: 'English',
      languageSwitcher: {
        label: 'Language',
        helper: 'Switch the interface copy for your team.',
        ariaLabel: 'Select interface language'
      },
      specializedAgents: [
        {
          title: 'Anomaly Detection Agent',
          badge: 'Drift monitor',
          description: 'Identifies behavioral spikes, credential abuse, and privilege escalations in real time.',
          bullets: [
            'Best for surge and pattern-deviation prompts',
            'Can auto-chain to containment playbooks'
          ]
        },
        {
          title: 'Malware Signature Agent',
          badge: 'Intel fusion',
          description: 'Aggregates sandbox verdicts, reverse-engineering notes, and zero-day indicators.',
          bullets: [
            'Excels at IOC lookups and signature creation',
            'Publishes updates to endpoints in under 2 minutes'
          ]
        },
        {
          title: 'Network Analysis Agent',
          badge: 'Flow intelligence',
          description: 'Reconstructs sessions, tracks lateral movement, and inspects TLS fingerprints for tampering.',
          bullets: [
            'Ideal for exfiltration and routing prompts',
            'Hands captures to packet forensics automatically'
          ]
        },
        {
          title: 'User Behavior Agent',
          badge: 'Persona graph',
          description: 'Maps journeys, syncs with HR changes, and flags insider risk narratives before escalation.',
          bullets: [
            'Use for identity, access, and audit prompts',
            'Feeds contextual dossiers to SecOps briefings'
          ]
        }
      ],
      promptConsole: {
        heading: 'Unified Prompt Console',
        description: 'Type or speak instructions. Voice captures are transcribed instantly and share the same routing logic.',
        badge: 'Voice + text',
        textLabel: 'Text prompt',
        placeholder: 'Summarize the anomalous outbound traffic in EU2 and suggest mitigations.',
        ariaLabel: 'Text prompt input',
        routeLabel: 'Route to agent',
        routeOptions: [
          'Auto-detect (recommended)',
          'Anomaly Detection Agent',
          'Malware Signature Agent',
          'Network Analysis Agent',
          'User Behavior Agent'
        ],
        executionLabel: 'Execution mode',
        executionOptions: ['Dry-run insight', 'Full automation', 'Advisor only'],
        macros: ['Explain anomalies', 'Generate containment', 'Compile audit brief'],
        micLabel: 'Hold to speak',
        micSubtext: 'Noise shield active',
        sendButton: 'Send Prompt',
        footnote: 'Need structured workflows? Use macros above or press the mic button to dictate hands-free.',
        waveformAria: 'Voice activity visualization',
        textareaRows: 6
      },
      agentStats: [
        {
          title: 'Anomaly Coverage',
          description: 'Detects drift, lateral movement, and privilege escalation spikes.'
        },
        {
          title: 'Malware Intel',
          description: 'Live signature ingestion with sandbox detonation evidence.'
        },
        {
          title: 'Network Deep Scan',
          description: 'Flow reconstruction plus TLS fingerprint variance.'
        },
        {
          title: 'User Behavior',
          description: 'Persona graphs, risky journeys, and insider threat signals.'
        }
      ],
      agentCards: [
        {
          title: 'Anomaly Detection',
          description: 'Autonomous drift and spike monitor.',
          badgeText: 'Operational',
          badgeClass: 'badge badge-online',
          metrics: [
            { label: 'Current queue', value: '214 alerts' },
            { label: 'Mean response', value: '1.3 s' },
            { label: 'Confidence', value: '94%' }
          ],
          link: { href: 'anomaly.html', text: 'Open console →' }
        },
        {
          title: 'Malware Signatures',
          description: 'Aggregates intel feeds and sandbox verdicts.',
          badgeText: 'Syncing',
          badgeClass: 'badge',
          metrics: [
            { label: 'New IOCs', value: '68 today' },
            { label: 'Detonation rate', value: '7.8 / min' },
            { label: 'Confidence', value: '89%' }
          ],
          link: { href: 'malware.html', text: 'Open console →' }
        },
        {
          title: 'Network Analysis',
          description: 'Session stitching & anomaly routing.',
          badgeText: 'Operational',
          badgeClass: 'badge badge-online',
          metrics: [
            { label: 'Flows watched', value: '486k' },
            { label: 'Latency', value: '780 ms' },
            { label: 'Confidence', value: '91%' }
          ],
          link: { href: 'network.html', text: 'Open console →' }
        },
        {
          title: 'User Behavior',
          description: 'Identity journeys and anomaly heatmaps.',
          badgeText: 'Adapting',
          badgeClass: 'badge',
          metrics: [
            { label: 'Journeys mapped', value: '32.4k' },
            { label: 'Escalations', value: '42 / hr' },
            { label: 'Confidence', value: '93%' }
          ],
          link: { href: 'user.html', text: 'Open console →' }
        }
      ],
      insights: {
        heading: 'Latest Agent Insights',
        exportLabel: 'Export feed',
        columns: ['Time', 'Agent', 'Signal', 'Severity', 'Linked action'],
        rows: [
          {
            time: '08:44 UTC',
            agent: 'Anomaly Detection',
            signal: 'Credential stuffing surge vs baseline',
            severity: { label: 'High', class: 'high' },
            action: 'Auto-block & notify SecOps'
          },
          {
            time: '08:39 UTC',
            agent: 'Network Analysis',
            signal: 'Outbound data egress spike (Region EU2)',
            severity: { label: 'Medium', class: 'medium' },
            action: 'Quarantine subnet + start capture'
          },
          {
            time: '08:33 UTC',
            agent: 'Malware Signatures',
            signal: 'New cobalt beacons hashed & shared',
            severity: { label: 'Info', class: 'info' },
            action: 'Broadcast IOCs to SIEM'
          },
          {
            time: '08:21 UTC',
            agent: 'User Behavior',
            signal: 'Privileged escalation journey flagged',
            severity: { label: 'High', class: 'high' },
            action: 'Trigger Just-In-Time review'
          }
        ]
      }
    },
    es: {
      languageName: 'Español',
      languageSwitcher: {
        label: 'Idioma',
        helper: 'Elige el idioma de la interfaz.',
        ariaLabel: 'Selecciona el idioma de la interfaz'
      },
      specializedAgents: [
        {
          title: 'Agente de Detección de Anomalías',
          badge: 'Monitor de deriva',
          description: 'Identifica picos de comportamiento, abuso de credenciales y escaladas de privilegios en tiempo real.',
          bullets: [
            'Ideal para picos y prompts de desviación de patrones',
            'Puede encadenar automáticamente libros de contención'
          ]
        },
        {
          title: 'Agente de Firmas de Malware',
          badge: 'Fusión de inteligencia',
          description: 'Agrega veredictos de sandbox, notas de ingeniería inversa e indicadores de día cero.',
          bullets: [
            'Destaca en búsquedas de IOC y creación de firmas',
            'Publica actualizaciones a los endpoints en menos de 2 minutos'
          ]
        },
        {
          title: 'Agente de Análisis de Red',
          badge: 'Inteligencia de flujo',
          description: 'Reconstruye sesiones, rastrea movimiento lateral e inspecciona huellas TLS para detectar manipulación.',
          bullets: [
            'Ideal para prompts de exfiltración y ruteo',
            'Entrega capturas a la forensia de paquetes automáticamente'
          ]
        },
        {
          title: 'Agente de Comportamiento de Usuarios',
          badge: 'Grafo de personas',
          description: 'Mapea recorridos, se sincroniza con cambios de RR. HH. y señala riesgos internos antes de la escalada.',
          bullets: [
            'Úsalo para prompts de identidad, acceso y auditoría',
            'Entrega dosieres contextuales a los informes de SecOps'
          ]
        }
      ],
      promptConsole: {
        heading: 'Consola Unificada de Prompts',
        description: 'Escribe o habla instrucciones. Las capturas de voz se transcriben al instante y comparten la misma lógica de enrutamiento.',
        badge: 'Voz + texto',
        textLabel: 'Prompt de texto',
        placeholder: 'Resume el tráfico saliente anómalo en EU2 y sugiere mitigaciones.',
        ariaLabel: 'Entrada de prompt de texto',
        routeLabel: 'Enrutar al agente',
        routeOptions: [
          'Auto-detectar (recomendado)',
          'Agente de Detección de Anomalías',
          'Agente de Firmas de Malware',
          'Agente de Análisis de Red',
          'Agente de Comportamiento de Usuarios'
        ],
        executionLabel: 'Modo de ejecución',
        executionOptions: ['Insight de prueba', 'Automatización completa', 'Solo asesor'],
        macros: ['Explicar anomalías', 'Generar contención', 'Compilar informe de auditoría'],
        micLabel: 'Mantén para hablar',
        micSubtext: 'Escudo de ruido activo',
        sendButton: 'Enviar prompt',
        footnote: '¿Necesitas flujos estructurados? Usa las macros anteriores o presiona el botón del micrófono para dictar manos libres.',
        waveformAria: 'Visualización de actividad de voz',
        textareaRows: 6
      },
      agentStats: [
        {
          title: 'Cobertura de anomalías',
          description: 'Detecta deriva, movimiento lateral y picos de escalación de privilegios.'
        },
        {
          title: 'Intel de malware',
          description: 'Ingesta firmas en vivo con evidencia de detonaciones en sandbox.'
        },
        {
          title: 'Escaneo profundo de red',
          description: 'Reconstrucción de flujos y variaciones en huellas TLS.'
        },
        {
          title: 'Comportamiento de usuarios',
          description: 'Grafos de personas, recorridos de riesgo y señales de amenazas internas.'
        }
      ],
      agentCards: [
        {
          title: 'Detección de anomalías',
          description: 'Monitor autónomo de deriva y picos.',
          badgeText: 'Operativa',
          badgeClass: 'badge badge-online',
          metrics: [
            { label: 'Cola actual', value: '214 alertas' },
            { label: 'Respuesta media', value: '1.3 s' },
            { label: 'Confianza', value: '94%' }
          ],
          link: { href: 'anomaly.html', text: 'Abrir consola →' }
        },
        {
          title: 'Firmas de malware',
          description: 'Agrega feeds de inteligencia y veredictos de sandbox.',
          badgeText: 'Sincronizando',
          badgeClass: 'badge',
          metrics: [
            { label: 'Nuevos IOC', value: '68 hoy' },
            { label: 'Tasa de detonación', value: '7.8 / min' },
            { label: 'Confianza', value: '89%' }
          ],
          link: { href: 'malware.html', text: 'Abrir consola →' }
        },
        {
          title: 'Análisis de red',
          description: 'Costura sesiones y enruta anomalías.',
          badgeText: 'Operativa',
          badgeClass: 'badge badge-online',
          metrics: [
            { label: 'Flujos observados', value: '486k' },
            { label: 'Latencia', value: '780 ms' },
            { label: 'Confianza', value: '91%' }
          ],
          link: { href: 'network.html', text: 'Abrir consola →' }
        },
        {
          title: 'Comportamiento de usuarios',
          description: 'Recorridos de identidad y mapas de calor.',
          badgeText: 'Adaptándose',
          badgeClass: 'badge',
          metrics: [
            { label: 'Recorridos mapeados', value: '32.4k' },
            { label: 'Escaladas', value: '42 / h' },
            { label: 'Confianza', value: '93%' }
          ],
          link: { href: 'user.html', text: 'Abrir consola →' }
        }
      ],
      insights: {
        heading: 'Últimas perspectivas de agentes',
        exportLabel: 'Exportar feed',
        columns: ['Hora', 'Agente', 'Señal', 'Severidad', 'Acción vinculada'],
        rows: [
          {
            time: '08:44 UTC',
            agent: 'Detección de anomalías',
            signal: 'Aumento de credential stuffing vs referencia',
            severity: { label: 'Alta', class: 'high' },
            action: 'Bloqueo automático y aviso a SecOps'
          },
          {
            time: '08:39 UTC',
            agent: 'Análisis de red',
            signal: 'Pico de egreso de datos (Región EU2)',
            severity: { label: 'Media', class: 'medium' },
            action: 'Cuarentena de subred + inicio de captura'
          },
          {
            time: '08:33 UTC',
            agent: 'Firmas de malware',
            signal: 'Nuevos beacons de cobalt hashados y compartidos',
            severity: { label: 'Info', class: 'info' },
            action: 'Difundir IOC al SIEM'
          },
          {
            time: '08:21 UTC',
            agent: 'Comportamiento de usuarios',
            signal: 'Recorrido con escalación privilegiada marcado',
            severity: { label: 'Alta', class: 'high' },
            action: 'Disparar revisión Just-In-Time'
          }
        ]
      }
    }
  }
};
