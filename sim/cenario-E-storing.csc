<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>rpl-fire cenario E (storing)</title>
    <randomseed>1</randomseed>
    <motedelay_us>1000000</motedelay_us>
    <radiomedium>
      org.contikios.cooja.radiomediums.UDGM
      <transmitting_range>50.0</transmitting_range>
      <interference_range>100.0</interference_range>
      <success_ratio_tx>1.0</success_ratio_tx>
      <success_ratio_rx>1.0</success_ratio_rx>
    </radiomedium>
    <events>
      <logoutput>40000</logoutput>
    </events>
    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>root</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/root-node.c</source>
      <commands>$(MAKE) TARGET=cooja clean
$(MAKE) -j$(CPUS) root-node.cooja TARGET=cooja MOP=storing</commands>
      <moteinterface>org.contikios.cooja.interfaces.Position</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Battery</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiVib</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiMoteID</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRS232</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiBeeper</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.RimeAddress</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.IPAddress</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRadio</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiButton</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiPIR</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiClock</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiLED</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiCFS</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Mote2MoteRelations</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.MoteAttributes</moteinterface>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="0.0" y="0.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>1</id>
        </interface_config>
      </mote>
    </motetype>
    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>sensor</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/sensor-node.c</source>
      <commands>$(MAKE) -j$(CPUS) sensor-node.cooja TARGET=cooja MOP=storing</commands>
      <moteinterface>org.contikios.cooja.interfaces.Position</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Battery</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiVib</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiMoteID</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRS232</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiBeeper</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.RimeAddress</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.IPAddress</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRadio</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiButton</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiPIR</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiClock</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiLED</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiCFS</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Mote2MoteRelations</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.MoteAttributes</moteinterface>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="35.0" y="25.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>2</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="35.0" y="-26.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>3</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="75.0" y="0.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>4</id>
        </interface_config>
      </mote>
    </motetype>
  </simulation>
  <plugin>
    org.contikios.cooja.plugins.Visualizer
    <plugin_config>
      <moterelations>true</moterelations>
      <skin>org.contikios.cooja.plugins.skins.IDVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.UDGMVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.TrafficVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.AttributeVisualizerSkin</skin>
      <viewport>12.1569 0.0 0.0 12.1569 70.0 366.1</viewport>
    </plugin_config>
    <bounds x="0" y="0" height="820" width="1250" z="1" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.LogListener
    <plugin_config>
      <filter>EV </filter>
      <formatted_time />
      <coloring />
    </plugin_config>
    <bounds x="1250" y="0" height="820" width="650" z="2" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.ScriptRunner
    <plugin_config>
      <script>/* Cenarios de reparacao do RPL na topologia em losango
   (raiz 1, pais possiveis 2 e 3, sensor C = 4).

   A  O pai de C morre sem aviso (e removido).
      Prova: C deteta a perda e escolhe o outro pai; as leituras continuam.
   B  A ligacao de C ao pai parte-se, mas o pai continua vivo (C e afastado
      para fora do alcance do pai e dentro do alcance do outro). Mais tarde,
      C volta a posicao original.
      Prova: C escolhe outro caminho; regista se volta ao pai antigo.
   D  C fica isolado (fora do alcance de todos), deteta fogo nesse periodo e
      depois volta ao alcance.
      Prova: o alarme e retransmitido pela aplicacao (EV NOROUTE) e entregue
      quando C se volta a ligar. Nota: no RPL Lite, as tentativas falhadas
      deixam o ETX para os vizinhos acima do maximo do MRHOF (4) e essas
      estatisticas continuam "frescas" (sem probing); C so se religa quando
      sai da DAG, RPL_DELAY_BEFORE_LEAVING (5 min) depois de perder o pai.
   E  Como B, mas o fogo e detetado logo a seguir a quebra da ligacao.
      Prova: quanto demora o ACK a voltar depois de C mudar de pai (em
      non-storing a raiz precisa de um DAO novo para a rota descendente).
      Correr com MOP=storing para comparar.

   Parametro: CENARIO = "A", "B", "D" ou "E". */
var CENARIO = "E";
var C = 4;
var T_EVENTO = 200 * 1000000;
var S = 1000000;
var T_VOLTA = T_EVENTO + 120 * S;
var T_FIM = (CENARIO == "D" ? 760 : 420) * S;
TIMEOUT(800000);

function mover(id, x, y) {
  sim.getMoteWithID(id).getInterfaces().getPosition().setCoordinates(x, y, 0);
  log.log(time + " SCRIPT move " + id + " -&gt; (" + x + "," + y + ")\n");
}
function seg(t) { return (t / S).toFixed(1); }

var pai = {};
var paiAntigo = -1, outro = -1;
var feito = {};
var tPerdeu = -1, tNovoPai = -1, novoPai = -1;
var tLeituraDepois = -1, tDetect = -1, tRxa = -1, tAck = -1, tentativas = -1;
var noroute = 0, bad = 0;
var tReligou = -1;

