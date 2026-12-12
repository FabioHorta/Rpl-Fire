# rpl-fire: RPL numa rede de deteção de incêndios florestais

Trabalho Prático 2 de Arquitetura Avançada de Redes (UBI, 2026/27).

[![Vídeo da demonstração: Cooja, mapa da Covilhã e Wireshark em simultâneo](animacao/demonstracao.png)](animacao/demonstracao.mp4)

**▶ [Ver o vídeo da demonstração](animacao/demonstracao.mp4)** (60 s): o Cooja,
o mapa da Covilhã e o que passa no rádio, ao mesmo tempo.

Uma rede de sensores numa floresta deteta incêndios e envia alarmes para a
raiz do DODAG (o *border router*), usando o RPL (RFC 6550) sobre 6LoWPAN e
IEEE 802.15.4. A componente prática é feita em simulação, com o Contiki-NG e
o simulador Cooja: uma frente de fogo atravessa a floresta, os sensores
detetam o fogo, enviam alarmes e acabam por arder. O RPL tem de reparar a
árvore de encaminhamento à medida que os nós morrem.

Pergunta principal: **em modo non-storing, os alarmes (que sobem até à raiz)
recuperam mais depressa do que os ACK (que descem), porque a descida depende
de um DAO novo chegar à raiz?**

**Resposta curta: sim.** No cenário E (o fogo é detetado logo a seguir a uma
mudança de pai), em non-storing o alarme chega à raiz 3,7 s depois da deteção e
o ACK só chega ao sensor aos 7,7 s, cerca de 4 s mais tarde. Em storing, o ACK
chega 0,04 s depois do alarme, mas o próprio alarme demorou mais (9,3 s), com
muita variação entre sementes (médias de 5 sementes).

---

## Resultados

Frente de fogo numa encosta com 20 sensores, 5 sementes por configuração
(tabelas em [`results/resumo`](results/resumo), gráficos em
[`results/figuras`](results/figuras)):

| Configuração | Alarmes entregues antes de o sensor arder | Alarme → raiz (mediana) | ACK no sensor (mediana) | Novo pai depois de o pai arder (mediana) |
|---|---|---|---|---|
| Non-storing, MRHOF | 90 % | 99 ms | 193 ms | 13 s |
| Non-storing, OF0 | 90 % | 107 ms | 211 ms | 12 s |
| Storing, MRHOF | 90 % | 101 ms | 214 ms | 8 s |
| Storing, OF0 de passo fixo | 90 % | 91 ms | 185 ms | 14 s |

![Latência do alarme e do ACK](results/figuras/2_latencia.png)

![Tempo até ter pai novo](results/figuras/5_reconvergencia.png)

Outros resultados:

- Um sensor isolado que volta ao alcance só se religa 222 s depois, com a saída
  da DAG por omissão (5 min); com a saída aos 60 s, religa-se em 30 s.
- Na demonstração da Covilhã (uma corrida): o alarme chega à raiz 17 s depois de
  o fogo chegar ao sensor, a rede leva em média 93 ms a transportá-lo, há 32 de
  47 alarmes entregues antes de o nó arder e nenhum falso alarme com nevoeiro.
  Com a frente a 0,3 m/s (hipótese), sobram cerca de 27 min até à primeira casa.

---

## Conteúdo

