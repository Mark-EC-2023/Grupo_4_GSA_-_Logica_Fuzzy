# Grupo_4_GSA_-_Logica_Fuzzy
Repositório do projeto de Análise de Sensibilidade Global (GSA), amostragem
por Hipercubo Latino (LHS), controle fuzzy e integração com InfluxDB e MQTT.

Relatório Instrumentalização grupo 4

Nome equipe: Juan, Monalisa, Gabriel Braga, Marcos

## Estado atual do projeto

- O script GSA gera 200 cenários, calcula índices SRC/PCC e avalia uma saída
  térmica aproximada a partir de dados climáticos reais e da simulação-base do
  EnergyPlus.
- O controlador de produção usa a temperatura para calcular um centroide de
  atuação entre 0% e 100%.
- A API FastAPI, o InfluxDB e o broker MQTT estão integrados.
- A umidade é coletada e registrada no fluxo de depuração, mas ainda não
  participa das regras fuzzy.
- O reforço automático da tarde é opcional e configurável.
- A validação física com atuador e ensaio em ambiente real permanece pendente.

## Arquitetura implementada

```text
sensores WSN -> InfluxDB -> API FastAPI -> controlador fuzzy -> InfluxDB/MQTT
                                      |
                                      -> histórico e depuração
```

## Planejamento

O objetivo do trabalho é transformar dados de temperatura e umidade em uma
decisão de controle adequada para um microcontrolador. A proposta planeja:

1. Uma base de dados gerada por simulações do virtual do Grupo 2
2. amostragem por Hipercubo Latino para cobrir o espaço de entradas com poucas
   simulações
3. funções de pertinência para representar conceitos linguísticos, como
   temperatura fria, morna ou quente para melhor "aproximação"
4. inferência fuzzy para calcular o nível de atuação do sistema de
   climatização e defuzzificação por centroide para obter um sinal numérico entre 0% e 100%.

O processo é planejado para a situação de como o microcontrolador deva se comportar com a entrada bruta de dados e como deverá agir sabendo que requitos indefinidos e subjetivos como  o que se considera "confontável". Onde com esse dado de entrada passando por uma fuzzificação para deixar-lo com níveis de intenciadade de uma característica e com uso das regras fuzzy, encontrar o valor satisfatório dentro das regras, onde poderá ser representado para o microcontrolador como um valor de intensidade linear. 

Sensor -> filtragem -> fuzzificação -> regras fuzzy -> agregação -> centroide -> MQTT

## Desenvolvimento

A análise GSA atual é implementada em
[`Projeto/Data/data.py`](Projeto/Data/data.py). Ela utiliza dados EPW reais,
a simulação-base do EnergyPlus e `scipy.stats.qmc.LatinHypercube` com seis
variáveis de entrada e semente 42:

- temperatura externa;
- radiação global;
- velocidade do vento;
- umidade relativa;
- infiltração;
- carga interna.

O modelo gera 200 cenários e calcula os índices SRC/PCC em relação à
temperatura interna estimada. Os arquivos de entrada externos podem estar
concentrados em `Documentação/grupo2_instrumentacao/`; o script gera o CSV de
resultados em `Documentação/dados_simulacao/simulacoes_lhs_200.csv` quando os
dados necessários estão disponíveis.

### 3.1 Geração do Hipercubo Latino

O LHS divide o intervalo de cada variável em estratos e seleciona uma amostra
de cada estrato, combinando as dimensões de forma aleatória. Diferentemente de
sortear todos os pontos livremente, essa estratégia reduz a concentração de
amostras em uma mesma região e permite explorar o espaço de entrada com 200
simulações.

A implementação atual substitui os pares simplificados de temperatura e
umidade por uma matriz de seis parâmetros. Materiais anteriores de notebook
devem ser tratados como registros históricos de prototipação e não como a
fonte única da implementação vigente.

### 3.2 Fuzzificação

Para a temperatura, foram definidos os conjuntos:

- **Fria:** triangular `[15, 15, 25]`;
- **Morna:** triangular `[20, 26, 32]`;
- **Quente:** trapezoidal `[25, 45, 45, 45]`, saturando em 45 °C.

Os conjuntos de umidade abaixo são referência para uma etapa futura e não
participam do controlador atual:

- **Seca:** triangular `[0, 0, 40]`;
- **Ideal:** triangular `[30, 50, 70]`;
- **Úmida:** trapezoidal `[60, 80, 100, 100]`.

Cada leitura numérica é convertida em graus de pertinência entre 0 e 1. O
centroide é calibrado para retornar 0% até 15 °C e 100% a partir de 45 °C,
com resposta não decrescente entre esses limites.

### 3.3 Inferência e defuzzificação

O controlador atual usa temperatura e composição de Zadeh:

- operador **E**: mínimo entre os graus de pertinência;
- agregação das regras: máximo;
- saída: nível de atuação do ar-condicionado de 0% a 100%;
- defuzzificação: centroide.

Uma base inicial de regras é:

| Regra | Condição | Saída |
|---|---|---|
| 1 | Temperatura fria | atuação fraca |
| 2 | Temperatura morna | atuação média |
| 3 | Temperatura quente | atuação forte |

As regras não usam umidade. A escala do centroide é calibrada para que
temperaturas até 15 °C resultem em 0% e temperaturas a partir de 45 °C em
100%.

O centroide é calculado por:

```text
saida = soma(nivel * pertinencia_agregada(nivel))
        / soma(pertinencia_agregada(nivel))
```

![Formúla do centro de gravidade da aréa](/Documentação/imagens/centroid.png)

Se nenhuma regra for ativada, o algoritmo deve tratar o denominador nulo e
usar uma saída segura previamente definida, em vez de executar uma divisão por
zero.

### 3.4 Algoritmo previsto para o microcontrolador

```text
inicializar_sensor()
inicializar_saida_pwm()

repetir a cada periodo:
    temperatura = ler_sensor()

    se leitura_invalida(temperatura):
        aplicar_saida_segura()
        continuar

    t_frio, t_morno, t_quente = fuzzificar_temperatura(temperatura)
    r1 = t_frio
    r2 = t_morno
    r3 = t_quente

    saida = centroide(r1, r2, r3)
    saida = limitar(saida, 0, 100)
    escrever_pwm(saida)
```

Para reduzir oscilações do atuador, recomenda-se acrescentar histerese ou
limitar a variação máxima da saída entre dois ciclos. A frequência de leitura,
o período de acionamento e os limites de segurança serão definidos conforme o
sensor e o atuador escolhidos.

### 3.5 Demosntração grafica de Temperatura separada de umidade

![Imagen da entrada de um dos valores da tabela HLS tornando uma variavel nebulosa](/Documentação/imagens/Only_temp_example.png)
![Imagen da saida de um valor nebuloso para um valor proporcial linear, ideal para respostas diretas ao microcontrolador](/Documentação/imagens/Only_temp_defuzzy_example.png)

## 4. Problemas encontrados

1. **Bases de cálculo distintas:** a análise offline GSA usa uma fórmula térmica
   própria em `Projeto/Data/data.py`, enquanto o controlador de produção usa
   funções fuzzy específicas em `Projeto/src/fuzzy_system/fuzzy.py`. A equivalência
   entre os dois modelos ainda precisa ser documentada e validada.

2. **Arquivos GSA externos:** o cálculo depende dos arquivos EPW e do CSV
   `epluszsz.csv`, que não estão disponíveis em todas as cópias do repositório.
   O número de cenários e o ranking SRC/PCC só podem ser reproduzidos quando
   essas fontes existem no diretório esperado.

3. **Umidade fora da inferência:** a implementação coleta umidade e imprime a
   média para depuração, mas não usa esse valor nas pertinências ou regras.
   Combinar temperatura e umidade requer uma nova matriz de regras e validação.

