<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>rpl-fire validacao passo 4b</title>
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
$(MAKE) -j$(CPUS) root-node.cooja TARGET=cooja</commands>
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
          <pos x="0.0" y="0.0" />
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
      <commands>$(MAKE) -j$(CPUS) sensor-node.cooja TARGET=cooja</commands>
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
          <pos x="30.0" y="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>2</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="70.0" y="0.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>3</id>
        </interface_config>
      </mote>
    </motetype>
  </simulation>
  <plugin>
    org.contikios.cooja.plugins.ScriptRunner
    <plugin_config>
      <script>/* Validacao do passo 4b: aos 60 s o script envia "fire" ao no 3.
   O no 3 tem de detetar o fogo cerca de 16 s depois e as leituras seguintes
   tem de chegar a raiz acima do limiar; o no 2 continua normal. */
var LIMIAR = 500;
var fogoEnviado = false;
var tFire = -1, tDetect = -1;
var txTempo = {};
var ntx = 0, nrx = 0, bad = 0, erros = 0, quentes = 0;
TIMEOUT(210000);
while(true) {
  YIELD();
  if(!fogoEnviado &amp;&amp; time &gt; 60000000) {
    write(sim.getMoteWithID(3), "fire");
    log.log(time + " SCRIPT fire -&gt; no 3\n");
    fogoEnviado = true;
  }
  if(time &gt; 200000000) {
    var atraso = (tDetect - tFire) / 1000000;
    log.log("RESUMO tx=" + ntx + " rx=" + nrx + " bad=" + bad + " erros=" + erros
            + " atraso_detecao_s=" + atraso + " leituras_quentes=" + quentes + "\n");
    if(tFire &gt; 0 &amp;&amp; atraso &gt;= 15 &amp;&amp; atraso &lt;= 18 &amp;&amp; quentes &gt; 0
       &amp;&amp; ntx &gt; 0 &amp;&amp; nrx &gt;= ntx - 2 &amp;&amp; bad == 0 &amp;&amp; erros == 0) {
      log.testOK();
    } else {
      log.testFailed();
    }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "FIRE") {
    if(id == 3) { tFire = time; } else { erros++; }
  } else if(f[1] == "DETECT") {
    if(id == 3) { tDetect = time; } else { erros++; }
  } else if(f[1] == "TXD") {
    txTempo[id + ":" + f[2]] = time;
    ntx++;
  } else if(id == 1 &amp;&amp; f[1] == "RXD") {
    nrx++;
    var no = parseInt(f[2]), temp = parseInt(f[5]);
    var enviadaEm = txTempo[f[2] + ":" + f[3]];
    if(no == 3 &amp;&amp; tDetect &gt; 0 &amp;&amp; enviadaEm &gt; tDetect) {
      if(temp &lt; LIMIAR) { erros++; } else { quentes++; }
    } else if(no == 3 &amp;&amp; tFire &lt; 0 &amp;&amp; (temp &lt; 175 || temp &gt; 185)) {
      erros++;
    } else if(no == 2 &amp;&amp; (temp &lt; 175 || temp &gt; 185)) {
      erros++;
    }
  } else if(f[1] == "BAD") {
    bad++;
  }
}</script>
      <active>true</active>
    </plugin_config>
  </plugin>
</simconf>
