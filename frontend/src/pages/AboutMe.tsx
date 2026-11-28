import ReactMarkdown from 'react-markdown'

const DEV_BIO = `Desenvolvedor Python com foco em backend, automação e IA aplicada.
Gosto de entender o problema de negócio antes de construir a solução. Hoje, na Revio, desenvolvo APIs com FastAPI, automações de extração de dados (web scraping, PDFs e XMLs), integrações com LLMs e pipelines de CI/CD com Azure DevOps. Antes disso, atuei por cerca de 3 anos com automação de processos em grandes empresas, onde aprendi a documentar, sustentar e escalar soluções em produção.
Trabalho bem em equipe, já apoiei a coordenação técnica de colegas e tenho facilidade para conversar com as áreas de negócio.
Principais ferramentas: Python, FastAPI, Docker e Azure DevOps. Em estudo: Kubernetes, AWS e Elasticsearch. Inglês intermediário. Formado em Análise e Desenvolvimento de Sistemas pela FATEC São Caetano do Sul.`

const DEV_EXPERIENCE = [
  {
    company: 'REVIO Tecnologia',
    role: 'Desenvolvedor Python Pleno',
    period: 'set. 2025 — o momento',
    location: 'São Paulo, Brasil',
    highlights: [
      'Estruturei a arquitetura de DevOps do time com Azure DevOps e Azure Pipelines: CI/CD com builds, testes e deploys automatizados, buscando padronização e confiabilidade nas entregas de modelo A/B e canário.',
      'Integro LLMs e desenvolvo soluções com RAG e Elasticsearch para classificação, atendimento e análise de informações.',
      'Containerizo e orquestro aplicações com Docker e Docker Compose e dou suporte técnico ao time.',
      'Atuo próximo das áreas de negócio, identificando oportunidades de automação e transformando necessidades em soluções escaláveis.',
    ],
  },
  {
    company: 'REVIO Tecnologia',
    role: 'Desenvolvedor Python Jr',
    period: 'set. 2024 — set. 2025',
    location: 'Presencial',
    highlights: [
      'Desenvolvi soluções de IA e automação com Python, web scraping (BeautifulSoup) e processamento automatizado de PDFs e XMLs, do mapeamento à implementação end-to-end.',
      'Criei APIs assíncronas com FastAPI, aplicando POO e boas práticas, com foco em escalabilidade, manutenção e reutilização.',
    ],
  },
  {
    company: 'DiRWA',
    role: 'Analista de Sistema',
    period: 'set. 2023 — out. 2024',
    location: 'Remoto',
    highlights: [
      'Gestão de releases: validação de automações e publicação no ambiente de produção.',
      'Sustentação de processos e organização dos chamados no ServiceNow e no Automation HUB.',
      'Análise do Control Room da plataforma de RPA para acompanhar execuções e tratar ocorrências.',
      'Comunicação com clientes e parceiros sobre status e ocorrências.',
    ],
  },
  {
    company: 'Lojas Renner S.A.',
    role: 'RPA Consultant (Estágio)',
    period: 'jan. 2022 — set. 2023',
    location: 'Porto Alegre, RS, Brasil',
    highlights: [
      'Gestão de releases: importação de automações entre os ambientes de produção, desenvolvimento e homologação.',
      'Sustentação de processos e validação de automações antes da subida para produção, com análise do Control Room.',
      'Organização dos pedidos no ServiceNow, integrado ao Azure.',
      'Desenvolvimento da automação de cadastro de novas ordens e da população de fila no Qualitor, com elaboração de SDDs e walkthroughs.',
    ],
  },
]