```
rpl-fire/
├── root-node.c          raiz do DODAG: recebe leituras e alarmes, responde com ACK
├── sensor-node.c        sensor: temperatura, fumo e humidade simulados, alarme com retransmissão
├── rpl-fire.h           portos UDP e formato das mensagens sensor ↔ raiz
├── project-conf.h       configuração do RPL (função objetivo, modo de operação)
├── Makefile             variantes de compilação (OF, MOP, SAIR)
├── sim/
│   ├── gen_csc.py       gera as simulações do Cooja (.csc)
│   ├── experiencias.py  corre todas as experiências, com várias sementes
│   ├── contentor.py     como correr um comando no contentor Docker
│   ├── scripts/         scripts do Cooja (frente de fogo, cenários, validações);
│   │                    comum.js é a parte partilhada
│   ├── topologias/      posições dos nós; covilha.py e terreno.py geram a
│   │                    topologia da Covilhã (relevo real e OpenStreetMap);
│   │                    rede.py calcula os saltos até à raiz
│   ├── demo.csc         simulação da demonstração
│   └── *.csc            validações e cenários (ver "Simulações")
├── analise/
│   ├── analisar.py      lê os logs e gera os gráficos e as tabelas
│   └── logs.py          leitor dos logs (usado pela análise e pela animação)
├── animacao/
│   ├── animar.py        vídeo da demonstração, a partir do log de uma corrida
│   ├── gravar_cooja.py      grava a janela da rede do Cooja
│   ├── gravar_wireshark.py  captura os pacotes, fotografa o Wireshark e traduz-os
│   ├── Dockerfile           imagem para as duas gravações
│   └── demonstracao.mp4     o vídeo (e demonstracao.png, a capa)
└── results/
    ├── raw/             logs das corridas (não versionados; gerados por experiencias.py)
    ├── figuras/         gráficos para o póster (PNG e PDF)
    └── resumo/          tabelas com os números (CSV)
```

---

## Requisitos

| O quê | Versão usada | Para quê |
|---|---|---|
| Contiki-NG | commit `718f8dfe7` (branch `develop`), com submódulos | sistema operativo e pilha de rede |
| Docker | qualquer recente | imagem `contiker/contiki-ng` (compilador e Cooja) |
| git | 2.53 | este repositório usa SHA-256; é preciso um git recente para o clonar |
| Python 3 + pandas + matplotlib | pandas 2.3, matplotlib 3.10 | análise e gráficos |
| ffmpeg | qualquer recente | só para refazer o vídeo |
| Wireshark | qualquer recente | ver os pacotes capturados no Cooja |

No Ubuntu: `sudo apt install python3-pandas python3-matplotlib wireshark`.

---

## Instalação

```bash
git clone --recursive https://github.com/contiki-ng/contiki-ng.git
cd contiki-ng
git checkout 718f8dfe7
git submodule update --init --recursive

git clone https://github.com/FabioHorta/Rpl-Fire.git examples/rpl-fire
echo "examples/rpl-fire/" >> .git/info/exclude    # o git do Contiki-NG ignora o projeto

docker pull contiker/contiki-ng
```

O projeto tem de ficar em `examples/rpl-fire`, porque o `Makefile` procura o
Contiki-NG em `../..`.

---

## Compilar

Dentro do contentor (`contiker`, ou o `docker run` abaixo), em
`examples/rpl-fire`:

```bash
make TARGET=cooja                         # por omissão: RPL Lite, non-storing, MRHOF
make TARGET=cooja OF=of0                  # função objetivo OF0
make TARGET=cooja MOP=storing             # RPL Classic, modo storing
make TARGET=cooja MOP=storing OF=of0fixo  # OF0 com passo fixo (só conta saltos)
make TARGET=cooja SAIR=60                 # o nó sai da DAG 60 s depois de perder o pai
```

Sem a alcunha `contiker` (por exemplo num script), a partir da raiz do
Contiki-NG:

```bash
docker run --rm --mount type=bind,source="$PWD",destination=/home/user/contiki-ng \
  -e LOCAL_UID=$(id -u) -e LOCAL_GID=$(id -g) contiker/contiki-ng \
  bash -c "cd /home/user/contiki-ng/examples/rpl-fire && make TARGET=cooja"
```

Ao mudar de variante, fazer `make TARGET=cooja clean` antes: o `make` não
recompila quando só mudam as opções. As simulações geradas pelo `gen_csc.py`
já fazem o `clean` sozinhas.

---

## Como funciona

### Sensores

