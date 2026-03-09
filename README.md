# WhatsApp Chat Analyzer 📊💬

Ferramenta em **Python** para analisar conversas exportadas do WhatsApp
e gerar um **dashboard completo em PDF com gráficos e estatísticas**.

O programa lê arquivos **.txt ou .csv exportados do WhatsApp**, realiza
diversas análises da conversa e gera um relatório visual com gráficos
profissionais.

------------------------------------------------------------------------

# ✨ Funcionalidades

-   📂 Importa conversas exportadas do **WhatsApp (.txt ou .csv)**
-   👥 Estatísticas por participante
-   🕒 Análise de atividade por **hora do dia**
-   📅 Análise por **dia da semana**
-   📈 Evolução de mensagens por **mês**
-   🧠 Detecção das **palavras mais utilizadas** (substantivos e verbos)
-   🖼 Contagem de **mídias enviadas**
-   📏 Identificação da **mensagem mais longa**
-   📊 Geração automática de **gráficos**
-   📄 Exportação de **dashboard profissional em PDF**
-   🖥 Interface simples usando **Tkinter**

------------------------------------------------------------------------

# 📦 Dependências

Instale as bibliotecas necessárias:

``` bash
pip install matplotlib reportlab
```

Bibliotecas usadas:

-   matplotlib
-   reportlab
-   tkinter (já incluído no Python padrão)

------------------------------------------------------------------------

# 📂 Como exportar a conversa do WhatsApp

### No celular

1.  Abra a conversa
2.  Clique nos **três pontos**
3.  Selecione **Mais**
4.  Clique em **Exportar conversa**
5.  Escolha **Sem mídia**
6.  Envie o arquivo `.txt` para o computador

------------------------------------------------------------------------

# 🚀 Como usar

Execute o script:

``` bash
python zap_analyzer.py
```

O programa irá:

1.  Abrir um seletor de arquivo
2.  Você escolhe o **arquivo exportado do WhatsApp**
3.  O script analisa a conversa
4.  Mostra um resumo no terminal
5.  Pergunta se deseja gerar o **dashboard em PDF**
6.  Escolha onde salvar o relatório

Após gerar, o PDF abre automaticamente.

------------------------------------------------------------------------

# 📊 Estrutura da análise

O sistema analisa:

### Estatísticas gerais

-   total de mensagens
-   total de palavras
-   total de mídias
-   número de participantes

### Estatísticas por pessoa

-   mensagens enviadas
-   palavras escritas
-   média de palavras por mensagem
-   mídias enviadas

### Padrões temporais

-   atividade por hora
-   atividade por dia da semana
-   evolução mensal da conversa

### Análise textual

Um filtro morfológico identifica principalmente:

-   **substantivos**
-   **verbos**

Isso evita ruído como:

-   artigos
-   preposições
-   pronomes
-   gírias
-   interjeições

------------------------------------------------------------------------

# 📁 Estrutura do projeto

    whatsapp-chat-analyzer
    │
    ├── zap_analyzer.py
    └── README.md

------------------------------------------------------------------------

# 🧠 Como funciona

O script executa 4 etapas principais:

### 1️⃣ Parsing do arquivo

Detecta padrões de mensagens do WhatsApp como:

    12/03/2024, 10:22 - João: mensagem aqui

ou

    [12/03/2024 10:22] João: mensagem aqui

------------------------------------------------------------------------

### 2️⃣ Estruturação das mensagens

Cada mensagem vira um objeto contendo:

    {
      "datetime": data,
      "author": autor,
      "text": mensagem
    }

------------------------------------------------------------------------

### 3️⃣ Análise estatística

São calculados:

-   contadores por usuário
-   atividade temporal
-   palavras mais frequentes
-   métricas gerais

------------------------------------------------------------------------

### 4️⃣ Geração do dashboard

O PDF é montado usando **ReportLab** e gráficos do **Matplotlib**.

Inclui:

-   gráficos de barras
-   gráficos de pizza
-   gráficos de linha
-   tabelas de estatísticas

------------------------------------------------------------------------

# 🖥 Compatibilidade

Funciona em:

-   Windows
-   Linux
-   MacOS

O script detecta automaticamente o sistema para abrir o PDF.

------------------------------------------------------------------------

# ⚠️ Limitações

-   Conversas muito grandes (100k+ mensagens) podem demorar alguns
    segundos
-   A análise linguística é baseada em **heurística**, não em NLP
    completo
-   Alguns formatos de exportação muito antigos podem não ser
    reconhecidos

------------------------------------------------------------------------

# 💡 Melhorias futuras

-   Wordcloud das mensagens
-   Análise de emojis
-   Detecção de tópicos da conversa
-   Dashboard interativo (HTML)
-   Interface gráfica completa
-   Análise de sentimento

------------------------------------------------------------------------

# 📜 Licença

Uso livre para estudo, análise de dados e projetos pessoais.