const PROJECT_DESCRIPTION = `O **DocMind IA** é uma aplicação de análise inteligente de documentos que permite fazer perguntas em linguagem natural sobre PDFs, planilhas Excel e CSVs. O sistema utiliza **RAG (Retrieval-Augmented Generation)** para indexar o conteúdo dos documentos, gerar embeddings e recuperar trechos relevantes para fundamentar as respostas do LLM.

**Principais recursos:**
- Upload e indexação de PDFs, Excel (.xlsx, .xls) e CSV
- Chat com streaming de tokens (Server-Sent Events)
- Grounding e verificação de citações nas respostas
- Analytics visual para dados tabulares (gráficos de barras, linhas, dispersão, pizza)
- Autenticação JWT com limite diário de tokens
- Histórico de conversas por documento

**Stack técnica:**
- Backend: FastAPI (Python), ChromaDB (vector store), Pydantic
- IA: Múltiplos provedores (OpenAI, Gemini, Ollama, HuggingFace, NVIDIA)
- Frontend: React 18, TypeScript, Vite, React Router, React Markdown
- Deploy: Docker, Azure DevOps Pipelines`

const PDI_CONTENT = {
  historia: `**Antes de 2023**
Profissional: Trabalhei durante 1 ano e 4 meses como Jovem Aprendiz na Expedição e 1 ano e 9 meses como estagiário na Renner, desenvolvendo automações com Blueprism.
Acadêmico: Fiz 2 cursos de Jovem Aprendiz, depois comecei a faculdade de ADS, fiz alguns cursos de SQL, PHP, lógicas de programação pela Udemy.
Pessoal: Comecei a morar sozinho, fazia livestreams, tirava fotos por hobby, adotei uma gata (chamada Lilith).

**2023–2024**
Profissional: Trabalhei durante 1 ano e 2 meses como Analista de Sistemas na Dirwa. Em seguida, fui contratado na REVIO como Desenvolvedor Jr.
Acadêmico: Continuei cursando a faculdade e comecei a desenvolver o TCC (PAP) que foi uma Rede social para Gamers.
Pessoal: Fiz a minha primeira viagem para o Rio de Janeiro, visitei um museu, iniciei a frequentar a academia.

**2025**
Profissional: Fui promovido a Desenvolvedor Python Jr II. Desenvolvi e ajustei APIs utilizadas pelo time, além de criar scrapings e aplicar metodologias ágeis nas extrações processuais.
Acadêmico: Concluí a faculdade de ADS e aprofundei estudos em Bancos de Dados (relacionais e não-relacionais), FastAPI e mineração de dados.
Pessoal: Assisti um show de WWE, visitei uma escola de samba (quase desfilei), comprei minha primeira moto e viajei com amigos.

**Hoje (2026)**
Profissional: Continuo desenvolvendo as extrações de dados tributários e criei a arquitetura do banco de dados de gerenciamento de clientes.
Acadêmico: Fiz estudos relacionados a Scrapings e iniciei um curso de CI/CD.
Pessoal: Comecei a praticar boxe, foquei em saúde e alimentação, fortaleci a fé e pretendo viajar para o Nordeste para visitar minha mãe.`,

  goldenCircle: {
    why: `**Propósito:** Transformar problemas complexos de dados e sistemas em arquiteturas eficientes, automatizadas e escaláveis, simplificando processos e gerando impacto real no negócio.`,
    how: `**Valores:** Através da autonomia técnica, busca contínua por boas práticas (Arquitetura e DevOps) e colaboração ativa com o time — compartilhando conhecimento, otimizando códigos e apoiando a evolução de todos.`,
    what: `**Entregas:** Projetos de engenharia de dados e extrações (scraping), arquiteturas de banco de dados resilientes e fluxos automatizados de CI/CD que garantem entregas rápidas, escaláveis e sem gargalos.`,
  },

  competencias: {
    tenho: [
      'Visão de processos',
      'Visão analítica',
      'Capacidade de execução',
      'Visão de negócio',
      'Conhecimento técnico da operação',
    ],
    desenvolvendo: [
      'Liderança técnica',
      'Tomada de decisão',
      'Visão estratégica',
      'Visão de projetos',
      'Comunicação',
    ],
    adquirir: [
      'Gestão por indicadores',
      'Documentação',
      'Gestão de tempo',
      'Apresentação de resultados',
      'Tomada de decisão baseada em dados',
    ],
  },

  planoCarreira: [
    { periodo: 'Agora (0–3 meses)', profissional: 'Assumir responsabilidades técnicas; Aumentar visibilidade processuais', academico: 'Aprenda ML & Cloud; Aplicação prática', pessoal: 'Viagem para Bahia; Compra de um Carro' },
    { periodo: 'Curto prazo (3–6 meses)', profissional: 'Liderança na prática; Apresentar resultados', academico: 'Aprofundamento; Visão de Arquiteto', pessoal: 'Reorganização de finanças; Organização de rotinas' },
    { periodo: 'Médio prazo (6–12 meses)', profissional: 'Promoção formal; Mentoria', academico: 'Certificação; Consolidação', pessoal: 'Reservas financeiras; Qualidade de vida' },
  ],

  acao5w2h: {
    oQue: 'Arquitetar e padronizar um framework/motor unificado de extração (scraping) para múltiplos tribunais/alvos, eliminando código redundante, aplicando padrões de projeto de Arquitetura e acelerando a entrada de novas fontes.',
    porQue: 'Reduzir o tempo de desenvolvimento/manutenção de novos scrapers, eliminar redundância de código, aumentar a taxa de sucesso das execuções em escala e posicionar-se como Líder Técnico/Arquiteto no time para justificar a promoção.',
    quando: '30 dias: Mapeamento de padrões comuns entre tribunais e proposta do core da nova arquitetura. 60 dias: Migração das primeiras rotinas para a arquitetura unificada. 90 dias: Consolidação das rotinas com esteiras de CI/CD para deploy/teste automatizado.',
    onde: 'Na arquitetura central de serviços do projeto, organizando os módulos de extração no repositório do time e aplicando conteinerização/CI-CD nos testes e deploys.',
    quem: 'Wesley Cardoso',
    como: `1. Mapeamento & Abstração: Identificar partes genéricas (requisições, gestão de sessões, bypasses, parsing base) e abstraí-las em um core reutilizável (design patterns como Factory/Strategy).
2. Modularização por Tribunal: Estruturar regras específicas de cada tribunal/site como módulos configuráveis plugados no motor principal, evitando duplicação de código.
3. Otimização de Execução: Melhorar a gestão de concorrência/paralelismo, uso eficiente de memória e tratamento resiliente de exceções/bloqueios.
4. Integração DevOps: Aplicar os conceitos do curso de CI/CD para automação de testes de regressão dos scrapers a cada alteração.
5. Disseminação do Padrão: Documentar o padrão arquitetural e guiar o time na adoção das boas práticas e metodologias ágeis de desenvolvimento.`,
    quanto: 'Não custa nada',
  },
}