Cada sensor tem três sensores simulados e mede-os a cada segundo:

| Sensor | Normal | Com fogo | Com nevoeiro |
|---|---|---|---|
| Temperatura | 18 °C | +2 °C/s, até +60 °C | −2 °C |
| Fumo (ótico) | ~2 % | +5 %/s, até 80 % | ~40 % |
| Humidade | ~60 % | −1 %/s, até 15 % | ~97 % |

O sensor ótico de fumo também dispara com nevoeiro (as gotículas dispersam a
luz como o fumo). Por isso o alarme usa **fusão de sensores**:

> alarme = fumo ≥ 20 % **e** (temperatura ≥ 50 °C **ou** humidade ≤ 35 %)

O fogo e o nevoeiro chegam a um sensor pela porta série: o script do Cooja
escreve `fire` ou `fog`.

### Mensagens UDP (texto, para se lerem no Wireshark)

| Mensagem | Formato | Sentido |
|---|---|---|
| Leitura periódica (30 s) | `D <id> <seq> <temp_dC> <fumo_%> <hum_%>` | sensor → raiz |
| Alarme | `A <id> <seq> <temp_dC> <fumo_%> <hum_%>` | sensor → raiz |
| ACK do alarme | `K <seq>` | raiz → sensor |

`temp_dC` é a temperatura em décimas de grau (inteiro). O alarme é
retransmitido até chegar o ACK: 2 s, 4 s, 8 s e depois 16 s entre tentativas.
A raiz responde a todas as cópias (o ACK anterior pode ter-se perdido).

### Eventos no log

Os eventos a analisar são impressos numa linha começada por `EV `:

| Evento | Quem | Significado |
|---|---|---|
| `EV TXD <seq> <temp> <fumo> <hum>` | sensor | enviou uma leitura |
| `EV RXD <id> <seq> <saltos> <temp> <fumo> <hum>` | raiz | recebeu uma leitura |
| `EV FIRE` / `EV FOG` | sensor | o fogo / o nevoeiro chegou |
| `EV SMOKE <temp> <fumo> <hum>` | sensor | o sensor de fumo passou o limiar (um detetor só de fumo daria alarme aqui) |
| `EV DETECT <temp> <fumo> <hum>` | sensor | a fusão confirmou fogo |
| `EV TXA <seq> <tentativa>` | sensor | enviou o alarme |
| `EV NOROUTE <seq>` | sensor | queria enviar o alarme mas não tem rota |
| `EV RXA <id> <seq> <saltos> <temp> <fumo> <hum>` | raiz | recebeu o alarme |
| `EV TXK <id> <seq>` | raiz | enviou o ACK |
| `EV ACK <seq> <tentativas>` | sensor | recebeu o ACK |
| `EV PARENT <id>` | sensor | mudou de pai no RPL (0 = nenhum) |
| `EV REACH <0\|1>` | sensor | perdeu / ganhou rota até à raiz |
| `EV REPAIR` | raiz | reparação global pedida |
| `EV BAD` | raiz | mensagem que não se conseguiu ler |

Os saltos são medidos na raiz pelo *hop limit*: `64 − hop_limit + 1`.

### No ecrã do Cooja

Os nós imprimem linhas `#A` e `#L` que o Cooja usa para desenhar:

| Cor | Estado |
|---|---|
| azul | raiz |
| amarelo | sem rota para a raiz |
| verde | normal |
| cinzento | nevoeiro (fumo sem fogo, sem alarme) |
| laranja | alarme enviado, à espera do ACK |
| vermelho | alarme confirmado pela raiz |

Cada sensor desenha uma seta para o seu pai no RPL e mostra a temperatura por
baixo (e o fumo e a humidade, quando tem fogo ou nevoeiro). Um sensor que
arde desaparece.

---

## Simulações

### Abrir o Cooja com interface gráfica

```bash
xhost +SI:localuser:$(whoami)     # deixa o contentor abrir janelas (uma vez por sessão)
contiker cooja --args=--contiki=/home/user/contiki-ng
```