4. **Validação física pendente:** ainda não há ensaio comprovando o conforto,
   consumo ou atuação física em sala real. O comando deve continuar em fase de
   testes até que sensor, atuador e limites de segurança sejam validados.

## 5. O que estamos trabalhando no momento, de ordem prioritária.

1. Completar a tabela de regras fuzzy e revisar os limiares com o grupo 3 e com
   os dados de conforto, de forma mais confortável ao envio do json.

2. Criar testes automatizados para pontos frios, confortáveis, quentes,
   secos, ideais, úmidos e para entradas fora da faixa.

3. Testar primeiro com valores simulados e depois com o sensor real, registrando
   temperatura, umidade, a influencia da sala com onúmero de pessoas presentes, saída fuzzy e estado do atuador.

4. Ajustar os parâmetros após os ensaios e documentar os resultados finais,
   incluindo limitações e possíveis trabalhos futuros.

## Conclusão

O projeto já possui uma análise GSA/LHS, um controlador fuzzy funcional em
Python, uma API com processamento periódico e integração com InfluxDB e MQTT.
A próxima etapa é validar o desempenho físico do atuador, revisar a participação
da umidade e manter coerência entre o modelo usado executando em nuvem e o controlador de
produção.

## Observação sobre colaboração e desenvolvimento

Durante a evolução e integração das versões do projeto, o GitHub Copilot atuou
como assistente de IA no desenvolvimento e foi responsável por auxiliar na
resolução de conflitos de merge. Sua contribuição incluiu preservar alterações
compatíveis de branches diferentes, corrigir integrações incoerentes e manter
a documentação alinhada com o código implementado.

## Execução do controlador

O cálculo fuzzy reutilizável está em
[`Projeto/src/fuzzy_system/fuzzy.py`](Projeto/src/fuzzy_system/fuzzy.py), e a
orquestração do processamento está em
[`Projeto/src/fuzzy_system/controller.py`](Projeto/src/fuzzy_system/controller.py).
A API e seu processamento periódico estão em
[`Projeto/src/api/app.py`](Projeto/src/api/app.py), com os adaptadores de
InfluxDB e MQTT em `Projeto/src/comunicacao/`. A API inicia um ciclo automático
a cada 120 segundos e consulta os últimos 300 segundos da medição `sensores`,
campo `temp`, no bucket de origem `wsn`. A consulta filtra os nós `node` 1 a 6
e a tag `topic=wsn/central/sensores`.

Para cada nó, a implementação usa a última temperatura válida encontrada
na janela. Leituras com mais de cinco minutos são ignoradas; o ciclo não
calcula, grava nem publica nada se não houver pelo menos uma leitura recente.
Quando alguns nós não têm dados recentes, o cálculo usa a média dos nós
disponíveis e registra quais nós faltaram.

O resultado é gravado na medição `fuzzy_result` do bucket configurado por
`INFLUX_OUTPUT_BUCKET`, cujo padrão é `teste`. Quando o bucket de origem e o de
saída são diferentes, o campo `centroid_percent` também é escrito no bucket
`INFLUX_SOURCE_BUCKET`, cujo padrão é `wsn`.
Para depuração, a consulta imprime no terminal as tags, timestamp e temperatura
de cada registro retornado, além dos valores aceitos para os nós 1 a 6. Também
consulta o campo `umid` e imprime a média de umidade recente dos nós disponíveis;
esse valor é apenas para depuração e não altera o fuzzy nem é gravado no bucket.
Para executar a API a partir da raiz do repositório:

```bash
source .venv/bin/activate
python -m uvicorn api.app:app --app-dir Projeto/src --reload
```

O módulo `teste_API` continua disponível como ponto de entrada legado.

O token do InfluxDB é lido de `Projeto/Data/token.txt` por padrão. A variável
de ambiente `INFLUX_TOKEN`, quando definida, tem prioridade sobre esse arquivo.
O token precisa de leitura em `wsn` e escrita em `wsn` e `teste`. O arquivo de
token é ignorado pelo Git; não o adicione ao controle de versão.

