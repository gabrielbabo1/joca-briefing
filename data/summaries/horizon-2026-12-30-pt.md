# Horizon Daily - 2026-12-30

> From 46 items, 11 important content pieces were selected

---

**Technology News**
1. [Falha crítica no agente UI-TARS é explorada](#item-tech-news-1) ⭐️ 8.0/10
2. [Apache Software Foundation divulga invasão e redefine credenciais](#item-tech-news-2) ⭐️ 7.0/10
3. [Falha antiga do glibc pode permitir acesso root em distribuições Linux](#item-tech-news-3) ⭐️ 7.0/10
4. [Falha BunkerBuster no kernel Linux contorna firewalls IPv6](#item-tech-news-4) ⭐️ 7.0/10
5. [PaperCut corrige sete falhas exploradas em ataques](#item-tech-news-5) ⭐️ 7.0/10
6. [SpaceX propõe rede Lunarlink com 605 satélites](#item-tech-news-6) ⭐️ 7.0/10
7. [Google relata cópia de código de dois modelos Gemini](#item-tech-news-7) ⭐️ 7.0/10

**Technology Blog**
1. [Advocacia, docência e futuros desconhecidos](#item-tech-blog-1) ⭐️ 5.0/10

**Financial News**
1. [Cade propõe mudanças na venda dos direitos do Brasileirão a partir de 2030](#item-finance-news-1) ⭐️ 7.0/10
2. [STF autoriza antecipação de R$ 3 bilhões a sete estados](#item-finance-news-2) ⭐️ 7.0/10
3. [Brasil fecha novembro com perda de empregos formais](#item-finance-news-3) ⭐️ 7.0/10

---

## Technology News

<a id="item-tech-news-1"></a>
### [Falha crítica no agente UI-TARS é explorada](https://www.bleepingcomputer.com/news/security/hackers-exploit-critical-rce-flaw-in-bytedance-ai-agent/) ⭐️ 8.0/10

Atacantes estariam explorando a CVE-2026-81735 no UI-TARS, projeto de agente de IA de código aberto da ByteDance. A falha permite executar comandos sem autenticação, segundo o material fornecido.

rss · BleepingComputer · Dec 29, 19:17

**「Versões afetadas」** O registro consultado identifica o pacote mcp-http-server do UI-TARS-desktop como afetado: a versão 1.2.4 e pacotes sem o commit c2ad42e3 mantêm o comportamento vulnerável. Esse commit altera o endereço de vinculação padrão para 127.0.0.1.

<details><summary>References</summary>
<ul>
<li><a href="https://app.opencve.io/cve/CVE-2026-81735">CVE-2026-81735 - Vulnerability Details - OpenCVE</a></li>

</ul>
</details>

**Tags**: `#AI security`, `#remote code execution`, `#open source`, `#vulnerability`, `#active exploitation`

---

<a id="item-tech-news-2"></a>
### [Apache Software Foundation divulga invasão e redefine credenciais](https://www.bleepingcomputer.com/news/security/apache-software-foundation-discloses-breach-resets-credentials/) ⭐️ 7.0/10

A Apache Software Foundation \(ASF\) informou que invasores acessaram sistemas internos e backups durante um incidente ocorrido no início de dezembro. A organização redefiniu credenciais, mas o trecho disponível não detalha quais sistemas ou dados foram afetados.

rss · BleepingComputer · Dec 30, 13:58

**「Contexto」** A ASF mantém projetos de código aberto e depende de sistemas internos para apoiar suas operações. A informação fornecida não esclarece se o acesso aos backups resultou em exposição ou alteração de dados.

**Tags**: `#cybersecurity`, `#open source`, `#Apache Software Foundation`, `#data breach`

---

<a id="item-tech-news-3"></a>
### [Falha antiga do glibc pode permitir acesso root em distribuições Linux](https://www.bleepingcomputer.com/news/linux/26-year-old-linux-glibc-flaw-gives-hackers-root-on-most-distros/) ⭐️ 7.0/10

Segundo a reportagem, uma falha de escalonamento local de privilégios no glibc, com 26 anos, pode permitir que usuários locais sem privilégios obtenham acesso root em instalações padrão das principais distribuições Linux. O trecho disponível não informa versões afetadas, condições técnicas detalhadas nem correções.

rss · BleepingComputer · Dec 30, 12:51

**「Contexto」** O glibc é a biblioteca C GNU, usada por programas Linux para funções comuns do sistema. Uma cobertura publicada em dezembro relaciona a falha ao uso de programas setuid e diz que há correções para Ubuntu e Debian; isso não esclarece, por si só, o estado de correção de outras distribuições.

<details><summary>References</summary>
<ul>
<li><a href="https://thehackernews.com/2026/12/26-year-old-glibc-flaw-could-let-local.html">26-Year-Old glibc Flaw Could Let Local Attackers Escalate ...</a></li>

</ul>
</details>

**Tags**: `#Linux`, `#glibc`, `#security`, `#privilege escalation`

---

<a id="item-tech-news-4"></a>
### [Falha BunkerBuster no kernel Linux contorna firewalls IPv6](https://www.bleepingcomputer.com/news/security/new-bunkerbuster-linux-kernel-flaw-lets-attackers-bypass-firewalls/) ⭐️ 7.0/10

Uma falha de 12 anos no kernel Linux, apelidada de BunkerBuster, pode permitir que atacantes remotos contornem regras de firewall IPv6 do próprio host e alcancem serviços internos ou restritos, como SSH, mesmo quando o acesso externo está explicitamente bloqueado. O material fornecido não identifica versões afetadas nem informa se há uma correção disponível.

rss · BleepingComputer · Dec 30, 08:14

**「Contexto técnico」** Segundo a cobertura externa, a falha é identificada como CVE-2026-157642 e requer uma correção própria, separada daquela aplicada neste mês para um bypass anterior de firewall IPv6. A demonstração chegou à tela de senha do SSH; não foram relatados ataques explorando essa falha.

<details><summary>References</summary>
<ul>
<li><a href="https://thehackernews.com/2026/12/new-bunkerbuster-linux-kernel-flaw-lets.html">New &quot; BunkerBuster &quot; Linux Kernel Flaw Lets Attackers Reach...</a></li>

</ul>
</details>

**Tags**: `#Linux kernel`, `#cybersecurity`, `#IPv6`, `#firewalls`

---

<a id="item-tech-news-5"></a>
### [PaperCut corrige sete falhas exploradas em ataques](https://www.bleepingcomputer.com/news/security/papercut-patches-seven-flaws-exploited-in-zero-day-attacks/) ⭐️ 7.0/10

A PaperCut lançou atualizações de emergência para seus softwares de gerenciamento de impressão NG e MF, corrigindo sete falhas. Algumas delas foram exploradas em ataques contra servidores expostos à internet; o material fornecido não detalha quais versões são afetadas nem informa os números das correções.

rss · BleepingComputer · Dec 29, 20:36

**「Contexto」** O PaperCut NG e o MF são softwares de gerenciamento de impressão. Segundo o relato, parte das falhas já estava sendo explorada em ataques, e não se tratava apenas de vulnerabilidades potenciais.

**「O que fazer」** Administradores que usam o NG ou o MF devem verificar e aplicar as atualizações de emergência da PaperCut, com atenção especial aos servidores acessíveis pela internet.

**Tags**: `#cybersecurity`, `#zero-day`, `#software updates`, `#PaperCut`, `#enterprise IT`

---

<a id="item-tech-news-6"></a>
### [SpaceX propõe rede Lunarlink com 605 satélites](https://www.theregister.com/science/2026/12/30/spacex-unveils-plans-to-sling-satellites-at-the-the-moon/5318627) ⭐️ 7.0/10

A SpaceX apresentou à FCC um pedido para criar a Lunarlink, uma rede proposta de 605 espaçonaves para comunicações no espaço cislunar, na superfície da Lua e entre a Lua e a Terra; a empresa também pediu uma dispensa regulatória. Do total, 288 satélites formariam uma constelação lunar a altitudes entre 300 e 1.800 km, enquanto 48 fariam trajetos cíclicos de nove dias em órbitas elípticas entre a Terra e a Lua. A empresa não informou um cronograma: os satélites teriam massa de 2.500 kg e vida útil de cinco anos, e seriam lançados pelo Starship, que ainda precisa avançar no desenvolvimento.

rss · The Register · Dec 30, 15:26

**「Por que redes de retransmissão são necessárias」** Missões lunares podem perder a comunicação direta com a Terra quando a Lua ou o relevo bloqueiam a linha de visão, tornando úteis satélites de retransmissão. A Intuitive Machines também planeja uma rede lunar, com o primeiro satélite, Altus-1, previsto para lançamento junto à missão IM-3.

**「Situação e limitações」** A proposta ainda depende de autorização da FCC e de etapas de desenvolvimento do Starship; portanto, a Lunarlink não é uma rede aprovada ou disponível, e a SpaceX não apresentou datas para sua implantação. A empresa afirma que trabalhará com a NASA para definir parâmetros compatíveis com outras missões lunares.

**Tags**: `#SpaceX`, `#satellite communications`, `#lunar infrastructure`, `#FCC`, `#space technology`

---

<a id="item-tech-news-7"></a>
### [Google relata cópia de código de dois modelos Gemini](https://www.theregister.com/cyber-crime/2026/12/29/google-cries-thief-as-attacker-steals-code-from-two-ai-models/5318581) ⭐️ 7.0/10

Em um documento enviado ao governo, o Google informou que um invasor não identificado acessou um ambiente de testes na nuvem e copiou código dos modelos proprietários Gemini 4 Hydrogen e Carbon. Segundo a empresa, a invasão ocorreu na véspera e no dia de Natal, explorando uma vulnerabilidade envolvendo credenciais de um funcionário; o Google bloqueou o acesso e afirmou não haver indícios de adulteração dos modelos nem de acesso não autorizado a dados de clientes, usuários ou treinamento. A empresa não esclareceu se o invasor obteve os pesos dos modelos, e a notícia não detalha exatamente qual código foi copiado.

rss · The Register · Dec 29, 23:24

**「Contexto」** Código-fonte e pesos são coisas distintas: os pesos são parâmetros numéricos aprendidos que influenciam as respostas de um modelo e podem ser usados para construir ou aprimorar outros modelos. O Google não informou se eles foram acessados; a reportagem afirma que o FBI foi acionado para investigar.

**Tags**: `#Google`, `#AI security`, `#Gemini`, `#model theft`

---

## Technology Blog

<a id="item-tech-blog-1"></a>
### [Advocacia, docência e futuros desconhecidos](https://www.jota.info/opiniao-e-analise/artigos/quando-comecamos-a-advogar-a-quem-pertence-o-futuro) ⭐️ 5.0/10

rss · JOTA · Dec 30, 08:00

**「背景」** Ao delimitar guerras, regimes ou décadas de profissão, é fácil supor que as pessoas saibam em que época vivem e o que ela significará depois. Egon Bockmann Moreira questiona essa impressão: advogar e ensinar são atividades cujos efeitos atravessam vidas profissionais, enquanto a memória reorganiza o passado a partir das identidades e preocupações do presente.

**「方案」** O autor concretiza a ideia com contratos examinados décadas após sua assinatura: acontecimentos posteriores influenciam quais documentos foram guardados e como se entendem palavras que talvez tenham ganhado sentidos imprevistos. Assim, reconstruir a intenção original exige recuperar incertezas que, para quem interpreta o contrato, já pertencem a um passado reorganizado pelo que veio depois. Algo semelhante ocorre no Direito e nas universidades: sistemas jurídicos aproximam normas produzidas em épocas distintas, e instituições antigas mantêm disciplinas e nomes enquanto mudam seus contextos e suas preocupações. Moreira compara as faculdades em que aprendeu e lecionou — UFPR, Coimbra e FGV Direito Rio — e pergunta quanto do ensino atual seria compreensível a seus primeiros professores e quanto das inquietações deles ainda faria sentido hoje. A advocacia também lida com relações que podem durar além da carreira de quem as constituiu: cláusulas de concessões celebradas agora poderão ser interpretadas por profissionais ainda não nascidos, diante de dúvidas e acontecimentos que hoje nem imaginamos. Ao recordar que começou em 1987, quando conheceu profissionais iniciados na década de 1940, o autor percebe que já fazia parte do futuro deles; agora, suas aulas, textos e contratos podem integrar o passado de outras pessoas.

**「启示」** Para Moreira, aprender a advogar e a lecionar inclui aceitar desde o começo que essas práticas continuarão sem quem as exerceu. O futuro que ajudamos a constituir excede nossa experiência, e seu significado biográfico e histórico dependerá, em parte, de quem vier depois.

**Tags**: `#legal practice`, `#legal education`, `#professional identity`, `#memory`, `#contracts`

---

## Financial News

<a id="item-finance-news-1"></a>
### [Cade propõe mudanças na venda dos direitos do Brasileirão a partir de 2030](https://www.jota.info/tributos-e-empresas/mercado/cade-ve-risco-de-favorecimento-da-cazetv-na-venda-do-brasileirao-e-recomenda-arranjo-unico) ⭐️ 7.0/10

A Superintendência-Geral do Cade recomendou que, a partir de 2030, os direitos de transmissão das Séries A e B sejam vendidos por uma liga única e sem a LiveMode como agente comercial, por possível conflito de interesses ligado à CazéTV. A recomendação não é decisão final: os contratos do ciclo 2025–2029 seriam mantidos, e o Tribunal do Cade ainda vai julgar o caso.

rss · JOTA · Dec 30, 16:41

**「Contexto」** Hoje, os clubes estão divididos entre Libra e Futebol Forte União \(FFU\); segundo a Superintendência-Geral, essa divisão impede aproveitar plenamente os ganhos da venda conjunta dos direitos.

**「Impacto」** Se o Tribunal aprovar as restrições, clubes e compradores terão de negociar os próximos ciclos sob regras que incluem leilões transparentes, diferentes pacotes de direitos e contratos de até cinco anos.

**Tags**: `#CADE`, `#Brazilian football`, `#broadcasting rights`, `#competition policy`, `#media market`

---

<a id="item-finance-news-2"></a>
### [STF autoriza antecipação de R$ 3 bilhões a sete estados](https://www.jota.info/stf/do-supremo/fachin-autoriza-repasse-de-r-3-bi-a-sete-estados-em-antecipacao-de-precatorios-do-fundef) ⭐️ 7.0/10

O presidente do STF, Edson Fachin, autorizou a transferência de R$ 3,023 bilhões a Bahia, Alagoas, Pernambuco, Rio Grande do Norte, Ceará, Maranhão e Pará, antecipando de 2027 para 2026 a última parcela de precatórios ligados ao Fundef. A União obteve os recursos por crédito extraordinário, fora da meta de resultado primário de 2026, e terá descontos de 3,7% a 12,7% nos valores repassados.

rss · JOTA · Dec 30, 12:39

**「Contexto」** Os precatórios são pagamentos determinados pela Justiça; neste caso, decorrem de decisões que reconheceram que a União repassou menos do que devia ao antigo fundo de financiamento do ensino fundamental.

**「Impacto」** Os sete governos estaduais receberão os valores antes do calendário original, em troca dos descontos aplicados pela União.

**Tags**: `#Brazil fiscal policy`, `#Fundef precatórios`, `#state finances`, `#education funding`

---

<a id="item-finance-news-3"></a>
### [Brasil fecha novembro com perda de empregos formais](https://agenciabrasil.ebc.com.br/economia/noticia/2026-12/brasil-perde-12-mil-empregos-em-novembro-saldo-do-ano-e-positivo) ⭐️ 7.0/10

O Brasil perdeu 12.751 empregos com carteira assinada em novembro de 2026, primeiro saldo mensal negativo do ano; de janeiro a novembro, ainda acumulou 1,25 milhão de vagas formais, 34,3% menos que no mesmo período de 2025.

rss · Agência Brasil · Dec 30, 15:08

**「Contexto」** Os dados do Caged acompanham empregos formais; já a pesquisa do IBGE, que também inclui trabalhadores sem carteira assinada e por conta própria, registrou desemprego de 5% no trimestre encerrado em novembro, menor taxa da série iniciada em 2012.

**Tags**: `#Brazil labor market`, `#formal employment`, `#unemployment`, `#Caged`, `#wages`

---