O caminho `--contiki` tem de ser dado: por omissão o Cooja procura o
Contiki-NG em `../../` a partir da pasta onde é lançado.

No Cooja: File → Open simulation → `/home/user/contiki-ng/examples/rpl-fire/sim/<ficheiro>.csc`,
escolher a velocidade (20X é bom para ver) e Start.

### Simulações incluídas

| Ficheiro | O que mostra |
|---|---|
| `demo.csc` | **demonstração**: 20 sensores numa encosta (a raiz no cimo), nevoeiro em 2 sensores aos 150 s, frente de fogo a partir dos 180 s |
| `fogo-serra.csc` | a mesma frente de fogo, sem nevoeiro |
| `demo-covilha.csc` | Covilhã: relevo real e ligações DGRM, 25 sensores e pontes até à raiz na orla da cidade |
| `demo-covilha-redundante.csc` | a mesma, com um corredor de pontes por grupo de sensores |
| `valfusao.csc` | fusão de sensores: nevoeiro sem alarme, fogo com alarme |
| `val3.csc`, `val4a.csc`, `val4b.csc`, `val4c.csc`, `val5a.csc` | validações de cada passo do desenvolvimento |
| `cenario-A.csc` | A: o pai de um sensor morre |
| `cenario-B.csc` | B: a ligação ao pai parte-se, mas o pai continua vivo |
| `cenario-C-*.csc` | C: escolha do pai com perdas (MRHOF, OF0, OF0 de passo fixo) |
| `cenario-D.csc` | D: um sensor fica isolado, deteta fogo e volta ao alcance |
| `cenario-E.csc`, `cenario-E-storing.csc` | E: o ACK logo a seguir a uma mudança de pai, non-storing e storing |

Cada simulação tem um script (janela "Simulation script editor") que conduz
o cenário e, no fim, escreve um resumo e `TEST OK` ou `TEST FAILED`.

As simulações estão descritas numa tabela em `sim/experiencias.py`
(`SIMULACOES`); `python3 sim/experiencias.py --gerar` volta a criá-las todas
(menos `val3`, `val4a` e `val4b`). Cada `.csc` leva uma cópia do script: depois
de mudar um `.js`, `--verificar` diz quais ficaram desatualizados.

### Gerar novas simulações

```bash
cd sim
python3 gen_csc.py --help
python3 gen_csc.py --layout serra --rows 4 --cols 5 --spacing 45 --range 60 \
    --rx-ratio 0.8 --seed 3 --make-args "MOP=storing" \
    --script scripts/fogo.js --param FOGO=1 --param REPAIR_S=0 \
    --param VELOCIDADE=0.5 --param ARDE_S=60 --param INICIO_S=180 \
    --param NEVOEIRO= --param NEVOEIRO_S=0 \
    --title "frente de fogo, storing, semente 3" --out minha.csc
```

Disposições: `grelha` (regular), `serra` (irregular, com altitude: o rádio do
Cooja mede a distância a 3D) e `ficheiro` (posições em `sim/topologias/`).
O gerador confirma que todos os sensores têm caminho até à raiz.

---

## Experiências

Com o Cooja com interface gráfica **fechado** (os dois partilham a cache do
Gradle), a partir de `examples/rpl-fire`:

```bash
python3 sim/experiencias.py --listar        # 17 experiências
python3 sim/experiencias.py                 # todas, sementes 1 a 5 (cerca de 45 min)
python3 sim/experiencias.py --so cenE       # só algumas
python3 analise/analisar.py                 # gráficos em results/figuras, tabelas em results/resumo
```

As corridas são sequenciais e o script pode ser interrompido e retomado (salta
as que já têm resultado).

