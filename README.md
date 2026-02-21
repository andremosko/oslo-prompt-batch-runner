# OSLO Batch Prompt Runner — Passo a passo

Este programa lê uma **planilha** com vários textos (ou dados), envia cada linha para um **modelo de linguagem** (como o ChatGPT) com a mesma pergunta que você definir, e devolve outra planilha com as respostas prontas. Você não precisa programar: basta preparar os arquivos e seguir os passos abaixo.

---

## O que você vai precisar antes

1. **Python** instalado no computador (versão 3.10 ou mais nova).  
   Se não tiver: baixe em [python.org](https://www.python.org/downloads/) e, na instalação, marque a opção “Add Python to PATH”.

2. **Uma chave de API da OpenAI** (para usar o modelo).  
   Crie uma conta em [OpenAI](https://platform.openai.com/), entre em [API Keys](https://platform.openai.com/api-keys) e crie uma chave. Guarde essa chave em um lugar seguro — você vai colá-la no programa na primeira vez que rodar.

3. **Uma planilha em CSV** com os dados que você quer processar (por exemplo: uma coluna com textos para resumir ou analisar). A primeira linha deve ser o **cabeçalho** (nomes das colunas).

---

## Passo 1: Colocar os arquivos na pasta do programa

1. Abra a pasta do projeto (onde estão os arquivos `run.py`, `run.bat`, `run.command`, etc.).

2. **Crie ou renomeie sua planilha para `input.csv`** e coloque-a dentro dessa mesma pasta.  
   - Se não souber como fazer um CSV: abra o Excel (ou Google Planilhas), monte sua tabela com a primeira linha sendo o cabeçalho, e salve como **CSV (separado por vírgulas)**. Depois renomeie o arquivo para `input.csv` e coloque na pasta do projeto.  
   - Pode usar o arquivo `input.csv.example` como modelo: copie, renomeie para `input.csv` e edite com seus dados.

3. **Edite o arquivo `prompt.md`** (abra com Bloco de Notas, TextEdit ou qualquer editor de texto).  
   Escreva ali a **pergunta ou instrução** que o modelo deve seguir para **cada linha** da planilha. Por exemplo:  
   *“Resuma o texto abaixo em uma frase e indique se o tom é positivo, neutro ou negativo.”*  
   O programa vai enviar essa instrução junto com os dados de cada linha. Salve o arquivo quando terminar.

---

## Passo 2: Rodar o programa pela primeira vez (configuração)

1. **Abra o terminal (prompt de comando):**
   - **Windows:** procure por “Prompt de Comando” ou “CMD” no menu Iniciar, ou dentro da pasta do projeto segure Shift + botão direito e escolha “Abrir janela do PowerShell aqui”.
   - **Mac:** abra o “Terminal” (busque por “Terminal” no Spotlight).

2. **Vá até a pasta do projeto** no terminal. Exemplo (troque pelo caminho da sua pasta):
   - Windows: `cd C:\Users\SeuNome\pasta\oslo-prompt-batch-runner`
   - Mac: `cd /Users/SeuNome/pasta/oslo-prompt-batch-runner`

3. **Inicie o programa:**
   - Digite: `python run.py` e pressione Enter.  
   - **No Mac**, se preferir, você pode dar dois cliques no arquivo `run.command` em vez de usar o terminal.  
   - **No Windows**, pode dar dois cliques no arquivo `run.bat`.

4. O programa vai perguntar: **“Você já fez as configurações?”**  
   Como é a primeira vez, digite **n** (ou **não**) e pressione Enter.

5. **Responda às perguntas que aparecerem:**
   - **Chave da API:** cole a chave que você criou no site da OpenAI (ela não vai aparecer na tela por segurança). Pressione Enter.
   - **Modelo:** normalmente pode deixar o padrão (só pressione Enter) ou digitar, por exemplo, `gpt-4o-mini`.
   - **Arquivo do prompt:** normalmente é `prompt.md` (só pressione Enter se for esse).
   - **Campos de saída:** são os **nomes das colunas** que o modelo deve preencher na planilha de saída. Digite separados por vírgula, por exemplo: `resumo, sentimento, pontos_principais`. Pressione Enter.

6. Quando terminar, o programa vai dizer que salvou as configurações e que você pode editar o prompt e rodar de novo. **Edite o `prompt.md`** se ainda não tiver feito, e então **execute o programa outra vez** (repita o passo 3).

---

## Passo 3: Rodar o processamento (batch)

1. De novo, abra o terminal na pasta do projeto e rode: **`python run.py`** (ou use `run.command` no Mac / `run.bat` no Windows).

2. Agora, quando perguntar **“Você já fez as configurações?”**, digite **s** (sim) e pressione Enter.

3. O programa vai avisar se encontrar um arquivo `output.csv` de uma execução anterior e perguntar se você quer **retomar de onde parou**.  
   - Se quiser continuar de onde parou: **s**.  
   - Se quiser começar do zero (e sobrescrever o que já existe): **n**.

4. Em seguida pode aparecer: **“Quer fazer uma estimativa de custo e tempo com uma amostra?”**  
   - **s** = o programa processa algumas linhas de teste e mostra uma estimativa de custo e tempo para o arquivo todo.  
   - **n** = pula direto para o processamento.

5. Depois: **“Continuar e processar as X linha(s)?”**  
   Digite **s** para começar. O programa vai mostrar o progresso na tela (por exemplo: “Processando linha 3/10… OK”).

6. **Cada linha é salva no `output.csv` assim que é processada.** Se você interromper (por exemplo fechando o terminal ou apertando Ctrl+C), pode rodar o programa de novo e escolher **retomar de onde parou** para continuar.

7. Quando terminar, o programa mostra onde estão os resultados: **`output.csv`** (planilha com as respostas) e **`summary.md`** (resumo com número de linhas, tokens e custo).

---

## Onde ficam os resultados

- **`output.csv`** — Planilha com todas as colunas do seu `input.csv` mais as colunas que você definiu como “campos de saída” (as respostas do modelo), além de tokens e custo estimado por linha. Fica na **mesma pasta** do projeto.

- **`summary.md`** — Resumo da execução (quantas linhas, tokens usados, custo total, tempo). Também na pasta do projeto. Você pode abrir com qualquer editor de texto ou visualizador de Markdown.

---

## Resumo rápido dos arquivos

| Arquivo        | Para que serve |
|----------------|----------------|
| `input.csv`    | Sua planilha de entrada (uma linha = um item a processar). |
| `prompt.md`    | O texto da pergunta/instrução que o modelo recebe para cada linha. |
| `output.csv`   | Planilha de saída com as respostas (gravada aos poucos; pode retomar depois). |
| `summary.md`   | Resumo da última execução (linhas, tokens, custo). |
| `.env`         | Onde o programa guarda sua chave da API e o modelo (criado na primeira configuração). |
| `config.json`  | Onde o programa guarda o nome do arquivo do prompt e os campos de saída. |

---

## Usar no Google Colab (sem instalar Python no computador)

Se preferir não instalar Python, use o notebook **`OSLO_Batch_Runner_Colab.ipynb`**:

1. Acesse [Google Colab](https://colab.research.google.com).
2. Faça upload do arquivo `OSLO_Batch_Runner_Colab.ipynb` (Arquivo → Fazer upload de notebook).
3. Execute as células **em ordem**: primeiro instalar dependências, depois configurar (API key, modelo, campos de saída), depois o prompt e o upload do `input.csv`, e por fim a célula que roda o processamento.
4. No final, baixe o `output.csv` e o `summary.md` gerados.

A lógica é a mesma: planilha de entrada, prompt, campos de saída, estimativa opcional e retomada se o arquivo de saída já existir.

---

## Requisitos técnicos (para quem instala no computador)

- **Python** 3.10 ou mais novo.
- Dependências: na pasta do projeto, no terminal, rode uma vez:  
  **`pip install -r requirements.txt`**  
  (Ou use `run.command` / `run.bat`, que tentam instalar automaticamente.)

Se algo der errado, confira se o `input.csv` está na pasta, se o `prompt.md` existe e se você respondeu **sim** em “Já fez as configurações?” depois de ter configurado na primeira vez.