function AboutMe() {
  return (
    <div className="aboutme-layout">
      <div className="aboutme-container">
        <header className="aboutme-header">
          <div className="aboutme-avatar">WC</div>
          <div className="aboutme-title">
            <h1>Wesley Luan Menezes do Carmo Cardoso</h1>
            <p className="aboutme-subtitle">Desenvolvedor Python — Backend, Automação & IA Aplicada</p>
            <div className="aboutme-links">
              <a href="https://linkedin.com/in/wesley-cardosoo" target="_blank" rel="noopener noreferrer">LinkedIn</a>
              <span className="separator">·</span>
              <a href="https://github.com/Wesley-luan" target="_blank" rel="noopener noreferrer">GitHub</a>
              <span className="separator">·</span>
              <a href="mailto:wesleyluan0511@gmail.com">Email</a>
            </div>
          </div>
        </header>

        <section className="aboutme-section">
          <h2>Sobre Mim</h2>
          <div className="aboutme-bio">
            <pre className="bio-text">{DEV_BIO}</pre>
          </div>
        </section>

        <section className="aboutme-section">
          <h2>Experiência Profissional</h2>
          <div className="aboutme-experience">
            {DEV_EXPERIENCE.map((exp, idx) => (
              <div key={idx} className="experience-item">
                <div className="experience-header">
                  <div>
                    <strong>{exp.role}</strong> — {exp.company}
                  </div>
                  <span className="experience-period">{exp.period}</span>
                </div>
                <div className="experience-location">{exp.location}</div>
                <ul className="experience-highlights">
                  {exp.highlights.map((h, hi) => (
                    <li key={hi}>{h}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        <section className="aboutme-section">
          <h2>Sobre o Projeto DocMind IA</h2>
          <div className="project-section markdown-content">
            <ReactMarkdown>{PROJECT_DESCRIPTION}</ReactMarkdown>
          </div>
        </section>

        <section className="aboutme-section">
          <h2>PDI — Plano de Desenvolvimento Individual</h2>
          <div className="pdi-section">
            <div className="pdi-subsection">
              <h3>1. Minha História</h3>
              <div className="pdi-text markdown-content">
                <ReactMarkdown>{PDI_CONTENT.historia}</ReactMarkdown>
              </div>
            </div>

            <div className="pdi-subsection">
              <h3>2. Golden Circle (Simon Sinek)</h3>
              <div className="golden-circle">
                <div className="gc-item">
                  <h4>WHY — Propósito</h4>
                  <div className="markdown-content"><ReactMarkdown>{PDI_CONTENT.goldenCircle.why}</ReactMarkdown></div>
                </div>
                <div className="gc-item">
                  <h4>HOW — Valores</h4>
                  <div className="markdown-content"><ReactMarkdown>{PDI_CONTENT.goldenCircle.how}</ReactMarkdown></div>
                </div>
                <div className="gc-item">
                  <h4>WHAT — Entregas</h4>
                  <div className="markdown-content"><ReactMarkdown>{PDI_CONTENT.goldenCircle.what}</ReactMarkdown></div>
                </div>
              </div>
            </div>

            <div className="pdi-subsection">
              <h3>3. Competências</h3>
              <div className="competencias-grid">
                <div className="competencia-col">
                  <h4>✓ Já tenho</h4>
                  <ul>
                    {PDI_CONTENT.competencias.tenho.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
                <div className="competencia-col">
                  <h4>⟳ Desenvolvendo</h4>
                  <ul>
                    {PDI_CONTENT.competencias.desenvolvendo.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
                <div className="competencia-col">
                  <h4>○ Preciso adquirir</h4>
                  <ul>
                    {PDI_CONTENT.competencias.adquirir.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
              </div>
            </div>

            <div className="pdi-subsection">
              <h3>4. Plano de Carreira</h3>
              <div className="plano-carreira">
                {PDI_CONTENT.planoCarreira.map((p, i) => (
                  <div key={i} className="plano-item">
                    <h4>{p.periodo}</h4>
                    <div className="plano-cols">
                      <div>
                        <strong>Profissional:</strong> {p.profissional}
                      </div>
                      <div>
                        <strong>Acadêmico:</strong> {p.academico}
                      </div>
                      <div>
                        <strong>Pessoal:</strong> {p.pessoal}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="pdi-subsection">
              <h3>5. Ação Prioritária — 5W2H</h3>
              <div className="acao-5w2h">
                <div className="w2h-item"><strong>O QUÊ:</strong> {PDI_CONTENT.acao5w2h.oQue}</div>
                <div className="w2h-item"><strong>POR QUÊ:</strong> {PDI_CONTENT.acao5w2h.porQue}</div>
                <div className="w2h-item"><strong>QUANDO:</strong> {PDI_CONTENT.acao5w2h.quando}</div>
                <div className="w2h-item"><strong>ONDE:</strong> {PDI_CONTENT.acao5w2h.onde}</div>
                <div className="w2h-item"><strong>QUEM:</strong> {PDI_CONTENT.acao5w2h.quem}</div>
                <div className="w2h-item"><strong>COMO:</strong>
                  <div className="markdown-content"><ReactMarkdown>{PDI_CONTENT.acao5w2h.como}</ReactMarkdown></div>
                </div>
                <div className="w2h-item"><strong>QUANTO:</strong> {PDI_CONTENT.acao5w2h.quanto}</div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}

export default AboutMe