while(true) {
  YIELD();

  /* O evento do cenario, aos 200 s (com a rede ja convergida) */
  if(CENARIO == "E" &amp;&amp; !feito.fogo &amp;&amp; time &gt;= T_EVENTO - 16 * S) {
    /* fogo 16 s antes da quebra: a detecao (cerca de 17 s) cai logo a seguir */
    write(sim.getMoteWithID(C), "fire");
    log.log(time + " SCRIPT fire -&gt; " + C + "\n");
    feito.fogo = true;
  }
  if(!feito.evento &amp;&amp; time &gt;= T_EVENTO) {
    paiAntigo = parseInt(pai[C]);
    outro = (paiAntigo == 2) ? 3 : 2;
    log.log(time + " SCRIPT cenario " + CENARIO + ": pai de " + C + " = " + paiAntigo + "\n");
    if(CENARIO == "A") {
      sim.removeMote(sim.getMoteWithID(paiAntigo));
      log.log(time + " SCRIPT removido " + paiAntigo + "\n");
    } else if(CENARIO == "B" || CENARIO == "E") {
      /* para o lado do outro pai: fora do alcance do pai antigo */
      mover(C, 75, (outro == 2) ? 45 : -45);
    } else if(CENARIO == "D") {
      mover(C, 300, 300);
    }
    feito.evento = true;
  }
  if(CENARIO == "D" &amp;&amp; !feito.fogo &amp;&amp; time &gt;= T_EVENTO + 5 * S) {
    write(sim.getMoteWithID(C), "fire");
    log.log(time + " SCRIPT fire -&gt; " + C + "\n");
    feito.fogo = true;
  }
  if((CENARIO == "B" || CENARIO == "D") &amp;&amp; !feito.volta &amp;&amp; time &gt;= T_VOLTA) {
    mover(C, 75, 0);
    feito.volta = true;
  }

  /* Resultado */
  if(time &gt;= T_FIM) {
    log.log("CENARIO " + CENARIO + " pai_antigo=" + paiAntigo + " novo_pai=" + novoPai
            + " perda_detetada_s=" + (tPerdeu &gt; 0 ? seg(tPerdeu - T_EVENTO) : "-")
            + " novo_pai_s=" + (tNovoPai &gt; 0 ? seg(tNovoPai - T_EVENTO) : "-")
            + " primeira_leitura_s=" + (tLeituraDepois &gt; 0 ? seg(tLeituraDepois - T_EVENTO) : "-")
            + " pai_final=" + pai[C]
            + (CENARIO == "D" ? " religou_apos_voltar_s=" + (tReligou &gt; 0 ? seg(tReligou - T_VOLTA) : "-") : "")
            + "\n");
    if(tDetect &gt; 0) {
      log.log("ALARME detecao_s=" + seg(tDetect - T_EVENTO)
              + " raiz_ms=" + (tRxa &gt; 0 ? ((tRxa - tDetect) / 1000).toFixed(1) : "-")
              + " ack_ms=" + (tAck &gt; 0 ? ((tAck - tDetect) / 1000).toFixed(1) : "-")
              + " tentativas=" + tentativas + " noroute=" + noroute + "\n");
    }
    var ok = (bad == 0);
    if(CENARIO == "A" || CENARIO == "B" || CENARIO == "E") {
      ok = ok &amp;&amp; (novoPai == outro) &amp;&amp; (tLeituraDepois &gt; 0 || CENARIO == "E");
    }
    if(CENARIO == "D" || CENARIO == "E") {
      ok = ok &amp;&amp; (tAck &gt; 0);
    }
    if(CENARIO == "D") {
      ok = ok &amp;&amp; (noroute &gt; 0);
    }
    if(ok) { log.testOK(); } else { log.testFailed(); }
  }

  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(id == C &amp;&amp; f[1] == "PARENT") {
    pai[C] = f[2];
    if(feito.volta &amp;&amp; f[2] != "0" &amp;&amp; tReligou &lt; 0) { tReligou = time; }
    if(feito.evento &amp;&amp; tNovoPai &lt; 0) {
      if(f[2] == "0" &amp;&amp; tPerdeu &lt; 0) { tPerdeu = time; }
      if(f[2] != "0" &amp;&amp; parseInt(f[2]) != paiAntigo) {
        if(tPerdeu &lt; 0) { tPerdeu = time; }
        tNovoPai = time;
        novoPai = parseInt(f[2]);
      }
    }
  } else if(f[1] == "PARENT") {
    pai[id] = f[2];
  } else if(id == 1 &amp;&amp; f[1] == "RXD" &amp;&amp; f[2] == C &amp;&amp; feito.evento &amp;&amp; tLeituraDepois &lt; 0) {
    tLeituraDepois = time;
  } else if(id == C &amp;&amp; f[1] == "DETECT") {
    tDetect = time;
  } else if(id == 1 &amp;&amp; f[1] == "RXA" &amp;&amp; f[2] == C &amp;&amp; tRxa &lt; 0) {
    tRxa = time;
  } else if(id == C &amp;&amp; f[1] == "ACK") {
    tAck = time;
    tentativas = f[3];
  } else if(id == C &amp;&amp; f[1] == "NOROUTE") {
    noroute++;
  } else if(f[1] == "BAD") {
    bad++;
  }
}
</script>
      <active>true</active>
    </plugin_config>
    <bounds x="0" y="820" height="260" width="1900" z="3" />
  </plugin>
</simconf>