| Experiência | Configuração |
|---|---|
| `ref-ns-mrhof` | referência sem fogo |
| `fogo-ns-mrhof`, `fogo-ns-of0` | frente de fogo, non-storing (RPL Lite), MRHOF / OF0 |
| `fogo-st-mrhof`, `fogo-st-of0fixo` | frente de fogo, storing (RPL Classic), MRHOF / OF0 de passo fixo |
| `fogo-ns-sair60` | frente de fogo, o nó sai da DAG 60 s depois de perder o pai |
| `repair-ns-mrhof` | reparação global pedida pela raiz aos 300 s |
| `cenA`, `cenB`, `cenD`, `cenD-sair60`, `cenE-ns`, `cenE-st` | cenários de reparação |
| `cenC-*` | escolha do pai com perdas |

As experiências da frente de fogo usam 20 sensores numa encosta, 1 a 6 saltos
até à raiz, alcance de 60 m e `success_ratio_rx = 0.8`; o fogo avança a
0,5 m/s e cada sensor arde 60 s depois de o fogo lhe chegar.

Métricas: alarmes entregues e ACK recebidos antes de o sensor arder; latência
deteção → raiz e deteção → ACK; latência por número de saltos; tempo de
reconvergência dos sensores que perdem o pai; mensagens de controlo RPL (DIO,
DAO, DIS) ao longo do tempo; tamanho da tabela de rotas da raiz.

---

## Refazer o vídeo

O [vídeo](animacao/demonstracao.mp4) mostra o cenário da Covilhã. A partir de
`examples/rpl-fire` (precisa de `ffmpeg`):

```bash
docker build -t rpl-video animacao          # só da primeira vez

# 1. correr a simulação, para ter o COOJA.testlog
d=results/raw/demo-covilha-redundante/r2
mkdir -p $d && cp sim/demo-covilha-redundante.csc $d/sim.csc
e=/home/user/contiki-ng/examples/rpl-fire
docker run --rm --mount type=bind,source="$(cd ../.. && pwd)",destination=/home/user/contiki-ng \
  -e LOCAL_UID=$(id -u) -e LOCAL_GID=$(id -g) contiker/contiki-ng bash -c \
  "cd $e && cooja --args='--no-gui --contiki=/home/user/contiki-ng --logdir=$e/$d $e/$d/sim.csc'"

# 2. gravar o Cooja e o Wireshark (um de cada vez)
python3 animacao/gravar_cooja.py demo-covilha-redundante
python3 animacao/gravar_wireshark.py $d

# 3. juntar tudo
python3 animacao/animar.py $d --mapa sim/topologias/covilha-redundante \
    --gravacao animacao/saida/gravacao --wireshark animacao/saida/wireshark \
    --video animacao/saida/video-final.mp4

# 4. versão pequena, a que está no repositório
ffmpeg -y -i animacao/saida/video-final.mp4 -c:v libx264 -preset slow -crf 27 \
    -pix_fmt yuv420p -movflags +faststart animacao/demonstracao.mp4
```

---

## Wireshark

O Cooja só grava pacotes com a interface gráfica (sem interface, os plugins
gráficos são ignorados). Para capturar:

1. Abrir a simulação no Cooja (por exemplo `cenario-E.csc`, depois
   `cenario-E-storing.csc`, e `demo.csc`).
2. Tools → Radio messages → Analyzer → **6LoWPAN Analyzer with PCAP**, antes de
   carregar em Start.
3. Correr a simulação. O ficheiro `radiolog-<número>.pcap` aparece na pasta de
   onde o Cooja foi lançado.

No Wireshark: Edit → Preferences → Protocols → 6LoWPAN → Context 0 =
`fd00::/64`, para os endereços globais aparecerem completos; e Protocols →
Data → "Show data as text", para ler as mensagens `D`, `A` e `K`.

| O que ver | Filtro |
|---|---|
| todas as mensagens RPL | `icmpv6.type == 155` |
| DIS / DIO / DAO / DAO-ACK | `icmpv6.type == 155 && icmpv6.code == 0` (1, 2, 3) |
| leituras, alarmes e ACK | `udp.port == 5678` |
| pacotes com *Source Routing Header* do RPL | `ipv6.routing.type == 3` |

