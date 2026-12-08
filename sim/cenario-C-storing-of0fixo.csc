<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>rpl-fire cenario C (storing-of0fixo)</title>
    <randomseed>1</randomseed>
    <motedelay_us>1000000</motedelay_us>
    <radiomedium>
      org.contikios.cooja.radiomediums.UDGM
      <transmitting_range>50.0</transmitting_range>
      <interference_range>100.0</interference_range>
      <success_ratio_tx>1.0</success_ratio_tx>
      <success_ratio_rx>0.5</success_ratio_rx>
    </radiomedium>
    <events>
      <logoutput>40000</logoutput>
    </events>
    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>root</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/root-node.c</source>
      <commands>$(MAKE) TARGET=cooja clean
$(MAKE) -j$(CPUS) root-node.cooja TARGET=cooja MOP=storing OF=of0fixo</commands>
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
      <commands>$(MAKE) -j$(CPUS) sensor-node.cooja TARGET=cooja MOP=storing OF=of0fixo</commands>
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
          <pos x="20.0" y="0.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>2</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="45.0" y="10.0" z="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>3</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="69.0" y="0.0" z="0.0" />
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
      <viewport>15.7971 0.0 0.0 15.7971 70.0 50.0</viewport>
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
      <script>/* Cenario C: escolha do pai com ligacoes com perdas (OF0 contra MRHOF).
   Topologia escolha.txt: o sensor C (4) pode ir pelo no P (2), com menos
   saltos mas com uma ligacao longa e com perdas, ou pelo no Q (3), com mais
   um salto mas com ligacoes curtas.
   Mede: tempo com cada pai, leituras entregues (PRR), saltos medidos na
   raiz e latencia media das leituras. Correr com MRHOF (por omissao) e com OF0 (--make-args OF=of0). */
var C = 4;
var S = 1000000;
var T_INICIO = 120 * S;   /* ignora a formacao da rede */
var T_FIM = 1200 * S;
TIMEOUT(1300000);
var paiAtual = "0", tUltimaMudanca = 0;
var tempoCom = {};
var mudancas = 0;
var ntx = 0, nrx = 0, somaSaltos = 0, bad = 0;
var tTx = {}, somaLat = 0;
function acumula(agora) {
  var inicio = Math.max(tUltimaMudanca, T_INICIO);
  if(agora &gt; inicio) {
    tempoCom[paiAtual] = (tempoCom[paiAtual] || 0) + (agora - inicio);
  }
  tUltimaMudanca = agora;
}
while(true) {
  YIELD();
  if(time &gt;= T_FIM) {
    acumula(T_FIM);
    var linha = "PAIS(no:%tempo)";
    for(var p in tempoCom) {
      linha += " " + p + ":" + (100 * tempoCom[p] / (T_FIM - T_INICIO)).toFixed(0);
    }
    log.log(linha + "\n");
    log.log("ESCOLHA tx=" + ntx + " rx=" + nrx + " prr=" + (ntx ? (nrx / ntx).toFixed(3) : "-")
            + " saltos_medios=" + (nrx ? (somaSaltos / nrx).toFixed(2) : "-")
            + " latencia_media_ms=" + (nrx ? (somaLat / nrx / 1000).toFixed(1) : "-")
            + " mudancas_de_pai=" + mudancas + " bad=" + bad + "\n");
    if(bad == 0) { log.testOK(); } else { log.testFailed(); }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(id == C &amp;&amp; f[1] == "PARENT") {
    acumula(time);
    if(time &gt; T_INICIO) { mudancas++; }
    paiAtual = f[2];
  } else if(id == C &amp;&amp; f[1] == "TXD" &amp;&amp; time &gt; T_INICIO) {
    ntx++;
    tTx[f[2]] = time;
  } else if(id == 1 &amp;&amp; f[1] == "RXD" &amp;&amp; f[2] == C &amp;&amp; time &gt; T_INICIO) {
    nrx++;
    somaSaltos += parseInt(f[4]);
    if(f[3] in tTx) { somaLat += time - tTx[f[3]]; }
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