O valor `centroid_percent` representa 0% como nenhuma necessidade de
resfriamento e 100% como resfriamento máximo. Após gravar o resultado, o fluxo
WSN publica o centroide no MQTT.

### Geração e envio das simulações LHS

Para gerar os cenários e, se `INFLUX_TOKEN` estiver configurado, enviá-los a
partir da raiz do repositório:

```bash
source .venv/bin/activate
python "Projeto/Data/data.py"
```

Os arquivos de entrada são mantidos em `Documentação/grupo2_instrumentacao`.
O CSV gerado é salvo em `Documentação/dados_simulacao/simulacoes_lhs_200.csv`.
O envio deste script usa sempre o bucket `teste`; `INFLUX_BUCKET` não altera
esse destino. A URL e a organização continuam configuráveis por `INFLUX_URL` e
`INFLUX_ORG`. Sem `INFLUX_TOKEN`, os cálculos são executados, mas a gravação é
ignorada. A tabela completa das 200 simulações, incluindo parâmetros LHS e
resultados, é exibida no terminal e salva em
`Documentação/dados_simulacao/simulacoes_lhs_200.csv`.

### MQTT

O nível fuzzy é publicado no tópico `/server/level`, em JSON com timestamp Unix
em milissegundos e intensidade de 0 a 100:

```json
{"ts_ms": 1731590400123, "level": 40.33}
```

O grupo 3 deve consumir `ts_ms` para validar a idade da amostra; não deve usar
o horário de escrita no InfluxDB. O timestamp enviado corresponde à leitura
mais antiga entre os nós válidos usados no cálculo. A resposta da API também
retorna `timestamp_dados_ms` e `nos_validos`, permitindo verificar a idade e
a quantidade de amostras consideradas.

O endereço do broker é definido por `MQTT_HOST`, por padrão no ambiente atual
do projeto. Porta, usuário e tópico podem ser substituídos por `MQTT_PORT`,
`MQTT_USER` e `MQTT_COMMAND_TOPIC`. Configure a senha pela variável `MQTT_PASS`
no ambiente de execução; não grave a senha no código nem em arquivos
versionados. A publicação usa QoS 1, sem retenção.

Se a publicação falhar, o endpoint de processamento recente responde com erro
HTTP 502, sem indicar que o comando foi entregue; a medição já gravada no
InfluxDB permanece. O ciclo periódico registra a falha e tenta novamente no
ciclo seguinte.

As regras fuzzy usam somente temperatura. A umidade é consultada para
depuração, mas ainda não participa delas. No processamento automático.
Como também não foi aprofundado as regras sobre a presença de pessoas dentro do compartimento de forma precisa,
 foi feito de contra-media a analise e aplicação dos horários de maior concentração de indivíuos, sendo esses horários entre
13h e 17h59 no horário de Quixeramobim (UTC−3). O sistema pode incrementar pontos de forma linear percentuais ao centroide calculado, com limite de 100%. O ajuste usa o horário do ciclo atual, não o timestamp da leitura, e não altera o endpoint manual
`/fuzzy/calcular`. Configure outro valor não negativo pela variável `AFTERNOON_COOLING_BOOST_PERCENT_POINTS` no `.env`; o padrão é `10`. Use `0`
para desativar o reforço.

### Executar a API com Docker

O container executa somente a API; o InfluxDB e o broker MQTT devem estar
acessíveis pela rede a partir do host Docker. Na raiz do repositório, crie o
arquivo `.env` com as URLs, o token e as credenciais necessárias.

Construa e inicie a API em segundo plano:

```bash
docker compose up --build -d
```

Para consultar o estado do container e os logs:

```bash
docker compose ps
docker compose logs -f fuzzy-api
```

O serviço inicia um único worker Uvicorn para evitar duplicar a tarefa
periódica de cálculo/publicação. Para pará-lo, use `docker compose down`.
Após alterar o código ou o Dockerfile, execute novamente
`docker compose up --build -d`.