O que procurar:

- **ACK em non-storing vs storing** (cenário E): em non-storing, o `K` que
  desce da raiz leva um *Source Routing Header* (RFC 6554) com o caminho até ao
  sensor, montado a partir dos DAO; em storing desce sem ele, porque cada nó
  intermédio tem a sua tabela.
- **Opção RPL nos pacotes que sobem** (RFC 6553): o rank de quem envia, usado
  para detetar ciclos.
- **DIO**: versão (240, contador *lollipop*), rank, MOP (1 = non-storing,
  2 = storing), OCP (0 = OF0, 1 = MRHOF), parâmetros do Trickle. Confirma a
  configuração de cada variante.
- **Trickle a reiniciar**: Statistics → I/O Graphs com o filtro dos DIO, numa
  captura do `demo.csc`: rajadas de DIO quando os sensores ardem.

---

## O que encontrámos no Contiki-NG e no Cooja

- **Bloqueio depois de um isolamento (RPL Lite, MRHOF).** Um sensor isolado
  tenta enviar e falha; o ETX para os vizinhos sobe acima do máximo do MRHOF
  (4). Essas estatísticas continuam "frescas" durante 10 min, por isso não há
  *probing*: quando o sensor volta ao alcance ouve os DIO dos vizinhos mas não
  os aceita como pais. Só se religa quando sai da DAG
  (`RPL_DELAY_BEFORE_LEAVING`, 5 min depois de perder o pai). Variante
  `SAIR=60` para comparar.
- **O RPL só deteta a morte do pai quando tem tráfego para lhe enviar.** O
  alarme é muitas vezes o primeiro pacote depois de o pai arder, e é ele que
  paga o custo da deteção.
- **O OF0 do Contiki-NG usa o ETX** para o passo do rank (a RFC 6552 permite).
  O passo fixo (só saltos) seleciona-se com `RPL_OF0_CONF_SR`, mas **no RPL
  Lite essa opção não tem efeito**: `os/net/routing/rpl-lite/rpl-of0.c` testa
  `#if RPL_OF0_FIXED_SR` (sempre 0) em vez de
  `#if RPL_OF0_SR == RPL_OF0_FIXED_SR`. O RPL Classic faz o teste certo; por
  isso a variante `OF=of0fixo` usa `MOP=storing`.
- **A camada MAC esconde as perdas do rádio**: o CSMA repete cada trama, e a
  retransmissão do alarme só é precisa quando a rota se parte.
- **Scripts do Cooja**: o código passado ao `TIMEOUT(ms, código)` não vê as
  variáveis do script; tudo depois de `//` numa linha é apagado (usar
  `/* */`); comentários `/* */` longos rebentam a pilha do Cooja
  (`StackOverflowError` em `ScriptParser`), por isso o `gen_csc.py` retira-os;
  não declarar variáveis com os nomes que o Cooja usa (`id`, `msg`, `mote`,
  `time`).

## Limitações

O modelo de rádio UDGM é idealizado (alcance em disco, perdas só pela
distância); a temperatura, o fumo e a humidade são simulados; o MAC é CSMA
sem *duty cycling*, por isso não medimos energia; a frente de fogo é um
círculo a velocidade constante (não depende do vento nem do declive); a raiz
nunca arde. Os sistemas comerciais (por exemplo o Silvanet, da Dryad) usam
LoRaWAN em malha e sensores de gases; fica como alternativa de arquitetura.

## Licença

`root-node.c` e `sensor-node.c` derivam do exemplo `rpl-udp` do Contiki-NG
(`udp-server.c` e `udp-client.c`), distribuído com a licença BSD de 3
cláusulas; o cabeçalho de licença do `udp-server.c` está mantido no
`root-node.c`. O resto do projeto segue a mesma licença.
